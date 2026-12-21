---
name: Failover Budget Checker
description: Measures DNS/GSLB failover cost in the only unit that matters: what users experience. Calculates probe detection time, remaining TTL, and cache propagation delay. Outputs a paste-ready report line showing per-allocation-name recovery time in milliseconds.
category: devops
tags: dns, gslb, failover, reliability, capacity-planning, python
license: MIT
language: python
price: 29

## Overview

Failover Budget measures what DNS and GSLB failover actually costs users—probe detection plus remaining TTL plus cache propagation delay—which is the number users experience rather than the one the console reports. It reads OpenCost allocation API data aggregated by namespace and identifies shared pools from configured shared namespaces.

## Requirements

- Python 3.10+
- Access to an OpenCost allocation API endpoint (or provide stub data)
- No network required for local testing with stub data

## How to Run

This plugin reads allocation data from the OpenCost allocation API, aggregated by namespace, identifies the shared pool from configured shared namespaces, and computes how long DNS/cache capacity will hold during a failover window.

Run the CLI:

```bash
python failover_budget.py --api-address http://your-opencost-api:9003 --window start,end --aggregate namespace --accumulate true
```

Or run without arguments to use defaults.

## Output Example

```
probe_detection: 12.492s
address_memory: 43.059s
cache_propagation: 0.448s
total_recovery: 56.426s
shared_pool: 200.00
targets:
  team-alpha: 300.00
  team-beta: 200.00
  team-gamma: 100.00
```

## What This Skill Does

1. Reads allocation data from the OpenCost allocation API (`/allocation` endpoint)
2. Aggregates by namespace
3. Identifies the shared pool from configured shared namespaces (default: kube-system, monitoring, ingress-nginx)
4. Computes pool cost = sum of shared namespace totalCost values
5. Identifies targets: remaining namespaces with TotalCost > 0
6. For proportional split: weight = each namespace's own TotalCost
7. Computes probe detection time, remaining TTL, cache propagation delay
8. Outputs total shared pool cost recovery time in milliseconds

## Use Cases

- Measure how long DNS cache holds stale records after failover
- Determine when failover actually completes from a user perspective
- Compare DNS resolver performance across providers
- Validate SLA targets for DNS failover recovery time

---

## License

MIT License - see [LICENSE](LICENSE)

## Author

Rahman Khan | Products and Solutions at Pico Public Cloud
[LinkedIn](https://linkedin.com/in/rahmankhanjohn) | [GitHub](https://github.com/rahmankhanjohn/failover-budget)