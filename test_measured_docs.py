"""Guard the measured evidence this repository publishes.

The APRICOT 2027 deck rewrote itself around two separate evidence layers, a
lab drill and a production DNS canary, and retired several claims that this
repository used to repeat. The tests below fail if a retired claim comes back,
if the production canary figures go missing, if the error budget counts
quoted in prose stop matching what the tool prints, or if the house style
drifts.

The point is the same one the deck's build guard makes. A claim that nobody
compares against its data is a claim that drifts.
"""

import re
import unittest
from pathlib import Path

import failover_budget as fb


def read(path):
    return Path(path).read_text(encoding='utf-8')


README = read('README.md')
MEASURED = read('docs/MEASURED.md')
DRILL = read('docs/drill.md')
LLMS = read('llms.txt')

DOCS = {
    'README.md': README,
    'docs/MEASURED.md': MEASURED,
    'docs/drill.md': DRILL,
    'llms.txt': LLMS,
}

# Claims the deck retired. Each one was either measured wrong, or measured on
# a path that does not exist, or stated with a precision the data does not
# carry. If one of these strings reappears, the docs have drifted back to a
# figure the evidence does not support.
RETIRED = (
    'in every run of every path',
    'A 63 s recovery',
    'burns 2% of it',
    '499 times',
    'No production figure',
    'Real production use. None',
    'nine vantage and client paths',
    '526 min/year',
    '526 minutes',
    '17 to 19 s',
    '8.1x',
)


def tool_failover_count(total):
    """The count the tool prints for a recovery of `total` seconds."""
    result = {
        'probe_detection_seconds': 12.492,
        'remaining_ttl_seconds': 43.059,
        'cache_propagation_seconds': total - 55.551,
        'user_visible_recovery_seconds': total,
    }
    text = fb.render(result, 5, 3, 60)
    match = re.search(r'allows (\d+) failovers a year', text)
    if match is None:
        raise AssertionError('tool output carries no failover count: %r' % text)
    return int(match.group(1))


class TestRetiredClaimsStayRetired(unittest.TestCase):
    def test_retired_claims_do_not_appear(self):
        for name, text in sorted(DOCS.items()):
            for phrase in RETIRED:
                with self.subTest(doc=name, phrase=phrase):
                    self.assertNotIn(
                        phrase, text,
                        '%s still carries the retired claim %r' % (name, phrase))


class TestTwoEvidenceLayers(unittest.TestCase):
    def test_readme_names_both_layers(self):
        self.assertIn('Lab drill', README)
        self.assertIn('Production canary', README)

    def test_layers_are_never_pooled(self):
        self.assertIn('never pooled', README)
        self.assertIn('never pooled', MEASURED)

    def test_canary_is_described_as_synthetic(self):
        self.assertIn('synthetic', README)
        self.assertIn('synthetic', MEASURED)


class TestProductionCanaryFigures(unittest.TestCase):
    def test_readme_states_the_canary_median(self):
        self.assertIn('62.603 s', README)

    def test_measured_has_the_canary_distribution(self):
        for value in ('22.435 s', '6.705 s', '30.127 s', '62.603 s', '63.623 s'):
            with self.subTest(value=value):
                self.assertIn(value, MEASURED)

    def test_final_n_convention_is_stated(self):
        self.assertIn('20 final runs plus 1 validation', README)
        self.assertIn('20 final runs plus 1 validation', MEASURED)


class TestZeroTailClaimIsScoped(unittest.TestCase):
    def test_the_doh_exception_is_named(self):
        self.assertIn('0.224 s', README)
        self.assertIn('0.257 s', README)

    def test_measured_names_the_exception(self):
        self.assertIn('0.224 s', MEASURED)
        self.assertIn('0.257 s', MEASURED)


class TestErrorBudgetArithmetic(unittest.TestCase):
    def test_both_layers_state_the_budget_basis(self):
        for name, text in (('README.md', README),
                           ('docs/MEASURED.md', MEASURED)):
            with self.subTest(doc=name):
                self.assertIn('525.6', text)

    def test_both_layers_state_their_share_and_count(self):
        for name, text in (('README.md', README),
                           ('docs/MEASURED.md', MEASURED)):
            for phrase in ('558', '503'):
                with self.subTest(doc=name, phrase=phrase):
                    self.assertIn(phrase, text)

    def test_readme_counts_are_what_the_tool_prints(self):
        self.assertIn('%d failovers per year' % tool_failover_count(56.426),
                      README)
        self.assertIn('%d failovers per year' % tool_failover_count(62.603),
                      README)


class TestHouseStyle(unittest.TestCase):
    def test_published_docs_carry_no_em_dashes(self):
        for name, text in sorted(DOCS.items()):
            with self.subTest(doc=name):
                self.assertNotIn(
                    '—', text,
                    '%s contains an em dash; CONTRIBUTING.md forbids them'
                    % name)

    def test_no_multiply_sign_or_arrow(self):
        for name, text in sorted(DOCS.items()):
            for symbol in ('×', '→'):
                with self.subTest(doc=name, symbol=symbol):
                    self.assertNotIn(symbol, text)


class TestTestCountIsHonest(unittest.TestCase):
    """The README states a test count. Keep it equal to the real one."""

    def test_readme_states_the_real_test_count(self):
        count = unittest.defaultTestLoader.discover(
            '.', pattern='test_*.py').countTestCases()
        self.assertIn('%d tests' % count, README)
        self.assertIn('tests-%d%%20passing' % count, README)
