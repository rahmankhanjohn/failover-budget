# failover-budget

![Tests](https://github.com/rahmankhanjohn/failover-budget/actions/workflows/test.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
[![XERJ Corpus Hub contributor](https://hub.xerj.org/contributors/rahmankhanjohn/badge.svg)](https://hub.xerj.org/contributors/rahmankhanjohn)
[![Setup manual](https://gitmanual.com/rahmankhanjohn/failover-budget/badge.svg)](https://gitmanual.com/rahmankhanjohn/failover-budget)

![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)
![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)
![Tests: 53](https://img.shields.io/badge/tests-53%20passing-brightgreen.svg)
![Release: v1.7](https://img.shields.io/badge/release-v1.7-blue.svg)
[![GitHub stars](https://img.shields.io/github/stars/rahmankhanjohn/failover-budget?style=social)](https://github.com/rahmankhanjohn/failover-budget/stargazers)
[![Last commit](https://img.shields.io/github/last-commit/rahmankhanjohn/failover-budget/main)](https://github.com/rahmankhanjohn/failover-budget/commits/main)
[![Good first issues](https://img.shields.io/github/issues-search/rahmankhanjohn/failover-budget?label=good%20first%20issues&query=label%3A%22good%20first%20issue%22)](https://github.com/rahmankhanjohn/failover-budget/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
[![Help wanted](https://img.shields.io/github/issues-search/rahmankhanjohn/failover-budget?label=help%20wanted&query=label%3A%22help%20wanted%22)](https://github.com/rahmankhanjohn/failover-budget/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22)
[![Discussions](https://img.shields.io/github/discussions/rahmankhanjohn/failover-budget)](https://github.com/rahmankhanjohn/failover-budget/discussions)
[![Open pull requests](https://img.shields.io/github/issues-pr/rahmankhanjohn/failover-budget)](https://github.com/rahmankhanjohn/failover-budget/pulls)
[![Open issues](https://img.shields.io/github/issues/rahmankhanjohn/failover-budget)](https://github.com/rahmankhanjohn/failover-budget/issues)
[![Downloads @ latest](https://img.shields.io/github/downloads/rahmankhanjohn/failover-budget/latest/total)](https://github.com/rahmankhanjohn/failover-budget/releases/latest)

Measure what DNS and GSLB failover actually costs, in the only unit that matters: what your users experience.

## Support this project

- Ask a question or propose a measurement in [Discussions](https://github.com/rahmankhanjohn/failover-budget/discussions).
- Pick up a [good first issue](https://github.com/rahmankhanjohn/failover-budget/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) and read [CONTRIBUTING.md](CONTRIBUTING.md).
- Read [.github/CODE_OF_CONDUCT.md](.github/CODE_OF_CONDUCT.md) before joining in.

```
visible recovery = probe detection + address memory + cache holdover
```

Most teams believe their failover takes thirty seconds because the load balancer console says so. The console measures the appliance decision. Users experience probe interval times failure threshold, plus the address memory still held in resolvers, plus cache holdover beyond the TTL. This tool adds the terms up.

## The equation

```mermaid
flowchart LR
    A["Probe detection<br/>12.5s<br/>5s interval x 3 failures"] --> B["Address memory<br/>43.1s of 60s<br/>TTL left when record changed"]
    B --> C["Cache holdover<br/>0ms<br/>new answer to first 200"]
    C --> D["User-visible recovery<br/>56.4s<br/>not the 12.5s the console reports"]

    style A fill:#27ae60,stroke:#145a32,color:#ffffff
    style B fill:#e74c3c,stroke:#922b21,color:#ffffff,stroke-width:3px
    style C fill:#f39c12,stroke:#935116,color:#ffffff
    style D fill:#34495e,stroke:#1c2833,color:#ffffff,stroke-width:3px
```

Those four numbers are measured, not modelled: run `rerun-kp02`, 13 December 2026, one
client, both authorities flipped, every timestamp taken from a raw log. The TTL
term is 76% of the answer in that run. **The term that dominates is the one nobody
instruments.**

## The evidence

This tool did not come from a whiteboard. A three-VM lab, a disposable delegated
zone and a repeatable drill produced roughly 700 measured recoveries across lab,
public and consumer paths. A synthetic canary on a live production DNS zone was
measured separately on 15 December 2026. All of it, with method and caveats, is
in [docs/MEASURED.md](docs/MEASURED.md).

Headline findings:

| Finding | Number |
|---|---|
| Post-DNS tail (cache holdover) | **0.000 s in the final public, local, TTL-arm, curl, browser, mobile and production-canary sets** |
| The one measured exception | Public DoH at TTL 60, a 0.224 s to 0.257 s median tail |
| Public resolver medians, four operators, 80 final runs plus 20 validation | agree within 31 ms at 47.1 s |
| Address memory in a 60 s TTL run | 43.1 s, not 60 s |
| TTL 600 against TTL 60, 20 runs each | 524.5 s against 44.2 s, a measured 11.9x |
| Query load, TTL 60 against 600 | measured 8.2x, not the arithmetic 10x |
| Google DoH against local resolver, TTL 60 | 14.1 s against 44.2 s |
| Production canary, 20 final runs plus 1 validation | 62.603 s median recovery, 0.000 s post-DNS tail |
| A DoH client's hold at TTL 600 | about 17 s. The TTL does not govern it |

The DoH row is the one worth reading twice. A local resolver held a dead address
for 524 s of a 600 s TTL. Two public DoH resolvers dropped it in about 17 s, the
same as at TTL 60. **Shortening the TTL reaches clients using a resolver you run.
It does nothing measurable for a client on a public DoH resolver**, where the hold
is that resolver's revalidation policy.

## Two evidence layers

| Layer | Where it ran | What it can say |
|---|---|---|
| Lab drill | Three VMs, a disposable delegated zone, a PowerDNS controller | The full decomposition of the equation and the TTL scaling, on a zone that belongs to nobody |
| Production canary | A synthetic canary name on a live production DNS zone | That the post-DNS tail behaves the same way on production DNS. It is not a production outage measurement |

**The two layers are never pooled.** The lab drill flipped both
authorities with a PowerDNS controller. The production canary flipped one A
record with a Cloudflare API PATCH, on a repeated canary hostname, with an
untuned probe. Their medians are reported side by side and never added together.

## The fifteen minute drill

The complete drill procedure with exact commands, expected outputs, and a log template:

- [docs/drill.md](docs/drill.md) - what to run, what to record, how to read the result
- [docs/drill-log-template.csv](docs/drill-log-template.csv) - one row per drill, compare across quarters

## Operator runbook

The tool includes a built-in operator runbook with step-by-step commands:

```bash
failover-budget --runbook     # full step-by-step guide with dig, curl, tcpdump, HAProxy
failover-budget --diagnose    # symptom-based decision tree for a failing failover
```

The runbook covers:
- What DNS is actually returning (dig)
- What the resolver thinks the TTL is (dig @resolver)
- Whether the application is responding (curl)
- Whether traffic is flowing (tcpdump)
- Whether the health check is lying (HAProxy logs)
- How to calculate the budget (failover-budget)
- How to run the drill (5 steps)
- Common mistakes and how to avoid them

<img width="1400" height="1048" alt="D_env_two_regions" src="https://github.com/user-attachments/81d4622f-0318-4ba1-a716-721dddca887e" />

Python 3.9+, no dependencies.

## Install and run

### Option 1: single file, no Python (Windows)

Download `failover-budget.exe` from the releases page and run it directly.

```
failover-budget.exe --probe-interval 5 --fall-threshold 3 --ttl 600 --cache-propagation 60
```

**Double-click it** and it runs in interactive mode: it asks for your probe interval, fall threshold, TTL, cache propagation and target, prints the budget, and waits for you to press Enter before closing. Nothing to type, nothing to install.

**Windows may show "Windows protected your PC" or "unknown publisher".** This binary is not code signed, so Windows SmartScreen cannot verify it. Click **More info**, then **Run anyway**.

**Verify the download before you run it.** The SHA256 of every release binary is
published in that release's notes, next to the download link. Compare it locally:

```
Get-FileHash failover-budget.exe -Algorithm SHA256
```

`dist/SHA256SUMS.txt` carries the same hash for the build that shipped in the
matching release tag. The build script regenerates it on every build, and it is
not committed to the repository. If the hash you compute does not match the
release notes, do not run the file.

To build it yourself from source:

```
build_windows.bat
```

### Option 2: from source

```bash
git clone https://github.com/rahmankhanjohn/failover-budget.git
cd failover-budget
python3 failover_budget.py --probe-interval 5 --fall-threshold 3 --ttl 600 --cache-propagation 60
```

On Windows the launcher is `py` if `python` is not on your path:

```
py failover_budget.py --ttl 600
```

Running the source version with no arguments also gives you the interactive prompt.

### Option 3: no install, one line

```
python -c "import urllib.request;exec(urllib.request.urlopen('https://raw.githubusercontent.com/rahmankhanjohn/failover-budget/main/failover_budget.py').read())" --ttl 600
```

## Measuring the real cache hold

The third term is the one people guess. This tool measures it instead, using a minimal DNS client over UDP (still no dependencies).

```
failover-budget.exe --measure-cache www.microsoft.com
```

```
Cache hold measurement
==============================================================
  Target        www.microsoft.com
  Resolver      192.168.1.1
  Declared TTL  12 seconds
  Observed hold  13s
  Cache propagation term  1s  (hold minus declared TTL)
  Samples       5
  Note          cache entry expired and was re-fetched
```

**How it works.** TTLs decay while an answer is cached. When the entry expires, the resolver re-fetches and the TTL jumps back up. That moment is the cache hold. Hold minus declared TTL is the propagation term the budget needs.

**Pick a target with a short TTL.** The measurement has to run past the TTL to see the reset, so a 300 second record means a 5 minute wait. `www.microsoft.com` (about 12s) or `api.github.com` (about 50s) give a complete result quickly. Use a record that resembles your own traffic if you want a representative number.

**The tool knows when the measurement is lying.** An anycast public resolver can return a reset that arrived before the declared TTL could possibly have elapsed. That is an edge change, not a real expiry. The tool flags it as unreliable and keeps your default cache term instead of using the bogus number. A result that says "suspicious reset at 6s, below the declared TTL of 15" is the tool doing its job.

**Measure from the network you care about.** Run it on a client site, a VPS in your region, or against the resolver your users actually use. Your resolver is not their resolver. Public resolvers are anycast: 8.8.8.8 and 1.1.1.1 answer from different edges with independent cache state, so consecutive queries can look like a reset that never happened. Measure against a single instance, your own router, your corporate DNS, or your ISP resolver.

**Measured on this repository's own lab: a DoH resolver is a different animal.**
The cache-hold measure assumes a resolver that honours the record's TTL. Two public
DoH resolvers did not, at TTL 600, holding a dead address for about 17 s against a
local resolver's 524 s. If your users resolve over DoH, measure that path
separately and do not carry a TTL-derived number into it.

**Resolvers.** By default the tool uses the resolvers configured on this machine, then falls back to public ones. Force one with `--resolver 192.168.1.1` or a comma separated list.

**In interactive mode** the calculator offers to measure the cache hold before computing the budget, and uses the measured value as the third term.

## Usage

```bash
$ python3 failover_budget.py --probe-interval 5 --fall-threshold 3 --ttl 600 --cache-propagation 60
```

```
Failover budget
==============================================================
  Detection                  15s    2.2%   5s interval x 3 failures
                                          how long until the load balancer notices
  Address memory          10m 0s   88.9%   worst case, just after a cache fill
                                          how long clients keep the old address
  Cache holdover           1m 0s    8.9%   resolvers and clients beyond TTL
                                          the part nobody measures
--------------------------------------------------------------
  User-visible recovery   11m 15s   target 1m 0s
  Result: OVER TARGET by 10m 15s

  At 99.9% availability (525.6 min/year) this budget allows 46 failovers a year.

  What to change (largest lever first)
  - Address memory is 88% of the budget. Cutting it from 600s to 60s drops recovery to 2m 15s. Trade-off: more DNS query load (rate x TTL).
  - Recovery is 11x your target. Shorter TTLs buy time. If the target stays below 1m 0s, you need Anycast for the TTL term, not another config change.

Console timestamps measure the appliance decision.
This measures what users experience.
```

Flags:

| Flag | Default | Meaning |
|------|---------|---------|
| `--probe-interval` | 5 | health probe interval, seconds |
| `--fall-threshold` | 3 | consecutive failures before demote |
| `--ttl` | 300 | DNS TTL, worst-case remaining, seconds |
| `--cache-propagation` | 60 | resolver/client caches beyond TTL, seconds |
| `--target` | 60 | recovery target, seconds |
| `--json` | off | machine-readable output |

Exit code 0 = within target, 1 = over target. Script it:

```bash
python3 failover_budget.py --ttl 300 && echo ok || echo "failover budget blown"
```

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

Exit code: `1`. The calculation date reflects the day you run the command.

```bash
python3 failover_budget.py --ttl 600 --target 60 --cache-propagation 900 --report
```

```text
Failover budget: 25m 15s user-visible recovery against a 1m 0s target (over target by 24m 15s). Breakdown: probe 15s, address memory 10m 0s, cache holdover 15m 0s. Top suggestion: Cache holdover is 59% of the budget. Run --measure-cache against your users' resolver to replace the guess with a number. Calculated 2026-12-13. Tool: https://github.com/rahmankhanjohn/failover-budget
```

## What each term means

**Probe detection.** How long before the load balancer notices the failure. Probe interval times fall threshold. Tune both in the pool monitor config (`inter 5s fall 3 rise 2` is a common shape).

**Address memory.** The TTL still outstanding when the record changes. Worst case is the full TTL: failure strikes just after a resolver cached the answer, and clients keep landing on the dead site until the record expires. Measured on this lab at 43.1 s of a declared 60 s, because the cache had already held the address for 16.9 s when the flip landed. Shorten TTL on critical records or accept the budget.

**Cache holdover.** Resolvers and clients that do not honour TTL cleanly, plus positive and negative caching layers you do not control. Measure it with a packet capture after TTL expiry rather than guessing. The lab measured it at 0.000 s in the final public, local, TTL-arm, curl, browser, mobile and production-canary sets, which is the single most useful number in the repository: once the resolver's answer changes, the client is served immediately. Public DoH at TTL 60 is the one measured exception, at a 0.224 s to 0.257 s median tail.

## Measuring the real number (the drill)

1. Pick a maintenance window and tell the application team.
2. Power off the primary (or withdraw the route).
3. Run `failover_budget.py` with your configured values alongside a stopwatch.
4. Capture client-side behaviour after TTL expiry (packet capture or synthetic probes from outside your network).
5. Record the real number. File it. Repeat quarterly.

Three things this lab learned that the drill above will not tell you:

- **Hold the failover past the TTL.** A probe window shorter than the TTL turns the
  run into a restore measurement: the record comes back before the client's cache
  expires, so the client re-resolves to a healthy primary and you measure a restore,
  not a failover.
- **Flip every authority.** With two nameservers, a resolver that picks the
  un-flipped one gets a stale answer and the run is confounded. Flip both, log each
  separately.
- **Use a fresh hostname per drill.** A repeated hostname inherits a cache entry
  from the run before it.

The budget you have never measured is a wish.

## Why this exists

Submitted to bdNOG22, Cox's Bazar, 11-14 November 2026: *The Failover Budget Equation: Measuring Real DNS and GSLB Recovery Time*. Presented at the CNCF Bangladesh meetup, 21 November 2026, Dhaka: *The Failover Budget: How long do your users actually wait?*. Submitted to APRICOT 2027, Hong Kong: *The Failover Budget Equation: measured, not calculated*.

For operators: anycast solves the TTL half of the equation at BGP convergence speed, but it does not replace health awareness. Whatever your steering mechanism, measure the user-visible number, not the appliance one.

For developers: you own the service and you are on call. CNCF cloud native stacks still leave DNS and caching as the blind spot between your observability tools and what users actually experience after failover. This tool gives you a single number, real user-visible recovery, that you can measure on your laptop and track across quarters.

## Tests

```bash
python3 -m unittest discover -p "test_*.py" -v
```

53 tests, no dependencies, no network calls in the test suite. One file guards
the measured evidence in this file and in `docs/MEASURED.md`, so a retired claim
or a drifted number fails the build instead of shipping.

## Recognition

Selected for the [XERJ Corpus Hub](https://github.com/xerj-org/xerj), an open index of reference code solutions that AI coding agents consult before writing their own. The runbook and diagnostic additions (commit f153c59) were indexed as a worked reference for DNS and GSLB failover diagnosis.

## License

MIT

## Who is this for?

**For operators:** you measure real user-visible recovery instead of trusting the dashboard. The drill becomes a repeatable runbook step; the number (t3 minus t0) goes into on-call playbooks and dashboards.

**For developers:** you own the service and you are on call. CNCF cloud native stacks still leave DNS and caching as the blind spot between your observability tools and what users actually experience after failover. You can run the whole drill on your laptop with no production access.

**Tools and processes it adds value to:**
- Runbooks: the fifteen-minute drill becomes a repeatable quarterly step
- On-call playbooks: one number (real user-visible recovery) to page on
- Dashboards: swap the appliance number for t3 minus t0
- CI pipelines: exit codes 0 (within target), 1 (over target), 2 (bad input) gate deploys

## What this means for your SLO

99.9% availability allows 525.6 minutes of downtime per year. Divide that by your measured user-visible recovery time to find how many failovers you can afford:

- 56.426 s lab recovery: 558 failovers per year
- 62.603 s production canary recovery: 503 failovers per year
- 1m 16s recovery: 414 failovers per year (one every 21 hours)
- 11m 15s recovery: 46 failovers per year
- 1m 29s recovery: 354 failovers per year

Cutting the TTL term, usually the largest, shrinks recovery and raises the number of failovers your budget can absorb, at a measured query-load cost of 8.2x going from 600 s to 60 s. This turns an abstract SLO ("99.9%") into a concrete operational limit you can track drill by drill.

Two things this lab measured that are worth carrying into any SLO conversation:

- **This is the failover term of an error budget, not the error budget.** It covers
  only the minutes a user waits because a primary failed and the record had not yet
  moved. Maintenance, deploys and dependency outages are not in it.
- **The two layers burn different parts of the same budget.** The lab drill's
  56.426 s recovery is 0.179% of a 99.9% year, so 558 of them burn all of it.
  The production canary's 62.603 s median is 0.199%, so 503 of them burn all of
  it, and 504 would exceed the budget. Which is the whole argument for
  measuring the term instead of arguing about the console number.

## SRE concepts behind the failover budget

**SLI (Service Level Indicator):** user-visible recovery time, `t3 minus t0`, how long your users actually wait after a failover.

**SLO (Service Level Objective):** your internal reliability target, e.g. 99.9% availability. This is what your engineering team aims for.

**SLA (Service Level Agreement):** an external contract with customers, often with penalties if missed. Your SLO should be stricter than your SLA so you have margin.

**Error budget:** the allowable unreliability derived from your SLO. 99.9% availability leaves 0.1% (525.6 minutes per year) of error budget. If you burn through it, you pause feature work to fix reliability. **Note the scope:** this tool measures only the failover-induced part of that budget, not the whole of it.

**How the failover budget maps to SRE:** your measured user-visible recovery is the SLI. Your availability target is the SLO. The number of failovers you can afford per year is your error budget in practice. The drill measures the SLI; the log tracks the trend against the SLO.

No telemetry in this tool. If you use it, plan to, or rejected it, tell us your environment in [the discussion thread](https://github.com/rahmankhanjohn/failover-budget/discussions/1). Operator and developer replies steer the roadmap.