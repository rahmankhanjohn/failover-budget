import io
import json
import struct
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

import failover_budget as fb


def synthetic_response(qid, ttl, ancount=1, rtype=1):
    header = struct.pack('!HHHHHH', qid, 0x8180, 1, ancount, 0, 0)
    qname = b'\x07example\x03com\x00'
    question = qname + struct.pack('!HH', 1, 1)
    answer = b'\xc0\x0c' + struct.pack('!HHIH', rtype, 1, ttl, 4) + b'\x01\x02\x03\x04'
    return header + question + answer


class TestComputeBudget(unittest.TestCase):
    def test_probe_detection_is_interval_times_fall(self):
        r = fb.compute_budget(5, 3, 600, 0)
        self.assertEqual(r['probe_detection_seconds'], 15.0)

    def test_total_sums_all_terms(self):
        r = fb.compute_budget(5, 3, 600, 265)
        self.assertEqual(r['user_visible_recovery_seconds'], 880.0)

    def test_zero_terms(self):
        r = fb.compute_budget(1, 1, 0, 0)
        self.assertEqual(r['user_visible_recovery_seconds'], 1.0)

    def test_fractional_interval(self):
        r = fb.compute_budget(2.5, 4, 30, 10)
        self.assertEqual(r['probe_detection_seconds'], 10.0)
        self.assertEqual(r['user_visible_recovery_seconds'], 50.0)


class TestVerdict(unittest.TestCase):
    def test_within_target_is_inclusive(self):
        self.assertEqual(fb.verdict(60, 60), 'WITHIN_TARGET')

    def test_over_target(self):
        self.assertEqual(fb.verdict(61, 60), 'OVER_TARGET')

    def test_typical_sloppy_config_is_over(self):
        self.assertEqual(fb.verdict(15 + 600 + 60, 60), 'OVER_TARGET')


class TestHuman(unittest.TestCase):
    def test_seconds(self):
        self.assertEqual(fb.human(45), '45s')

    def test_minutes(self):
        self.assertEqual(fb.human(880), '14m 40s')

    def test_hours(self):
        self.assertEqual(fb.human(7500), '2h 5m')


class TestDNS(unittest.TestCase):
    def test_build_query_has_one_question(self):
        qid, packet = fb.build_query('example.com')
        self.assertEqual(packet[4:6], b'\x00\x01')
        self.assertEqual(packet[2:4], b'\x01\x00')
        self.assertIn(b'\x07example\x03com\x00', packet)
        self.assertEqual(struct.unpack('!H', packet[:2])[0], qid)

    def test_parse_ttl_from_response(self):
        data = synthetic_response(0x1234, 300)
        self.assertEqual(fb.parse_answer_ttls(data), [300])

    def test_parse_ttl_ignores_non_address_records(self):
        data = synthetic_response(0x1234, 60, rtype=5)
        self.assertEqual(fb.parse_answer_ttls(data), [])

    def test_parse_rejects_non_reply(self):
        data = struct.pack('!HHHHHH', 1, 0x0100, 1, 0, 0, 0) + b'\x00' * 4
        with self.assertRaises(ValueError):
            fb.parse_answer_ttls(data)

    def test_parse_handles_truncated_response(self):
        self.assertEqual(fb.parse_answer_ttls(b'\x00' * 4), [])


class TestDNSResponseEdgeCases(unittest.TestCase):
    """Replies that are legal but unusual, and replies that are damaged."""

    QUESTION = b'\x07example\x03com\x00' + struct.pack('!HH', 1, 1)
    POINTER = b'\xc0\x0c'

    @staticmethod
    def _record(name, rtype, ttl, rdata, rclass=1):
        return name + struct.pack('!HHIH', rtype, rclass, ttl, len(rdata)) + rdata

    def _reply(self, *records):
        header = struct.pack('!HHHHHH', 1, 0x8180, 1, len(records), 0, 0)
        return header + self.QUESTION + b''.join(records)

    def test_reply_without_answers(self):
        self.assertEqual(fb.parse_answer_ttls(self._reply()), [])

    def test_aaaa_record_counts(self):
        data = self._reply(self._record(self.POINTER, 28, 120, b'\x00' * 16))
        self.assertEqual(fb.parse_answer_ttls(data), [120])

    def test_answer_name_written_out_in_full(self):
        data = self._reply(self._record(b'\x07example\x03com\x00', 1, 90, b'\x01\x02\x03\x04'))
        self.assertEqual(fb.parse_answer_ttls(data), [90])

    def test_cname_chain_returns_the_address_ttls_only(self):
        data = self._reply(
            self._record(self.POINTER, 5, 3600, b'\x03www\xc0\x0c'),
            self._record(b'\xc0\x29', 1, 60, b'\x01\x02\x03\x04'),
            self._record(b'\xc0\x29', 1, 45, b'\x05\x06\x07\x08'))
        self.assertEqual(fb.parse_answer_ttls(data), [60, 45])

    def test_other_record_class_is_ignored(self):
        data = self._reply(self._record(self.POINTER, 1, 60, b'\x01\x02\x03\x04', rclass=3))
        self.assertEqual(fb.parse_answer_ttls(data), [])

    def test_reply_cut_at_any_byte_keeps_the_ttls_before_the_cut(self):
        first = self._record(self.POINTER, 1, 300, b'\x01\x02\x03\x04')
        second = self._record(b'\x07example\x03com\x00', 1, 60, b'\x05\x06\x07\x08')
        data = self._reply(first, second)
        # Every TTL is followed by two bytes of data length and four of address.
        first_ends = len(data) - len(second) - 4
        second_ends = len(data) - 4
        for size in range(len(data) + 1):
            expected = [300] * (size >= first_ends) + [60] * (size >= second_ends)
            with self.subTest(size=size):
                self.assertEqual(fb.parse_answer_ttls(data[:size]), expected)


