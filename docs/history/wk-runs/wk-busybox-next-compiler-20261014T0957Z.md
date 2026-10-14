# Queued BusyBox compiler rerun

The active 1,012-root scoped check (`093522Z`) keeps compiler `9f631f46a`,
image `2ffcf02c2e54`, its boundary and limits unchanged. The existing serialized
queue waits for that check's complete audit and pushed analysis/CSV before
starting the following scope at committed compiler `e666c2721`.
This pin includes V's native-import prototype preservation and SC's disjoint
static-call write-span fix. The same stricter `215e4ffe8` image, native definition,
four CPUs and 4,096 MiB remain selected. Actual input hashes were read back;
no canonical IR, BTF or image was copied. P9 still keys the actual consumed
units and loaded objects; unchanged receipts are eligible for reuse.

V's separate value-record image is not selected: it derives from the older
count-bulk image and requires a matching stricter-checker handoff. Its 15 host
compilation gains are not admissions in this queue. No new batch or guest
has started, and no new compiled/own-body/closure count is claimed.
The whole-image checkpoint and its exact-image resume watcher are unchanged.

Raw plan/process receipt:
`results/wk-busybox-open-scope-20261014T093522Z/next-compiler/`.
[Key inputs](wk-busybox-next-compiler-20261014T0957Z.csv).
The queued scope will compare all 1,012 named roots with its audited predecessor;
its final publisher retains raw until its analysis and extracts are pushed.

Superseded before launch by the [verified source-frontier/stricter-checker handoff](wk-native-frontier-checker-20261014T100918Z.md) at compiler `53fbc6b67`; active `093522Z` inputs remain unchanged.
