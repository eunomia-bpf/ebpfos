# Two replacements while an old HASH record is still in use

**Question.** Can a second same-CPU HASH-map replacement change the fields read
through a pointer retained by an already-claimed entry? Does disabling
preallocation preserve the old values?

**Setup.** A returned parent holds one access reservation and publishes key 0.
CPU 2 claims its record and holds before accessing its fields. CPU 1 publishes
and completes a successor, then publishes another at the same key with BPF_ANY.
Both publications and the intervening completion run on CPU 1; all contributions
stay counted. Compare default preallocation, BPF_F_NO_PREALLOC and default
preallocation with fields saved before the hold. Sixteen trials per policy run
in separate native Linux and stock-JIT KVM guests. Native invocations own
independent record snapshots; compiled entries retain actual kernel map pointers.

**Result.** In each attempt, all **16 late-read cases under each allocation
flag** read the last replacement's increment through the held JIT pointer.
The old entry and fresh last entry apply that increment twice, replacing the
original increment and finishing four above the accepted sum. All **16
saved-field JIT controls** preserve the sum. The native snapshots preserve it
under all three policies. Thus **32 native/JIT trial pairs differ and 16 match
per attempt**; this is a storage-model comparison, not compiler equivalence.
Every count drains to zero, access releases once and the marker stays intact.

The first compiled controller exits **10** after all 48 trials because its
non-preallocated expectation was wrong. That failure is retained. Changing only
the controller expectation and rerunning preserves the behavior; both corrected
guests pass. Both attempts together retain **192 execution cases / 2,880
snapshots / 384 reports / 2,688 entries**. All **96 stock loads admit**: 414 BPF
instructions, 2,221 JIT bytes and unchanged verifier budgets.

**What it teaches.** A valid map value pointer does not retain earlier record
contents across reuse. Neither tested allocation flag supplies that guarantee.
Independent native snapshots can hide the mutation. Saving fields preserves
this finite fixture's chosen values; moving Linux loads is not a general fix.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[differential results](differential.csv), [admission](admission.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[lesson](../../../../../archive/lessons/hash-map-value-reuse.md).
Compressed raw remains under
`results/proto-migration-access-map-storage-reuse-20261011-01/` and `...-02/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-map-storage-reuse/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-map-storage-reuse/extract.py --run results/NEW-RUN
```

To extract both published attempts, add `--first-run
results/proto-migration-access-map-storage-reuse-20261011-01` and use `...-02`
for `--run`. C is fixture input; C++ uses libbpf's C API; Python builds,
transports and extracts. Canonical IR, BTF, libraries and images are reused in place.
