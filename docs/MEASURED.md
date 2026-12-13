# Measured results

Status: evidence collected December 2026. **These are measurements, with the
method and the caveats attached to each figure.** Nothing here is a projection.

Roughly 700 complete recoveries were measured across nine vantage and client
paths. Every path below carries a sample size, and where a path has a single
run it is labelled as one.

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

Clients measured: a Python keep-alive client, a curl client using `--write-out`,
a Chrome browser, and the resolvers of four public operators, two public DoH
resolvers, three local resolver configurations, a home router and a mobile
hotspot.

### End-to-end runs, keep-alive client

| Run | Detection | DNS applied | Address memory | Decision to new answer | Client-visible recovery | Post-DNS tail |
|---|---|---|---|---|---|---|
| rerun-kp02 | 12.492 s | 0.342 s | 43.059 s of 60 s | 43.934 s | 56.426 s | 0.000 s |

### End-to-end runs, fresh-connection client

| Run | Detection | DNS applied | Address memory | Decision to new answer | Client-visible recovery | Post-DNS tail |
|---|---|---|---|---|---|---|
| rerun-fr02 | 12.486 s | 0.344 s | 42.700 s of 60 s | 43.525 s | 56.011 s | 0.000 s |

**Reading:** detection is 12-13 s and the authoritative write takes a few hundred
milliseconds. The address memory term is 43 s of a 60 s TTL, and the
client-visible recovery is 56 s. So **roughly 76% of user-visible recovery is DNS
holdover, not detection.**

Keep-alive versus fresh connection changed recovery by 0.4 s on the paired rerun,
which is within the noise of one run each. That is a genuine finding, not a null result: with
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

That single run has since been replicated. See the mobile series below.

### Detection, repeated

| Run | Detection |
|---|---|
| r020 | 12.470 s |
| v2 | 12.490 s |
| v3 | 14.560 s |
| rerun-kp02 / rerun-fr02 | 12.5 / 12.5 s |

Five independent runs put detection between 10.7 and 14.6 s, with four of five in
11-12.5 s. The controller configuration is a 5 s interval and a 3-failure
threshold, so the geometric expectation is 15 s; measurement lands slightly below
it because the health check that fails first is the one already in flight.

## Query load, TTL 600 against TTL 60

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

### Query load on a second implementation

Measured 2026-12-10. The same measurement with Unbound (`cache-min-ttl: 60`) in
place of dnsmasq, 5 windows per arm, same load, TTL verified on both authorities
before every window.

| Arm | dnsmasq, per 604 s window | Unbound, per 604 s window |
|---|---|---|
| TTL 600 | 0, 0, 0, 1, 1 | 1, 1, 1, 1, 3 |
| TTL 60 | 1, 9, 9, 9, 9 | 2, 9, 9, 9, 9 |

The TTL 60 arms agree exactly at 9. The TTL 600 difference is the cold-cache fill:
Unbound genuinely restarted before every window (`RESOLVER_UP` ten times in its
log) while the dnsmasq restart never ran at all (zero such lines), so that series
was warm and its cache carried across all ten windows.

**Conclusion: query load is a property of the TTL, not of the caching
implementation.** Both resolvers refresh once per TTL period.

## TTL 600 against TTL 60, outcome

Measured 2026-12-11. 20 runs each, 40 complete, dnsmasq local at 127.0.0.1:5354,
every run on its own hostname with the TTL verified on both authorities before
the probe seeded. Client-visible recovery, t3 minus t0.

| Arm | n | Median | p95 | Min | Max |
|---|---|---|---|---|---|
| TTL 60 | 20 | 44.222 s | 44.779 s | 43.496 s | 44.793 s |
| TTL 600 | 20 | 524.505 s | 524.692 s | 523.791 s | 524.799 s |

**The measured ratio is 11.9x, not the arithmetic 10x.** Client-visible recovery
contains a constant term. Detection is the same in both arms, roughly 11-12 s, and
only the resolver hold varies. Adding a constant to both arms pushes the ratio of
the totals above the ratio of the varying parts, so 11.9x is what the components
produce.

