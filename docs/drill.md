# The fifteen minute drill: exact procedure

Run this quarterly. It produces the one number your runbook is missing: how long your users actually wait after a failover.

## Pre-drill checklist

- [ ] Maintenance window booked, application team notified
- [ ] Access to the primary: power control or route withdrawal
- [ ] A client machine on the user side of the resolver (office LAN or VPN)
- [ ] Packet capture running on that client (root/admin)
- [ ] This file open, timestamps noted

## Commands, in order

### 1. Record the steady state (before touching anything)

```
dig +noall +answer yourapp.example.com
```

Windows PowerShell:

```
Resolve-DnsName yourapp.example.com
```

Expected: the primary IP with your configured TTL. Write down the TTL and the answer.

```
failover-budget --measure-cache yourapp.example.com --resolver <user-resolver-IP>
```

Expected: the real cache hold of the resolver your users actually use. This is your Cache holdover term, observed rather than guessed.

### 2. Start the clock and kill the primary

Note the wall-clock time: `T0`. Power off the primary or withdraw its route.

### 3. Watch the resolver answer flip

From the client side, in a loop:

Linux/macOS:

```
while true; do echo "$(date +%H:%M:%S) $(dig +short yourapp.example.com @<resolver>)"; sleep 2; done | tee resolver-flip.log
```

Windows PowerShell:

```
while ($true) { "$(Get-Date -Format HH:mm:ss) $((Resolve-DnsName yourapp.example.com -Server <resolver> -Type A).IPAddress)" ; Start-Sleep 2 } | Tee-Object resolver-flip.log
```

Expected: the old IP repeats until the TTL expires, then the new IP appears. The timestamp of the first new answer is `T1`.

**T1 minus T0 is your Address memory term, observed.**

### 4. Watch clients stop hitting the dead site

The packet capture is already running. On the client:

```
tcpdump -ni any host <old-ip> and not port 22
```

Expected: connections to the old IP continue after `T1` (client caches live past the resolver answer). They stop at `T2`.

**T2 minus T1 is your Cache holdover term, observed.**

### 5. Measure first client success

```
while true; do
  code=$(curl -s -o /dev/null -w "%{http_code}" --connect-timeout 2 https://yourapp.example.com)
  echo "$(date +%H:%M:%S) $code"
  [ "$code" = "200" ] && break
  sleep 1
done | tee client-success.log
```

Windows PowerShell:

```
while ($true) { $code = (Invoke-WebRequest -Uri https://yourapp.example.com -Method Head -ErrorAction SilentlyContinue).StatusCode; "$(Get-Date -Format HH:mm:ss) $code"; if ($code -eq 200) { break }; Start-Sleep 1 } | Tee-Object client-success.log
```

The first 200 is `T3`. **T3 minus T0 is your user-visible recovery. This is the number.**

### 6. Compute the budget and compare

```
failover-budget --probe-interval <your-interval> --fall-threshold <your-threshold> --ttl <your-ttl> --cache-propagation <T2-T1> --target <your-target> --report
```

Use the measured cache propagation, not the default. The report line goes in the log.

### 7. Write the row

One line in the drill log (template below). One page per drill. Compare across quarters.

## Reading the result

| Observation | Dominant term | First lever |
|---|---|---|
| T1-T0 close to full TTL | Address memory | Shorten TTL on this record; measure query-load cost first |
| T2-T1 large even with short TTL | Cache holdover | Find resolvers that ignore TTL; consider anycast for the routing layer |
| T3-T2 long after DNS flipped | Probe detection or app | Check LB demote time in logs; verify shallow health check |
| Flip never happened | not a DNS problem | Health check never demoted: loosen fall threshold or fix probe target |

## What your recovery number means for your SLO

99.9% availability allows 525.6 minutes of downtime per year. Divide that by your measured user-visible recovery time (T3 minus T0) to find how many failovers you can afford:

