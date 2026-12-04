# ProxyCat core fixes

The submodule stays pinned to the upstream, fetchable commit. Do not commit a
local-only submodule pointer. `build.py libmihomo` (including obfuscated builds)
applies `*.patch` here in sorted order **before** Go dependency resolution and
compilation. An exact reapplication is a no-op; upstream drift or conflicting
local edits fail the build rather than silently omitting a fix.

For manual Go work and CI:

```sh
git submodule update --init --recursive
python3 build.py mihomo-patch
(cd mihomo && go test -race ./adapter ./adapter/provider ./adapter/outboundgroup ./common/queue ./hub/route -count=20)
(cd libmihomo && GOTOOLCHAIN=auto go test ./...)
python3 -m unittest discover -s tools/tests -t . -v
```

## Global probe scheduling

`adapter.Proxy.URLTest` is the shared node-level entry point for background
health checks, provider checks, group delay and individual node delay. A single
process-wide semaphore admits at most **4** network probes, on all platforms.
Concurrent calls on the same Proxy object with the same URL, expected status,
unified-delay setting and per-node timeout share one operation/history update.
Distinct proxy objects are not merged by name: identical display names need not
identify the same endpoint. No result cache or protocol implementation changes.

Queueing is cancellation-aware and does not mark untested nodes dead. Each
waiter can cancel independently; the shared operation is canceled when its last
waiter leaves. Health-check, fallback and individual REST per-node timeouts start
after admission. The group REST `timeout` remains an **overall batch deadline**,
including queue time: large groups may return only completed results under that
budget, as before. Explicit parent deadlines and client disconnects always take
precedence. Calls without a per-node budget use a 30-second probe ceiling.

The mixed-path regression uses the real GroupBase, compatible providers,
HealthCheck and Proxy.URLTest with fake dial adapters (no external nodes). The
original 120-node fanout admitted 120 concurrent dials; the fixed shared entry
point peaks at 4. Race stress also exposed unprotected queue length reads in
history Last/Pop; both checks now occur under the queue lock.

This bounds *probe* handshake pressure, not all runtime memory. It does not claim
an iOS RSS reduction measured on-device and does not close user connections or
add a speculative memory-warning cancellation hook. Validate tunnel RSS and
long-running health checks on an iOS device before release.

When upgrading mihomo, reverse the old patch before checkout if necessary,
review/rebase it onto the new upstream commit and rerun the tests above. Keep
local edits backed up; the build never resets or overwrites them automatically.