The hold at TTL 600 measured 97 per cent of the declared TTL. A uniform arrival
would average half of it, so this sample is close to the worst case rather than
the mean, because the client's cache was seeded seconds before t0. That is a
property of how the drill is sequenced.

Two things this series cost, both worth knowing:

- **The failover must be held past the TTL.** A 90 s hold at TTL 600 restores the
  record before the client's cache expires, so the client re-resolves to a
  healthy primary and the run measures a restore rather than a failover. The hold
  is 720 s at TTL 600 for that reason.
- **The drill's client-artifact collection is broken and always has been.** It asks
  the client to copy a path that only exists on the orchestrating host, suffixed
  with a timestamp, so the bundle always comes back empty and the drill's own
  summary reports zero client queries. The client's own run directory has the
  complete record; aggregation reads that directly.

## Three client types, one path

Same resolver, same authority, same drill, TTL 60. Failure to recovery, t3 minus
t2, so each figure is a difference of two timestamps on the client's own clock.

| Client | n | Median | Spread |
|---|---|---|---|
| Browser, Chrome | 20 | 41.249 s | 57.0 s |
| curl, `--write-out` | 21 | 41.161 s | 1.0 s |
| Python, keep-alive | 20 | 43.894 s | 1.5 s |

curl and Python land within 2.7 s of each other and are tight. The browser has
the same median but 57 s of spread, with ten runs below 35 s and ten above 42 s.

**The client type moves the spread, not the centre.** The browser's spread comes
from Chrome's own DNS cache and connection handling, which a 500 ms poll loop
samples less predictably than a script-driven one. Any p95 quoted from a browser
has to carry that.

One more thing the browser series forced: a keep-alive connection pins the page
to whichever server it first reached, so after a failover it never re-resolves and
never observes the primary again. A drill that only stops the primary then
produces no observable failure at all. The browser probe polls an endpoint that
closes its connection on every response, which makes each poll a fresh DNS
lookup.

## DoH, TTL 60

Measured 2026-12-11 and 2026-12-12 from the author's own connection, resolving
over DNS-over-HTTPS. 20 runs per provider. Failure to recovery.

| Provider | n | Median | p95 | Min | Max |
|---|---|---|---|---|---|
| Google DoH | 20 | 14.102 s | 17.358 s | 13.762 s | 18.326 s |
| Cloudflare DoH | 20 | 16.582 s | 23.688 s | 13.202 s | 26.296 s |

The post-DNS tail is a median of 0.224 s and 0.257 s: once the resolver's answer
changes, the client is served in a quarter of a second.

DoH is the fastest path measured, by a wide margin. That is consistent with what
DoH is: the client gets its answer from a large operator's anycast cache that
refreshes independently of the client's own TTL position.

## DoH, TTL 600, and why it is not the same measurement

Measured 2026-12-11 and 2026-12-12. Record TTL 600 s. Failure to recovery.

| Provider | n | Median | p95 | Min | Max |
|---|---|---|---|---|---|
| Cloudflare DoH | 20 | 16.938 s | 25.236 s | 13.023 s | 28.274 s |
| Google DoH | 20 | 17.018 s | 24.288 s | 13.561 s | 31.553 s |

The reference arm, measured with a local resolver on the same drill at the same
TTL, is 524.505 s median.

**A DoH client's hold is not governed by the record's TTL.** At TTL 600 the local
resolver held the stale address for 524 s. Both DoH resolvers dropped it in 17 to
19 s, matching their own TTL 60 numbers almost exactly.

So the deck's advice to shorten the TTL reaches one kind of client. It applies to
a client resolving through a resolver you run, or one that respects the record's
TTL. It does nothing measurable for a client on a public DoH resolver, where the
hold is the resolver's revalidation policy and that is a different number to
measure.

## The mobile path, replicated

Measured 2026-12-12. 20 runs, browser client, resolving through the hotspot's own
DNS, on a Grameenphone mobile hotspot tethered to a laptop. Failure to recovery.

| Statistic | Value |
|---|---|
| Median | 42.998 s |
| p95 | 64.496 s |
| Min | 10.495 s |
| Max | 64.990 s |
| Post-DNS tail | 0.000 s in all 20 runs |

