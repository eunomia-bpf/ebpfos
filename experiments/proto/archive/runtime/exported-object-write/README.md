# A reference exported by a completed entry

**Question.** Does joining an entry before copying and publishing counter
state suffice when that entry transfers an owning reference for later use?

**Setup.** A counter starts at 100. An entry acquires its current object and
transfers the reference into a second typed owning slot. That entry returns;
its CPU 0 thread is joined before any publication. CPU 2 either leaves the
current object unchanged, copies and replaces it immediately, or first
consumes the export and completes its increment before copying. Publication
also replaces both scalar helpers. A later entry consumes any remaining
export and increments its object; a fresh entry increments the current object.
Increments are 1, 3, 7 or 19, followed by two more than that. Sixteen trials
cover each policy in separate native Linux and stock-JIT KVM boots.

**Result.** Joining only the exporter leaves a writable reference to the old
object. All 16 such publications per guest omit the later increment from
published state, although that increment completes with new/new helpers.
All 16 consume-before-copy controls preserve both updates and fetch/add
results. Native and JIT match all 144 completed source entries, 96 counter
writes and 192 helper calls each, and 672 stage rows across both boots.
All 65 stock loads admit; final errors and recursion misses are zero.

**What it teaches.** Finishing an entry does not finish the uses of references
it exports. A typed owning slot can retain an object across separate compiled
invocations. Ownership preserves its lifetime and writability; replacing
another slot does not transfer later writes into the copied state. This is a
limitation of the publication protocol, not a compiler mismatch.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [admission](admission.csv)
and [attempts](attempts.csv). Compressed raw remains under
`results/proto-exported-object-write-20261011-01/`. The first build and both
boots succeed. The compiled guest loads no test module or pause function.
No product, image, kernel or verifier change was made.

```sh
python3 experiments/proto/archive/runtime/exported-object-write/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/exported-object-write/extract.py --run results/NEW-RUN
```

The runner reuses committed KVM transport, the existing image and retained
header archive; `--headers` selects another complete archive. C is fixture
input; C++ controls libbpf's C API. Python only builds, runs and extracts.
Canonical IR, BTF and images are never copied. This finite ordered experiment
does not establish arbitrary alias discovery, revocation or concurrent
migration. General reference enumeration and quiescence remain open.