class TestMeasureCacheHold(unittest.TestCase):
    def test_detects_refresh_when_ttl_jumps(self):
        ttls = iter([1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 1.0])
        original = fb.query_ttl
        fb.query_ttl = lambda host, resolver, timeout=4.0: (next(ttls), '1.1.1.1')
        try:
            m = fb.measure_cache_hold('example.com', '1.1.1.1',
                                      sample_interval=0.1, max_seconds=5)
        finally:
            fb.query_ttl = original
        self.assertEqual(m['authoritative_ttl'], 1)
        self.assertIsNotNone(m['hold_seconds'])
        self.assertTrue(m['reliable'])
        self.assertIn('re-fetched', m['note'])

    def test_quick_reset_is_flagged_unreliable(self):
        ttls = iter([15.0, 12.0, 9.0, 15.0])
        original = fb.query_ttl
        fb.query_ttl = lambda host, resolver, timeout=4.0: (next(ttls), '8.8.8.8')
        try:
            m = fb.measure_cache_hold('example.com', '8.8.8.8',
                                      sample_interval=0.01, max_seconds=1)
        finally:
            fb.query_ttl = original
        self.assertFalse(m['reliable'])
        self.assertIn('suspicious', m['note'])
        self.assertNotIn('propagation_seconds', m)

    def test_ttl_zero_means_no_caching(self):
        original = fb.query_ttl
        fb.query_ttl = lambda host, resolver, timeout=4.0: (0, '1.1.1.1')
        try:
            m = fb.measure_cache_hold('example.com', '1.1.1.1',
                                      sample_interval=0.01, max_seconds=1)
        finally:
            fb.query_ttl = original
        self.assertEqual(m['hold_seconds'], 0.0)
        self.assertIn('not being cached', m['note'])

    def test_no_refresh_reports_lower_bound(self):
        original = fb.query_ttl
        fb.query_ttl = lambda host, resolver, timeout=4.0: (300, '1.1.1.1')
        try:
            m = fb.measure_cache_hold('example.com', '1.1.1.1',
                                      sample_interval=0.01, max_seconds=0.05)
        finally:
            fb.query_ttl = original
        self.assertIsNone(m['hold_seconds'])
        self.assertIn('at least', m['note'])


class TestReportLine(unittest.TestCase):
    def test_report_line_is_one_line_with_the_numbers(self):
        result = fb.compute_budget(5, 3, 600, 60)
        line = fb.report_line(result, 5, 3, 60)
        self.assertNotIn('\n', line)
        self.assertIn('11m 15s', line)
        self.assertIn('1m 0s', line)
        self.assertIn('over target', line)
        self.assertIn('github.com/rahmankhanjohn', line)

    def test_report_line_within_target(self):
        result = fb.compute_budget(5, 3, 10, 5)
        line = fb.report_line(result, 5, 3, 60)
        self.assertIn('within target', line)

    def test_report_line_includes_measurement(self):
        result = fb.compute_budget(5, 3, 600, 60)
        measured = {'host': 'example.com', 'resolver': '192.168.1.1',
                    'authoritative_ttl': 300, 'hold_seconds': 300.0, 'samples': 4,
                    'reliable': True}
        line = fb.report_line(result, 5, 3, 60, measured)
        self.assertIn('Cache hold measured', line)
        self.assertIn('192.168.1.1', line)

    def test_report_flag_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            fb.main(['--report', '--ttl', '600', '--target', '60'])
        out = buf.getvalue()
        self.assertIn('Failover budget:', out)
        self.assertIn('11m 15s', out)


