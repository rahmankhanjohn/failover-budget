# failover-budget

![Tests](https://github.com/rahmankhanjohn/failover-budget/actions/workflows/test.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)
![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)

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