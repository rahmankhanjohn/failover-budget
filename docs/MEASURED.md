# Measured results

Status: evidence collected December 2026. **These are measurements, with the
method and the caveats attached to each figure.** Nothing here is a projection.

## How to read this

Every timestamp comes from a raw log. Every derived value is a difference of two
raw timestamps, shown with its formula. No value is inferred, smoothed, or
repaired after the fact.

Where a number has a material caveat, the caveat is in the table row. A number
with a caveat that changes its meaning is still reported, because a measurement
with a known uncertainty is more useful than no measurement.

## What was measured

The testbed: two authoritative PowerDNS servers (`ns1`, `ns2`) serving a
disposable delegated zone, a primary and a secondary application endpoint in one
region, and a measurement client 8,000 km away in another. The controller polls
the primary and flips the record on **both** authorities so a resolver gets the
same answer whichever nameserver it picks.

### End-to-end runs, keep-alive client

| Run | Detection | DNS applied | Address memory | Decision to new answer | Client-visible recovery | Post-DNS tail |
|---|---|---|---|---|---|---|
| r010 | 11.326 s | 0.006 s | 51.413 s of 60 s | 51.888 s | 63.220 s | 0.000 s |

### End-to-end runs, fresh-connection client

| Run | Detection | DNS applied | Address memory | Decision to new answer | Client-visible recovery | Post-DNS tail |
|---|---|---|---|---|---|---|
| r011 | 10.696 s | 0.006 s | 50.688 s of 60 s | 51.158 s | 61.860 s | 0.000 s |

**Reading:** detection is 11-12 s and the authoritative write takes 6 ms. The
address memory term is 51 s of a 60 s TTL, and the client-visible recovery is 63 s.
So **roughly 80% of user-visible recovery is DNS holdover, not detection.**

Keep-alive versus fresh connection changed recovery by 1.4 s, which is within the
noise of a single sample each. That is a genuine finding, not a null result: with
a 60 s TTL, DNS is the bottleneck and connection reuse cannot dominate it. It does
*not* generalise to long TTLs, where a long-lived connection would keep serving a
dead address well past the DNS change.

### Mobile / CGNAT run, Grameenphone hotspot

| Metric | Formula | Value |
|---|---|---|
| Client saw the connection fail | t2 - t0 | 2.906 s |
| Client's resolver returned the new address | t1 - flip | **0.874 s** |
| Client-visible recovery | t3 - t0 | 41.350 s |
| Client failure to recovery | t3 - t2 | 38.444 s |
| Post-DNS client tail | t3 - t1 | **0.234 s** |
| Primary restored to client seeing it | t4 - restore | **60.934 s** |

Caveats that must travel with these numbers:

- **The 40.242 s "trigger to DNS flip" in the raw log is not detection time.** The
  drill script used a fixed 40 s wait. Controller detection is measured separately
  above at 12.5 s. Do not quote 40 s as detection.
- **t0 is when the stop was initiated, not when the port closed.** The 2.906 s
  includes the SSH round trip to the primary. A future run should record the
  post-stop timestamp from the primary's own clock.
- **Mobile clock alignment carries residual uncertainty.** The NTP exchange
  reported 127 ms RTT (bounding error near 64 ms), but an earlier exchange on the
  same link showed a 1241 ms offset spread. Sub-second values are indicative.

**Reading:** once the authoritative record changed, a real carrier resolver
followed within 0.874 s. But after the primary was restored, the client held the
secondary for a further 60.934 s - one full TTL. **Recovery is TTL-bound in both
directions, symmetrically.** Shortening the TTL speeds failover and failback
equally; tuning detection does neither.

### Detection, repeated

| Run | Detection |
|---|---|
| r020 | 12.470 s |
| v2 | 12.490 s |
| v3 | 14.560 s |
| r010 / r011 | 11.3 / 10.7 s |

Five independent runs put detection between 10.7 and 14.6 s, with four of five in
11-12.5 s. The controller configuration is a 5 s interval and a 3-failure
threshold, so the geometric expectation is 15 s; measurement lands slightly below
it because the health check that fails first is the one already in flight.

## An incidental finding worth keeping

A run with **no outage at all** produced **1 failed request in 780** on the same
mobile link. That is a baseline transport error rate, and it is the reason a
false-failure threshold cannot be set at zero: detection configs must sit above
the link's own noise floor.

### Query load, TTL 600 against TTL 60

