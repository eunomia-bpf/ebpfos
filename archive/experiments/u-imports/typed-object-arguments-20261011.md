# Typed object arguments: reader step

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| General BTF object arguments for source read-only, scalar-returning globals; preserve pointer walks across calls | WK pending. Both sampled readers were already admitted in `222602Z`; no gain claimed | Canonical `device_is_bound`: 64/64 original-source results match in a separate native Linux KVM guest |

Raw: `results/u-typed-object-arguments-20261011/`, retained compressed alongside
its archive manifest. Four affected controls only; no whole-image batch or
canonical input copy. LLVM 18.1.3; four vCPUs; kernel `094d11884` plus the existing
private execution carrier. The carrier is a diagnostic, not the kernel gitlink.
[Identities](typed-object-arguments-20261011-identities.csv),
[verdicts/messages](typed-object-arguments-20261011-verdicts.csv),
[64 comparisons](typed-object-arguments-20261011-differential.csv).

Final reader contracts admit the canonical two-level read (17 instructions)
and a loaded task pointer passed into independently verified global `task_prio`
(8). The latter is load only; its caller is the existing test entry, not a
second canonical source global. Native/BPF invalid-pointer fault equivalence
is not established: stock untrusted arguments accept even scalar address bits
and probe reads can yield zero. These contracts grant no caller provenance,
write permission, ownership or non-null field fact.

The writer candidate rejects at the caller before LRU's body, as does the
unchanged writer lowering in the final control. Writer contract emission is
withheld; it needs typed caller producers. The negative scalar-7 call rejects
and never executes. Existing strict store/lifetime controls remain recorded in
[memory-model.md](../../docs/idioms/memory-model.md). Annotation count: **0**.

Matching checks embedded layouts and every loaded object's accessed layout;
unresolved addresses retain their current lowering. Full unused-pointer graphs
incorrectly reached a different `file` layout; nominal matching alone missed
nested-layout obligations. [15 host controls](typed-object-arguments-20261011-host.csv)
pass, with five emitted arguments and seven unchanged source bodies. Two legacy
host tests fail equally with committed pass source and the same dependencies;
the chain pass produces byte-identical bitcode on the same input. Four WK recipe
checks pass. [Prior WK rows](typed-object-arguments-20261011-wk-baseline.csv)
retain the two per-CPU offset rejections. Typed CPU storage and pointer exports
remain open. New L1 recipes select this rule; frozen and stock recipes retain
their recorded pass.

The first native serial was overwritten during the retry before publication;
its summary survives, but only the final retained pair supports the 64/64
claim. Candidate BPF/verifier logs remain separate.
[Retention scope](typed-object-arguments-20261011-retention-scope.csv).

Retained archive: `results/u-typed-object-arguments-20261011.tar.gz`, 454 files; [verified manifest](typed-object-arguments-20261011-retention.csv). Loose raw is retained until this analysis and extracts are pushed.
