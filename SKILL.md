---
name: Failover Budget Checker
description: Measures what DNS and GSLB failover actually costs users. Calculates probe detection time, remaining TTL, and cache propagation delay. Measures the real cache hold of a resolver over UDP with zero dependencies. Exit code 0 if within target, 1 if over.
category: devops
tags: dns, gslb, failover, reliability, capacity-planning, python
license: MIT
language: python
price: 29

## Overview

Your dashboard says failover completed in seconds. Your users still see errors for minutes. The gap is the failover budget: probe detection time, remaining TTL, and cache propagation delay combined.

This tool measures that gap. It calculates visible recovery time as:

```
visible_recovery = probe_detection + remaining_ttl + cache_propagation
```

It also measures the real cache hold of a resolver from wherever you run it, using a minimal DNS client over UDP with zero dependencies.

## Requirements

- Python 3.10+
- Network access to DNS resolvers (UDP port 53)
- No other dependencies: uses only the Python standard library

## How to Run

Run the CLI against your application host:

```bash
python failover_budget.py --host yourapp.example.com
```

With a specific resolver:

```bash
python failover_budget.py --host yourapp.example.com --resolver 1.1.1.1
```

With JSON output for scripting:

```bash
python failover_budget.py --host yourapp.example.com --json
```

With a custom target SLO:

```bash
python failover_budget.py --host yourapp.example.com --target 30
```

Exit code 0 if recovery is within target, 1 if over. Use --json for scripting.

## Output Example

```
FAILOVER BUDGET: yourapp.example.com
=====================================

probe_detection   15.0s   how long until the load balancer notices
remaining_ttl    300.0s   how long clients keep the old address
cache_propagation 60.0s   the part nobody measures

TOTAL RECOVERY   375.0s

TARGET           60.0s
STATUS           OVER BUDGET by 315.0s

Resolver cache hold (measured): 61.0s
```

## What This Tool Does

1. Calculates probe detection time: how long until the load balancer notices a failure (probe_interval x fall_threshold)
2. Calculates remaining TTL: worst case, failure happens right after a resolver cached the old address
3. Measures cache propagation: resolver and client caches beyond TTL expiry, the part nobody measures
4. Measures the real cache hold of a resolver by sending DNS queries over UDP and timing responses
5. Compares total recovery time against your target SLO
6. Returns exit code 0 if within target, 1 if over
7. Outputs JSON with --json flag for scripting and CI/CD integration

## CLI Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| --host | yourapp.example.com | The hostname to measure |
| --resolver | auto | DNS resolver to query (auto-detects or specify IP) |
| --ttl | 300 | TTL in seconds for the DNS record |
| --cache | 60 | Cache propagation seconds beyond TTL |
| --target | 60 | Target recovery SLO in seconds |
| --json | off | Output JSON for scripting |

## Use Cases

- Measure how long users see stale DNS records after a server failover
- Compare DNS resolver performance across providers by measuring cache hold times
- Validate that your DNS provider meets the recovery speed promised in your SLA
- Plan backup capacity during a known failover window
- Set realistic SLO targets based on measured recovery times rather than dashboard numbers
- Integrate into CI/CD to alert when DNS TTL changes would breach recovery targets

## License

MIT License - see [LICENSE](LICENSE)

## Author

Rahman Khan | Products and Solutions at Pico Public Cloud
[LinkedIn](https://linkedin.com/in/rahmankhanjohn) | [GitHub](https://github.com/rahmankhanjohn/failover-budget)