- 2m 16s recovery: 231 failovers per year (one every 38 hours)
- 11m 15s recovery: 46 failovers per year
- 1m 29s recovery: 354 failovers per year

Cutting TTL, usually the largest term, shrinks recovery and raises the number of failovers your budget can absorb. This turns an abstract SLO ("99.9%") into a concrete operational limit you can track drill by drill.

## SRE concepts behind the failover budget

**SLI (Service Level Indicator):** user-visible recovery time, `T3 minus T0`, how long your users actually wait after a failover.

**SLO (Service Level Objective):** your internal reliability target, e.g. 99.9% availability. This is what your engineering team aims for.

**SLA (Service Level Agreement):** an external contract with customers, often with penalties if missed. Your SLO should be stricter than your SLA so you have margin.

**Error budget:** the allowable unreliability derived from your SLO. 99.9% availability leaves 0.1% (525.6 minutes per year) of error budget. If you burn through it, you pause feature work to fix reliability.

**How the failover budget maps to SRE:** your measured user-visible recovery is the SLI. Your availability target is the SLO. The number of failovers you can afford per year is your error budget in practice. The drill measures the SLI; the log tracks the trend against the SLO.

## Running it on production DNS

The drill above stops a primary and flips a record on two authorities you
control. A production zone is a different problem: you do not own the zone, and
you must not stop anything a user depends on.

The approach that worked here, on 15 December 2026, was a synthetic canary:

- Put a canary name in a live production zone, DNS-only, with a short TTL. The
  canary points at two endpoints that are yours and that no user depends on.
- Take the primary endpoint down. Because no user depends on it, the failure is
  synthetic and no user-impacting outage is caused.
- Flip the record with whatever update path production gives you. On
  Cloudflare that was one API PATCH on a single A record. The API latency is
  part of the measurement, and it is not the same term as the lab's
  authoritative write.
- Poll the resolver the way a client would, and record the same timestamps.

Two conditions differ from the lab and have to be stated next to every result.
The canary name is repeated across runs, so a cache entry can carry over, and
the probe is usually untuned because you are measuring the path, not tuning the
detector. The production canary in [MEASURED.md](MEASURED.md) says so next to
every figure it reports, and the two layers are never pooled.

The drill log carries a `layer` column for exactly this reason. Fill it in with
`lab` for a drill on a zone you control and `production canary` for a synthetic
canary on a live zone, and never average the two sets together. One more thing
to watch when you write a canary row: the three terms in a lab row add up to
the recovery, because the authoritative write is folded into the TTL term. A
canary's terms may not add up exactly, because the DNS write and the probe gap
are separate events on that path. Write the terms you measured and let the
recovery stand on its own, and say in the notes that the terms do not sum.

## Three things this drill will not tell you

Measured on a three-VM lab, a throwaway zone, and roughly 700 recoveries across
lab, public and consumer paths, plus a production DNS canary measured
separately. The numbers are in
[MEASURED.md](MEASURED.md); these are the three procedural lessons.

**1. Hold the failover past the TTL.** If you restore the primary before the
client's cache expires, the client re-resolves to a healthy primary and you
measure a restore, not a failover. At TTL 600 the restore landed at t0 + 90 s and
the client's cache had 524 s still to run, so `T1` and `T3` never appeared and the
run recorded nothing. Derive the hold from the TTL, do not hardcode it.

**2. Flip every authority.** With two nameservers, a resolver that picks the
un-flipped one gets a stale answer and the run is confounded. Flip both, log each
result separately, and read both before you count a run.

**3. Use a fresh hostname per drill.** A hostname you have drilled before still
holds a cache entry from last time, and the entry does not care that the drill is
new. One record per run, deleted after.

## Restore

Bring the primary back, verify `dig` returns it, verify client 200s, close the window. Keep the logs with the drill row.

Windows PowerShell restore check:

```
Resolve-DnsName yourapp.example.com
```
