# Cleanup after partially submitting a continuation group

**Question.** When one reservation covers two planned continuations but storing
the second fails, should cleanup retain its completion contribution, release
the group, or remove only the failed contribution?

**Setup.** A real kernel HASH map holds one record. The parent takes one group
reservation, publishes key 0, increments the counter and tries key 1; the map
is full. Four policies submit only one child, leave the failed child counted,
remove its contribution and release the group, or remove its contribution while
retaining the group reservation. Admission closes and copying is attempted
before and after key 0 completes. Sixteen trials per policy run in separate
native Linux and stock-JIT KVM guests. Both use actual kernel maps.

**Result.** All **48 second publications per guest fail with -E2BIG=-7**;
key 1 remains absent and key 0 remains active. All **16 retained contributions**
leave remaining=1 and block copying/reading after the stored continuation
finishes. All **16 whole-group releases** permit early copying and send that
continuation's saved-address update into the marker. All **16 failed-child-only
cleanups** retain key 0's protection, reject early copying, then match the
one-child control after completion. Returning error 7 does not undo the
parent's already performed increment or successful publication.

Native/JIT match **128 trials / 768 source entries**. All **64 loads admit**:
273 BPF instructions, 1346 JIT bytes, 1 function,
unchanged verifier budget. First builds, guests and extraction pass; unexpected
errors and recursion misses are zero.

**What it teaches.** Planned work and successfully stored work differ after a
partial failure. Cleanup must remove the failed child's contribution without
releasing the access still needed by the successful child. Releasing an entire
group is different from releasing a failed entry's separate reservation.

[Analysis](analysis.md), [cases](cases.csv), [events](events.csv),
[summary](summary.csv), [admission](admission.csv), [attempts](attempts.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-partial-group-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-partial-group/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-partial-group/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
