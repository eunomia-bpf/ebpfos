# Access cleanup after continuation publication fails

**Question.** If storing a continuation fails after reserving access, may that
reservation remain until registered work finishes? Does releasing only the
failed entry's reservation preserve existing work and allow migration afterward?

**Setup.** A real kernel hash map has capacity for one continuation. The first
parent reserves access, publishes key 0, updates the counter and returns. A
second parent reserves access and tries key 1 while key 0 is still pending;
the real map update fails. Three policies omit this failed attempt, leave its
reservation behind, or release its one reservation on the error path. Admission
then closes, copying is attempted, key 0 completes, and copying/read are tried
again. Sixteen trials per policy run in separate native Linux and stock-JIT KVM
guests. Both guests use real kernel maps, not injected failure booleans.

**Result.** Per guest, all **32 attempted second publications return -E2BIG=-7**;
key 1 stays absent and the failed entry performs no counter update. All **16
missing cleanups** leave count 4 after key 0 completes, so later copying and
reading still reject with 16. All **16 own-reservation cleanups** preserve key
0's protection, reject early copying, then copy and read correctly after its
continuation completes. The successful counter/marker values match the
no-failure control under every policy; the leak blocks progress.

Native and JIT match **96 trials / 640 source entries**. All **48 loads admit**:
208 BPF instructions, 1,042 JIT bytes, one function, unchanged 1,000,000 verifier
work limit. First builds, guests and extraction pass; unexpected errors and
recursion misses are zero.

**What it teaches.** Finishing every published continuation does not account
for a reservation whose record was never published. Failure cleanup must
release that entry's access while preserving existing reservations. This
measures one real storage-capacity failure, not general allocation failure,
retry, owner death or replacement liveness.

[Analysis](analysis.md), [cases](cases.csv), [events](events.csv),
[summary](summary.csv), [admission](admission.csv), [attempts](attempts.csv),
[maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed evidence remains under
`results/proto-migration-access-publish-failure-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-publish-failure/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-publish-failure/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
