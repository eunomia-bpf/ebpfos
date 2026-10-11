# Immutable record guards: candidate withdrawn

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Recognize a mandatory header sentinel and express its unit-stride cursor as a scalar recurrence | **0**. Scoped `regs_query_register_name` reaches a later global pointer-return rejection; candidate withdrawn | None: all four focused stock KVM loads reject; no body execution |

WK `222602` records this core register lookup as compiled but rejected at
the end of its 352-byte immutable table, with no blocking dependencies.
Its NULL sentinel is row 21. The existing matcher requires a latch test and
a canonical loop preheader; this source has a header test and an entering
branch that can return an early match.

Broadening only the mandatory-test check emits byte-identical code: 14 body
instruction slots, `-EACCES`, 178 processed instructions in both arms. An
explicit scalar recurrence reaches the real sentinel while retaining the live
name load and both source exits: 15 slots, `-EINVAL`, 173 processed instructions.
The remaining diagnostic is `At subprogram exit the register R0 is not a
scalar value (map_value)`. This supplies no admission gain. The product header
is restored; pointer exports remain a typed-memory-model obligation.

LLVM 18.1.3/BPF v3; four-vCPU stock KVM, canonical image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`,
limits unchanged. Only the table plugin differs within each pair; baseline
objects are identical across both attempts. No whole-image round, closure
fixture or differential ran. Additional source-only inspections of
`default_pointer`, `pfn_range_intersects_zones` and `si_mem_available` do not
establish another eligible admission repair.

Raw `results/v-record-sentinel-guards-20261011/`, retained as
`results/v-record-sentinel-guards-20261011.tar.gz`, contains both compiler
snapshots, scripts, selected units, emitted objects and complete guest logs.
Canonical inputs remain referenced in place. The loaded candidate header is
in `final/compiler/source/componentizer/idioms/constant_record_tables.h`;
`derived/withdrawn-final-header.h` also retains subsequent untested cleanup.
[Key verdicts and identities](RECORD-SENTINEL-GUARDS-20261011.csv).
