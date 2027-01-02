"""Fail if the published coverage differs from the measured coverage.

Usage: python check_coverage.py coverage.json

Two things are published and both are compared with the report:

  README.md         the percentage in the coverage badge
  docs/COVERAGE.md  the table of functions the tests do not fully cover

The table names functions, not line numbers, because line numbers move with
every edit. The current line numbers are in the summary of each CI run.

Exit code 0 if everything matches, 1 if not, with what to write instead.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BADGE = re.compile(
    r'!\[Coverage: (\d+)%\]\(https://img\.shields\.io/badge/coverage-(\d+)%25-\w+\.svg\)'
)
ROW = re.compile(r'\| `([^`]+)` \| `([^`]+)` \| (\d+) \| (\d+) \| [^|\s][^|]* \|')
HEADER = re.compile(r'\| File \|.*|\|[-|: ]+\|')
MODULE_LEVEL = '(module level)'


def measured_gaps(report):
    """Map (file, function) to (statements not run, branches not taken)."""
    gaps = {}
    for path, data in report['files'].items():
        for name, function in data['functions'].items():
            summary = function['summary']
            missing = (summary['missing_lines'], summary['missing_branches'])
            if missing != (0, 0):
                gaps[path.replace('\\', '/'), name or MODULE_LEVEL] = missing
    return gaps


def find_problems(report, readme, doc):
    """Return one message for each published value the report contradicts."""
    problems = []
    percent = report['totals']['percent_covered_display']
    badge = '![Coverage: %s%%](https://img.shields.io/badge/coverage-%s%%25-blue.svg)' % (
        percent,
        percent,
    )
    badges = BADGE.findall(readme)
    if not badges:
        problems.append('README.md has no coverage badge. Add: %s' % badge)
    for shown in badges:
        if set(shown) != {percent}:
            problems.append(
                'README.md shows %s%% (alt text) and %s%% (image), measured %s%%. '
                'Write: %s' % (shown + (percent, badge))
            )

    measured = measured_gaps(report)
    listed = {}
    for line in map(str.strip, doc.splitlines()):
        if not line.startswith('|') or HEADER.fullmatch(line):
            continue
        row = ROW.fullmatch(line)
        if row is None:
            problems.append('docs/COVERAGE.md has a row this check cannot read: %s' % line)
            continue
        path, name, statements, branches = row.groups()
        if (path, name) in listed:
            problems.append('docs/COVERAGE.md lists %s in %s twice.' % (name, path))
        listed[path, name] = (int(statements), int(branches))

    for path, name in sorted(measured.keys() - listed.keys()):
        problems.append(
            'docs/COVERAGE.md does not list %s in %s. Add a row that says what is missing: '
            '| `%s` | `%s` | %d | %d | ... |' % ((name, path, path, name) + measured[path, name])
        )
    for path, name in sorted(listed.keys() - measured.keys()):
        problems.append(
            'docs/COVERAGE.md lists %s in %s, which is fully covered or gone. Remove the row.'
            % (name, path)
        )
    for path, name in sorted(measured.keys() & listed.keys()):
        if measured[path, name] != listed[path, name]:
            problems.append(
                'docs/COVERAGE.md shows %d and %d for %s in %s, measured %d and %d. '
                'Update the row and check that its description still holds.'
                % (listed[path, name] + (name, path) + measured[path, name])
            )
    return problems


def main(argv):
    if len(argv) != 1:
        print('usage: python check_coverage.py coverage.json', file=sys.stderr)
        return 2
    report = json.loads(Path(argv[0]).read_text(encoding='utf-8'))
    problems = find_problems(
        report,
        (ROOT / 'README.md').read_text(encoding='utf-8'),
        (ROOT / 'docs' / 'COVERAGE.md').read_text(encoding='utf-8'),
    )
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print(
        'README.md and docs/COVERAGE.md match the measured coverage, %s%%.'
        % report['totals']['percent_covered_display']
    )
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
