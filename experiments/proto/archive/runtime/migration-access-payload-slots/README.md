# Separate the current binding from continuation storage

**Question.** Can repeated publication change the current key binding without
changing fields still used by a running continuation? Can storage whose entry
has completed be reused?

**Setup.** A HASH key holds a scalar slot number; an ARRAY holds three payload
slots. CPU 2 claims slot 0 and holds before reading its offset and increment.
CPU 1 publishes and completes slot 1, then publishes another continuation by
writing slot 0, reusing completed slot 1, or using distinct slot 2. Both accepted
contributions remain counted. Sixteen trials per policy run in separate native
Linux and stock-JIT KVM guests. Native entries retain pointers to shared C
slots; compiled entries retain pointers to actual ARRAY cells.

**Result.** Reusing the claimed slot changes the old increment in **all 16
trials per guest** and leaves the counter four above the accepted sum. Reusing
the completed slot and using a distinct slot preserve the old increment and
sum in **all 32 trials per guest**. Every policy drains pending work to zero,
releases access once and preserves the marker. All native/JIT observations
match: **96 execution cases / 1,440 snapshots / 192 reports / 1,344 entries**.
All **48 stock loads admit**: 442 BPF instructions, 2,297 JIT bytes, two functions
and unchanged verifier budgets. First builds, guests and extraction pass;
timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** The current binding and the lifetime of its payload are
different concerns. Fixed storage preserves a retained pointer's earlier
fields only while publication avoids that storage. The completed-slot control
works after that entry returns in this finite schedule; it is not a general
allocator or reclamation proof. Shared native slots expose the unsafe overwrite
that independent native entry copies concealed in the preceding prototype.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [reports](reports.csv), [attempts](attempts.csv),
[differential results](differential.csv), [admission](admission.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[updated lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Compressed raw remains under
`results/proto-migration-access-payload-slots-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-payload-slots/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-payload-slots/extract.py --run results/NEW-RUN
```

C is prototype input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
