import unittest

import check_coverage as cc

README = '![Coverage: 72%](https://img.shields.io/badge/coverage-72%25-blue.svg)\n'
DOC = '''
| File | Function | Statements not run | Branches not taken | What is missing |
|---|---|---|---|---|
| `tool.py` | `ask` | 3 | 1 | the prompt |
'''


def report(percent='72', **functions):
    """A coverage.json with one file. Values are (statements, branches) missed."""
    return {
        'totals': {'percent_covered_display': percent},
        'files': {
            'tool.py': {
                'functions': {
                    name: {'summary': {'missing_lines': lines, 'missing_branches': branches}}
                    for name, (lines, branches) in functions.items()
                }
            }
        },
    }


class TestPublishedCoverageIsHonest(unittest.TestCase):
    def assert_one_problem(self, text, *args):
        problems = cc.find_problems(*args)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(text, problems[0])

    def test_matching_values_pass(self):
        self.assertEqual(cc.find_problems(report(ask=(3, 1), covered=(0, 0)), README, DOC), [])

    def test_stale_badge_fails(self):
        self.assert_one_problem('measured 71%', report('71', ask=(3, 1)), README, DOC)

    def test_alt_text_and_image_must_both_match(self):
        readme = README.replace('Coverage: 72', 'Coverage: 90')
        self.assert_one_problem('90% (alt text)', report(ask=(3, 1)), readme, DOC)

    def test_missing_badge_fails(self):
        self.assert_one_problem('no coverage badge', report(ask=(3, 1)), '# tool\n', DOC)

    def test_gap_that_is_not_listed_fails(self):
        self.assert_one_problem('does not list main', report(ask=(3, 1), main=(0, 1)), README, DOC)

    def test_gap_with_old_numbers_fails(self):
        self.assert_one_problem('measured 4 and 1', report(ask=(4, 1)), README, DOC)

    def test_row_for_covered_code_fails(self):
        self.assert_one_problem('Remove the row', report(ask=(0, 0)), README, DOC)

    def test_row_that_cannot_be_read_fails(self):
        for row in (
            '| tool.py | main | 1 | 0 | no backticks |',
            '| `tool.py` | `main` | 1 | 0 |',
            '| `tool.py` | `main` | 1 | 0 |  |',
        ):
            with self.subTest(row=row):
                self.assert_one_problem('cannot read', report(ask=(3, 1)), README, DOC + row)


if __name__ == '__main__':
    unittest.main()
