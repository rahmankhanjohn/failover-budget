# failover-budget

![Tests](https://github.com/rahmankhanjohn/failover-budget/actions/workflows/test.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)
![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)

![Tests: 53](https://img.shields.io/badge/tests-53%20passing-brightgreen.svg)
[![GitHub stars](https://img.shields.io/github/stars/rahmankhanjohn/failover-budget?style=social)](https://github.com/rahmankhanjohn/failover-budget/stargazers)
[![Last commit](https://img.shields.io/github/last-commit/rahmankhanjohn/failover-budget/main)](https://github.com/rahmankhanjohn/failover-budget/commits/main)

Measure what DNS and GSLB failover actually costs: the only unit that matters is what users experience.

## How it works

```
visible_recovery = probe_detection + remaining_ttl + cache_propagation

  probe_detection   = probe_interval x fall_threshold (when the LB notices)
  remaining_ttl     = worst case, failure right after a resolver cached
  cache_propagation = resolver and client caches beyond TTL expiry
```

Also measures the real cache hold of a resolver from wherever you run it,
using a minimal DNS client over UDP (no dependencies).

## Quick Start

```bash
# Install (zero dependencies, Python 3.10+ required)
pip install -r requirements.txt

# Run against your app
python failover_budget.py --host yourapp.example.com

# JSON output for scripting
python failover_budget.py --host yourapp.example.com --json
```

## CLI Reference

```
python failover_budget.py --host HOST [--resolver RESOLVER] [--ttl SECONDS]
                          [--cache SECONDS] [--target SECONDS] [--json]
```

Exit code 0 if within target, 1 if over.

## Budget examples

### Within target

Exit code: `0`.

```bash
python3 failover_budget.py --ttl 30 --target 60 --cache-propagation 0 --json
```

```json
{
  "probe_detection_seconds": 15.0,
  "remaining_ttl_seconds": 30.0,
  "cache_propagation_seconds": 0.0,
  "user_visible_recovery_seconds": 45.0,
  "target_seconds": 60.0,
  "verdict": "WITHIN_TARGET"
}
```

### Over target

Exit code: `1`.

```bash
python3 failover_budget.py --ttl 60 --target 60 --cache-propagation 0 --json
```

```json
{
  "probe_detection_seconds": 15.0,
  "remaining_ttl_seconds": 60.0,
  "cache_propagation_seconds": 0.0,
  "user_visible_recovery_seconds": 75.0,
  "target_seconds": 60.0,
  "verdict": "OVER_TARGET"
}
```

### Cache holdover dominates with a 600-second TTL

Exit code: `1`. At run time the CLI adds `Calculated <today's date>.` before the tool URL.

```bash
python3 failover_budget.py --ttl 600 --target 60 --cache-propagation 900 --report
```

```text
Failover budget: 25m 15s user-visible recovery against a 1m 0s target (over target by 24m 15s). Breakdown: probe 15s, address memory 10m 0s, cache holdover 15m 0s. Top suggestion: Cache holdover is 59% of the budget. Run --measure-cache against your users' resolver to replace the guess with a number. Tool: https://github.com/rahmankhanjohn/failover-budget
```

## Measured recovery

At 99.9% availability, the annual downtime budget is 525.6 minutes.
The [measurements](docs/MEASURED.md) come from two separate experiments and are never pooled.

| Experiment | Median recovery | Annual budget at that recovery time |
| --- | --- | --- |
| Lab drill | 56.426 s | 558 failovers per year |
| Production canary (synthetic DNS, 20 final runs plus 1 validation) | 62.603 s | 503 failovers per year |

For public DNS over HTTPS at TTL 60, the median delay after DNS recovery
was 0.224 s with Google and 0.257 s with Cloudflare.

## Tests

Run the 53 tests offline with `python3 -m unittest discover -p 'test_*.py'`.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
- [Changelog](CHANGELOG.md)

## License

MIT License - see [LICENSE](LICENSE)

## Author

Rahman Khan | Products and Solutions at Pico Public Cloud
[LinkedIn](https://linkedin.com/in/rahmankhanjohn) | [GitHub](https://github.com/rahmankhanjohn)