# Test coverage

The coverage badge in the README is a measured number. CI runs the test suite
under [coverage.py](https://coverage.readthedocs.io/) and then runs
`check_coverage.py`, which fails the build if the badge or the table below
differs from what was just measured.

## What the number covers

Statements and branches of every Python file in this repository except the
tests and `check_coverage.py`. Today that is `failover_budget.py` and
`runbook.py`. Code that a test reaches by starting `failover_budget.py` as a
separate process counts too. The number is the one from CI: Linux, Python 3.13.

It says which code the tests run, not whether the results are right.

## What the tests do not reach

Every function with a gap is listed. Line numbers are not, because they move
with every edit. The current ones are in the summary of each
[CI run](https://github.com/rahmankhanjohn/failover-budget/actions/workflows/test.yml).

| File | Function | Statements not run | Branches not taken | What is missing |
|---|---|---|---|---|
| `failover_budget.py` | `is_private` | 3 | 1 | Addresses that are not four numbers |
| `failover_budget.py` | `discover_resolvers` | 11 | 9 | Reading the resolvers from `ipconfig` on Windows |
| `failover_budget.py` | `render` | 0 | 2 | A total of zero. An empty suggestion list, which cannot occur today |
| `failover_budget.py` | `build_suggestions` | 5 | 4 | The advice on detection time and on cache holdover, and the fallback advice. One branch cannot be taken: a TTL over 30 s always has a shorter value to suggest |
| `failover_budget.py` | `report_line` | 1 | 2 | A cache hold known only as a lower bound. An empty suggestion list, which cannot occur today |
| `failover_budget.py` | `build_query` | 0 | 1 | A query ID chosen by the caller |
| `failover_budget.py` | `query_ttl` | 18 | 4 | The whole function: sending the query, the timeout, and moving on to the next resolver. The tests replace it because they make no network calls |
| `failover_budget.py` | `measure_cache_hold` | 2 | 4 | The progress callback, and a TTL that rises without returning to its full value |
| `failover_budget.py` | `render_measurement` | 31 | 10 | The whole function: the text output of `--measure-cache` |
| `failover_budget.py` | `interactive` | 41 | 6 | The whole function: the prompts shown when the tool starts without arguments |
| `failover_budget.py` | `interactive.ask` | 8 | 2 | As above |
| `failover_budget.py` | `interactive.ask_yes` | 4 | 0 | As above |
| `failover_budget.py` | `main` | 16 | 10 | Starting the prompts, everything behind `--measure-cache`, and rejecting invalid numbers |

`parse_answer_ttls`, which reads the DNS replies, is fully covered. That
includes replies cut off at any byte.

## Run it yourself

Needs Python 3.11 or newer. The tool and its tests need no packages.

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m coverage erase
python3 -m coverage run -m unittest discover -p "test_*.py"
python3 -m coverage combine
python3 -m coverage report --show-missing
python3 -m coverage json
python3 check_coverage.py coverage.json
```

If a change moves the number, the last command says what to update.
