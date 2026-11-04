# Retrying access after the object's layout changes

**Question.** After migration makes an accessor's first reservation fail,
does successfully reserving the new version also make its saved field offset
safe to use? Must the accessor select that offset again?

**Setup.** CPU 2 checks original=0, selects counter offset 0 and holds before
its access CAS. CPU 1 claims busy, swaps counter/marker and publishes ready=2.
The writer's CAS expecting 0 fails against 2. It then reserves 2 to active=6,
either retaining offset 0 or selecting offset 8 from the newly reserved
version. An unchanged cohort supplies the actual counter history. Sixteen
trials per policy run in separate native and stock-JIT KVM guests.

**Result.** Per guest, all **16 retries retaining the old offset** successfully
reserve ready=2 but increment the marker at offset 0. Write returns, following
reads, final counter, marker and sum are wrong. All **16 retries selecting the
current offset** reserve the same version and preserve every value and return.
Both policies release back to ready=2; successful ownership and completed
release alone miss the incorrect field choice.

Native and JIT match **96 trials, 768 shared snapshots and 192 actor reports**.
Each guest executes 304 entries and 48 held writes, with zero unexpected
errors, recursion misses or diagnostic timeouts. All **48 stock loads admit**:
286 BPF instructions, 1,495 JIT bytes, unchanged 1,000,000 verifier work limit.
First builds, both guests and first independent extraction succeed.

**What it teaches.** A retry can acquire valid access to the new layout while
retaining a field address selected from the old layout. The measured control
selects the field again from the version that its successful reservation owns.
This measures one failed reservation and one retry, not a general access or
replacement protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv), [maps](maps.csv), [layouts](layouts.csv) and
[extended migration lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains in `results/proto-migration-access-retry-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-retry/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-retry/extract.py --run results/NEW-RUN
```

C supplies fixture bodies, C++ controls libbpf's C API, and Python builds,
runs and extracts. No product, image, kernel or verifier code changes;
canonical IR, BTF and images are reused in place.
