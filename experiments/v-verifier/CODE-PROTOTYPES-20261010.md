# Stored callback arguments

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Carry a stored function-pointer value in the existing scalar tail; retain its logical source type and stores | Canonical focused checks admit `dl_server_init` and `tasklet_setup`; completed WK `073245` gains eight former FUNC_PROTO cases (mixed artifacts, no exclusive attribution). `open_softirq` still reaches its separate unbounded-index rejection | 4,096 separate native/eBPF KVM pairs; zero differences across six output words; 2,355 returns; three named globals independently safe, 59 processed instructions |

WK `001808` reports 108 reference-size failures, including 16 `FUNC_PROTO`
rows. These are candidates, not 16 admission gains. Larger provenance/write
clusters await U's memory-model result; prior V regression repairs await WK.
The rule changes only the physical argument ABI, preserves the original
64-bit code value, and supplies no target set, data-pointer or write authority.
Invocation, unknown forwarding, atomic stores and observed type annotations
remain excluded. Per-CPU lowering is unchanged; its candidate was not checked.

Three touched Linux bodies were compiled before/after from WK's prepared units.
Canonical stock `2d3e88d9f` KVM admits the first two independently with 15/21
processed instructions; their baselines reject prototype sizes. The softirq
index still rejects. These Linux entries were loaded, never executed. Six
objects remained byte-identical after the final descriptor guard correction.
WK alone measures the whole image; no additional batch was launched.

The existing generic control constructs code-value bits through its compiled
producer, then stores and compares them through its exports; it never invokes
these values. Native boots separately on the canonical image; eBPF execution
uses the existing test-run-enabled stock image #108 (`48cdc9785170`). LLVM is
18.1.3; verifier rules and limits are unchanged. Before implementation, the
word-ABI stock control admitted on canonical Linux but invocation returned
`-524`: zero eBPF cases, no differential claim. Host checks cover three positive
shapes, seven exclusions, extracted declarations, changed bodies, stale
non-code descriptors, producer effects, native preservation and repeat runs.
Failed development checks remain recorded, including ignored front-end tag
placements and Python plugin/import shadowing. Explicit LLVM annotation
coverage establishes the compiler exclusion, not front-end tag recovery.

Raw: `results/v-code-prototype-20261010/`, retained compressed as
[v-code-prototype-20261010.tar.gz](../../results/v-code-prototype-20261010.tar.gz).
[Key CSV](CODE-PROTOTYPES-20261010.csv) records candidates, verdicts, failures,
counts and image/compiler identities. Derived inputs, exact binaries, objects,
commands and guest logs are retained; canonical IR/BTF/images were referenced
in place.

Completed WK `073245` now observes eight gains in this former prototype cohort,
listed in [the relay report/CSV](CODE-FORWARDING-20261010.md). It also admits
`regsafe` and `regs_exact`; the newer array/record/scalar repairs await a
containing run. Whole-image totals are +16 own-body and +11 closure-complete;
these mixed-artifact deltas are not an isolated count for this rule.