class TestPlainWords(unittest.TestCase):
    def test_render_explains_each_term(self):
        result = fb.compute_budget(5, 3, 600, 60)
        text = fb.render(result, 5, 3, 60)
        self.assertIn(fb.PLAIN['probe'], text)
        self.assertIn(fb.PLAIN['ttl'], text)
        self.assertIn(fb.PLAIN['cache'], text)


class TestAnnualErrorBudget(unittest.TestCase):
    """The annual budget is the exact 0.1% of a 365-day year.

    The tool and the APRICOT deck have to quote the same number. A rounded
    526 minutes turns a measured 56.426 s recovery into 559 failovers a year;
    the exact 525.6 minutes gives 558, which is the figure the deck states.
    The count floors, so multiplying the stated share by the stated count
    never reaches 100% of the budget.
    """

    @staticmethod
    def _render(total):
        result = {
            'probe_detection_seconds': 12.492,
            'remaining_ttl_seconds': 43.059,
            'cache_propagation_seconds': total - 55.551,
            'user_visible_recovery_seconds': total,
        }
        return fb.render(result, 5, 3, 60)

    def test_annual_budget_is_stated_to_one_decimal(self):
        self.assertIn('525.6 min/year', self._render(56.426))

    def test_lab_recovery_allows_558_failovers_a_year(self):
        self.assertIn('558 failovers a year', self._render(56.426))

    def test_production_canary_recovery_allows_503_failovers_a_year(self):
        self.assertIn('503 failovers a year', self._render(62.603))


class TestResolverDiscovery(unittest.TestCase):
    def test_auto_returns_a_usable_list(self):
        resolvers = fb.resolver_list('auto')
        self.assertTrue(resolvers)
        self.assertIn('8.8.8.8', resolvers)

    def test_explicit_list_is_respected(self):
        self.assertEqual(fb.resolver_list('9.9.9.9, 8.8.4.4'), ['9.9.9.9', '8.8.4.4'])

    def test_discover_private_first(self):
        # Just ensure the function runs and returns something
        resolvers = fb.discover_resolvers()
        self.assertTrue(resolvers)


class TestResolvConf(unittest.TestCase):
    """Fixed input, so the result does not depend on this machine's DNS setup."""

    def _discover(self, **opened):
        with mock.patch.object(fb.sys, 'platform', 'linux'), \
                mock.patch('builtins.open', **opened):
            return fb.discover_resolvers()

    def test_private_first_then_public_then_missing_fallbacks(self):
        text = ('# comment\nsearch example.com\nnameserver\nnameserver fe80::1\n'
                'nameserver 1.1.1.1\nnameserver 192.168.1.1\n')
        self.assertEqual(self._discover(new=mock.mock_open(read_data=text)),
                         ['192.168.1.1', '1.1.1.1', '8.8.8.8', '9.9.9.9'])

    def test_unreadable_file_leaves_the_fallbacks(self):
        self.assertEqual(self._discover(side_effect=OSError), fb.FALLBACK_RESOLVERS)


class TestCLI(unittest.TestCase):
    def test_exit_code_over_target(self):
        self.assertEqual(fb.main(['--ttl', '600']), 1)

    def test_exit_code_within_target(self):
        self.assertEqual(
            fb.main(['--ttl', '10', '--cache-propagation', '5', '--target', '60']), 0)

    def test_json_output_structure(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            fb.main(['--json', '--ttl', '300'])
        data = json.loads(buf.getvalue())
        self.assertIn('verdict', data)
        self.assertIn('user_visible_recovery_seconds', data)
        self.assertEqual(data['verdict'], 'OVER_TARGET')

    def test_measure_cache_flag_is_parsed(self):
        import inspect
        self.assertIn('--measure-cache', inspect.getsource(fb.main))


class TestScriptRun(unittest.TestCase):
    def test_subprocess_runs(self):
        proc = subprocess.run(
            [sys.executable, 'failover_budget.py', '--ttl', '300', '--json'],
            capture_output=True, text=True)
        self.assertIn('user_visible_recovery_seconds', proc.stdout)
        self.assertEqual(proc.returncode, 1)



class TestRunbook(unittest.TestCase):
    def test_runbook_flag(self):
        import subprocess, sys
        result = subprocess.run([sys.executable, 'failover_budget.py', '--runbook'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('OPERATOR RUNBOOK', result.stdout)
        self.assertIn('dig example.com', result.stdout)

    def test_diagnose_flag(self):
        import subprocess, sys
        result = subprocess.run([sys.executable, 'failover_budget.py', '--diagnose'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('DIAGNOSTIC GUIDE', result.stdout)
        self.assertIn('curl -I', result.stdout)

if __name__ == '__main__':
    unittest.main()