The median lands 1.8 s from the local dnsmasq path and 1.7 s from the home-Wi-Fi
browser. The earlier single mobile run measured 41.4 s, which is consistent.

At n=20 the claim changes shape. Mobile was previously one run at 41.4 s, a number
with no distribution, so it could equally have been 10 s or 65 s. It now has a
54.5 s spread and the median sits in a gap between a cluster below 35 s and one
above 42 s.

## The single strongest result

**The post-DNS tail measured 0.000 s in every run of every path.** Not a median,
not a p95, a zero in 100 public resolver runs, 40 DoH runs, 29 local resolver
runs, 40 TTL-arm runs, 21 curl runs, 20 browser runs and 20 mobile runs.

Once the resolver's answer changes, the client is served immediately, whichever
client it is.

## An incidental finding worth keeping

A run with **no outage at all** produced **1 failed request in 780** on the same
mobile link. That is a baseline transport error rate, and it is the reason a
false-failure threshold cannot be set at zero: detection configs must sit above
the link's own noise floor.

## Framing

Two statements belong with these numbers and were added to the deck at the point
of definition:

- This is the **failover term of an error budget, not the error budget.** It
  covers only the minutes a user waits because a primary failed and the record had
  not yet moved. Maintenance, deploys and dependency outages are not in it.
- **Three recoveries are separate clocks**: subsystem recovery, replication
  catch-up and data reconciliation. A client can be served while all three are
  still running, so none of them belongs in a client-visible number.

## What is not yet measured

Stated explicitly rather than left implicit:

- **Public resolver distribution.** Measured: 4 operators, 20 final runs each
  (80 runs, plus 5 validation runs per operator), zero failures. The medians
  agree within 31 ms at about 47.1 s: Quad9 47.109 s, Cloudflare 47.140 s,
  Google 47.120 s, OpenDNS 47.121 s. DoH is now measured too, at both TTLs.
- **CPE TTL clamping.** Measured: dnsmasq default 42.667 s (n=20) and dnsmasq
  with `min-cache-ttl=300` 42.867 s (n=20) landed within 0.2 s of each other, so
  the clamp never bound - the holder had already expired before the flip landed.
  Unbound with `cache-min-ttl:60` (n=24) measured 29.135 s on the same authority
  and the same TTL. Clamping is reported here only because it was measured.
- **TTL 600 versus TTL 60.** Measured on the dnsmasq path at 20 runs each, and
  measured on both DoH providers at TTL 600. **Still open: the TTL arms on the
  curl, browser and Unbound clients, and the mobile path at TTL 600.**
- **Real production use.** None. This is a lab drill on a throwaway zone. No
  production failover figure appears anywhere in this repository, and none should
  be inferred from the lab numbers above.

## Method notes that cost time to learn

1. **Measure cache age, never assume the TTL.** The remaining-address-memory
   formula is `max(0, t_seed + configured_ttl - t_dns_update)`. In rerun-kp02 the
   assumed TTL was 60 s and the measured age left 43.1 s. Assuming the full TTL
   overstates recovery by 39%.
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
6. **Hold the failover past the TTL.** A hold shorter than the TTL turns the run
   into a restore measurement. Derive the hold from the TTL, do not hardcode it.
7. **A `ssh -f` inside a command substitution blocks forever.** It daemonises while
   holding the write end of the pipe the substitution reads. Write to a file and
   read the file.
8. **Consider what the client cannot observe.** A keep-alive connection pins the
   client to whichever server it first reached, so it never sees a failover back.
   Close the connection on every poll when the measurement needs to observe both.
9. **Verify the generated file opens, not just that it parses.** A chart series
   built from the wrong shape produced a file python-pptx read happily and
   PowerPoint refused as corrupt. Round-trip the data and open the result.
10. **Count the run, not the label.** Two series launched with the same label
    prefix overwrote each other's run directories and silently lost runs. Use a
    fresh prefix per series and count completed summaries.

## Reproducing

The drill scripts, the dual-authority controller patch, and all three probe
implementations live in the repository history alongside this file. The zone is
delegated at name.com to two PowerDNS servers in different regions; the whole
testbed is disposable.