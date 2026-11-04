# Publishing over an already-pending continuation

**Question.** Does a successful map publication necessarily add a distinct
pending continuation when another producer already published at the same key?

**Setup.** A returned parent holds one access reservation and publishes key 0
in a capacity-three kernel HASH map. Admission closes. CPU 2 reserves pending
1→2 and holds before publishing key 1. CPU 1 reserves 2→3 and publishes its work
at key 1, or at key 2 in the distinct-key control. CPU 2 resumes using replacement
publication (`BPF_ANY`) or insert-only publication (`BPF_NOEXIST`). Stored
continuations then complete, with copying attempts between them. Sixteen trials
per policy run in separate native Linux and stock-JIT KVM guests; all map results
come from actual kernel operations.

**Result.** All **16 replacements per guest return success** but overwrite the
competitor's accepted pending record. Its update disappears while its count
contribution remains: both stored continuations finish, pending stays one and
access stays held. Copying and the final read refuse 16. All **16 insert-only
attempts fail with actual -EEXIST=-17**; cleanup removes only their own contribution
3→2, retains the existing record and allows copying after both updates finish.
All **16 distinct-key controls** publish and complete all three continuations
correctly. No marker changes or count underflows occur.

Native/JIT match **96 trials / 1,440 snapshots / 192 reports / 1,344 entries**.
All **48 stock loads admit**: 430 BPF instructions, 2,244 JIT bytes, two functions
and unchanged verifier budgets. First builds, guests and extraction pass;
timeouts, recursion misses and unexpected execution errors are zero.

**What it teaches.** Successful replacement is not the creation of another
pending item. Count accounting must follow which work survives publication.
Insert-only refusal with owned cleanup preserves the existing work in this
schedule; distinct keys preserve both. Neither control establishes general
key reuse, source coalescing semantics or retirement.

[Analysis](analysis.md), [cases](cases.csv), [stages](stages.csv),
[reports](reports.csv), [summary](summary.csv), [attempts](attempts.csv),
[admission](admission.csv), [maps](maps.csv), [layouts](layouts.csv) and the
[extended lesson](../../../../../archive/lessons/migration-claim-versus-ready.md).
Compressed raw remains under
`results/proto-migration-access-publication-collision-20261011-01/`.

```sh
python3 experiments/proto/archive/runtime/migration-access-publication-collision/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-access-publication-collision/extract.py --run results/NEW-RUN
```

C is fixture input; C++ uses libbpf's C API; Python builds, transports and
extracts. Canonical IR, BTF, libraries and images are reused in place.
