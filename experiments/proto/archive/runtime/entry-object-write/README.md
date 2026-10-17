# A writer holding an object before its entry permit

**Question.** Does closing entry and observing zero permits make it safe to
copy current counter state when a caller already owns a reference but has
not yet acquired its permit?

**Setup.** A counter starts at 100. CPU 0 acquires its reference and pauses
before permit acquisition. CPU 2 either leaves the counter unchanged, closes
entry and copies it immediately at zero permits, or first releases and joins
the whole caller before closing and copying. Publication replaces the owning
slot and both helpers, then reopens entry. The waiting caller atomically adds
1, 3, 7 or 19; a fresh caller adds two more than that. Sixteen trials cover
each policy in separate native Linux and stock-JIT KVM boots.

**Result.** In all 16 permit-count cases per guest, the waiting caller runs
both new helpers but increments the retained old object. Its completed update
is absent from the published counter. The final counter and fresh fetch/add's
returned old value fall short of the no-replacement history by that increment.
All 16 finish-first controls preserve both updates and their observed counts.
Native and JIT match all 96 calls / 192 helper calls each and 672 stage
rows across both boots. All 65 stock loads admit; final unexpected errors,
timeouts and recursion misses are zero.

**What it teaches.** Zero permitted calls is not whole-caller quiescence.
Ownership keeps the old object writable after its slot is replaced; copying
its earlier value cannot carry a later update into the replacement. The two
objects have legitimate separate histories. The omitted logical-counter
update is a limitation of this publication protocol, not a compiler error.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [admission](admission.csv)
and [attempts](attempts.csv). Compressed raw is retained under
`results/proto-entry-object-write-20261011-01/`. The first build and both KVM
boots succeed. No product, image, kernel or verifier change was made.

```sh
python3 experiments/proto/archive/runtime/entry-object-write/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/entry-object-write/extract.py --run results/NEW-RUN
```

The runner reuses the committed field-control orchestration, existing image
and retained header archive; `--headers` selects another complete archive.
It copies no canonical IR, BTF or image. C is the fixture input; C++ controls
libbpf's C API. Python only builds, runs and extracts reports. General
acquisition races, migration, reclamation and a compiled replacement runtime
remain open. Next question: if an old reference is exported from a completed
call, does joining that call suffice before copying and publishing state?
