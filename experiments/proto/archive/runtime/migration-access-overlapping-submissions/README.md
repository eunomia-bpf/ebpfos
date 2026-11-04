# Ownership words for overlapping submissions

**Question.** May two overlapping submissions share one publication/cleanup
ownership word, or can completing one remove the other's failure-cleanup
responsibility? Does a separate word for each submission preserve accounting?

**Setup.** A parent takes one reservation, increments a counter, publishes key
0 in a capacity-two kernel HASH map and returns. Admission closes. CPU 2 adds a
contribution and claims publication ownership, then holds before publishing key
1. CPU 1 adds another contribution and really publishes key 2. Its continuation
and key 0 complete before the held key 1 publication fails. Policies use one
shared ownership word or separate words. A control keeps the shared word but
runs failure cleanup before the other continuations complete. Sixteen trials
per policy run in separate native Linux and stock-JIT KVM guests; both use
actual kernel maps.

**Result.** All **48 second submissions per guest publish key 2**, and all
**48 held first publications fail -E2BIG=-7** because keys 0 and 2 occupy the
map. All **16 shared-word cases** let key 2's completion clear the word before
key 1's failure cleanup. Cleanup refuses, leaving phantom pending work and
access held after both stored continuations finish; copying/read reject 16.
All **16 separate-word cases** preserve the held producer's cleanup ownership
and release access correctly. All **16 cleanup-first controls** also finish
correctly. Every published update and marker is preserved under every policy.

Native/JIT match **96 trials / 1,440 snapshots / 192 reports / 1,152 entries**.
All **48 stock loads admit**: 485 BPF instructions, 2524 JIT bytes,
2 functions, unchanged verifier budgets. First builds, guests and
extraction pass; zero timeouts, recursion misses or unexpected errors.

**What it teaches.** One group reservation may protect several contributions,
but one submission's completion must not clear another's cleanup ownership.
Separate ownership words preserve the measured accounting. The successful
shared-word control shows only its finite completion order, not general drain.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-overlapping-submissions-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-overlapping-submissions/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-overlapping-submissions/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