Measured on 2026-12-10. One resolver (dnsmasq on the client at 127.0.0.1:5354)
queried the drill hostname once per second for 600 s windows: 5 windows at TTL
600 and 5 at TTL 60, with the TTL verified on both authorities before every
window. The client issued 600 queries in every window, so the offered load was
identical across both arms.

| Arm | Authority queries per 604 s window | Resolver queries in the arm |
|---|---|---|
| TTL 600 | 0, 0, 0, 1, 1 | 5 |
| TTL 60 | 1, 9, 9, 9, 9 | 41 |

The resolver refreshed **once per TTL in both arms**: 60 s intervals at TTL 60
and 600 s at TTL 600. The measured query-rate ratio is **8.1x** on an
equal-window basis (41 queries against 5, both arms the same length) and 8.5x on
a first-to-last basis. It is not the arithmetic 10x, and the difference is
explained below rather than rounded away.

Caveats that must travel with these numbers:

- A 604 s window against a 600 s periodic event catches the refresh only if the
  boundary falls inside it, so the per-window count at TTL 600 is a
  phase-dependent 0 or 1. The arm total, not the per-window count, is the
  estimator to use.
- The resolver was meant to be restarted cold at each window start and never
  was, so its cache carried across windows. That makes this a steady-state
  measurement, which is the quantity wanted, but no window contains its own
  fill.
- The roughly 20 s gaps between windows, where the client was not querying,
  absorbed a few expiries in both arms and lengthen the TTL 600 intervals to
  622-623 s. The gaps are a property of the load generator, not the resolver.
- 10 of the 57 authority log lines are the TTL verification dig from the
  orchestrating host, not resolver traffic. All ten fell outside their counting
  window, so the window counts were never contaminated. Verified by recounting
  every window with resolver-only queries.

## What is not yet measured

Stated explicitly rather than left implicit:

- **Public resolver distribution.** Measured: 4 operators, 20 final runs each
  (80 runs, plus 5 validation runs per operator), zero failures. The medians
  agree within 31 ms at about 47.1 s: Quad9 47.109 s, Cloudflare 47.140 s,
  Google 47.120 s, OpenDNS 47.121 s. What is still open is DoH from the Dhaka
  office, which needs a publicly delegated subdomain that has not been supplied
  yet. **Do not quote a DoH percentile until that run exists.**
- **CPE TTL clamping.** Measured: dnsmasq default 42.667 s (n=20) and dnsmasq
  with `min-cache-ttl=300` 42.867 s (n=20) landed within 0.2 s of each other, so
  the clamp never bound - the holder had already expired before the flip landed.
  Unbound with `cache-min-ttl:60` (n=24) measured 29.135 s on the same authority
  and the same TTL. Clamping is reported here only because it was measured.
- **TTL 600 versus TTL 60 with query load.** Measured, see the section above.
  What is still open is the same window from a second vantage and from a second
  resolver implementation.
- **Real production use.** None. This is a lab drill on a throwaway zone. No
  production failover figure appears anywhere in this repository, and none should
  be inferred from the lab numbers above.

## Method notes that cost time to learn

1. **Measure cache age, never assume the TTL.** The remaining-address-memory
   formula is `max(0, t_seed + configured_ttl - t_dns_update)`. In r010 the
   assumed TTL was 60 s and the measured age left 51.4 s. Assuming the full TTL
   overstates recovery by 17%.
2. **Record clock offsets between hosts.** In one run all three VMs were 2.5 s
   apart from the controlling host. Without a measured offset, the detection and
   the client-view numbers cannot be joined on one axis.
3. **Flip every authority.** With two nameservers, a resolver that picks the
   un-flipped one gets a stale answer and the run is confounded. Both must be
   flipped and both results logged separately.
4. **Start the client probe adjacent to the outage, not at the start of the
   drill.** A drill preamble of several minutes means an early probe finishes
   before the outage begins and records nothing. This cost two full runs to
   diagnose.
5. **A caching client model is a measurement artefact.** A probe that caches for
   the TTL and re-resolves on expiry queries roughly once per TTL and misses
   short-lived flaps. Poll the resolver on every iteration instead, and report
   cache age separately from declared TTL.

## Reproducing

The drill scripts, the dual-authority controller patch, and both probe
implementations live in the repository history alongside this file. The zone is
delegated at name.com to two PowerDNS servers in different regions; the whole
testbed is disposable.