# Dead native data imports in the unified cut

The final LLVM lowering now runs `function(dce)` and the C++
`u-prune-unused-externs` pass before BPF codegen. The pass removes only
declarations with no IR users; live and volatile data accesses remain.
This prevents a dead data import from becoming a BTF extern relocation.

The pinned 1,031-function BusyBox round (`results/m2-unified-typed-load-20261005/`)
compiled 784 and stock-loaded six. It had 158 first failures for missing
variable BTF. ELF relocation inspection identified 24 whose reported symbol
appeared only in BTF or debug relocations, with no executable relocation.
Those 24 were rebuilt with LLVM 18.1.3 and the same pinned source image.
All 24 compiled; the reported relocation disappeared in 21. Three still
have IR uses and remain unresolved.

The 24 objects were loaded in the pinned Linux `de109b8a1` four-vCPU KVM
guest, image SHA256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
All 24 produced one load result and the guest reached `F_GUEST_END`.
Compared with their previous load results, **21 first diagnostics moved**:
14 now stop at `bpf_ebpfos_component_fault`; six at another missing variable;
one reaches a verifier `typed_container_offset` rejection. No object was
admitted in either run. On this affected subset the metric is **24/0/0 →
24/0/0 compiled/admitted/composed**. The full 1,031-function set was not
rerun, so its last measured **784 compiled / six admitted / composition
unmeasured** remains the reference, with no claimed full-cohort delta.

Raw: `results/u-unused-extern-20261005/` (`metadata-only.tsv`,
`comparison.tsv`, `guest.log`, `decoded-guest.log`, `stock-loads.tsv`).
The real guest result shows removal of a false import dependency, followed
by the next genuine barrier; it does not establish composed execution.

## Follow-up on the remaining three

`function(instcombine,dce)` now removes a load used only by a tautological
assumption. The C++ pass removes CFG blocks unreachable from a function's
entry and dead constant-expression users before testing a declaration.
The focused test keeps reachable live and volatile imports.

All 24 same-image units rebuilt; **24/24** reported BTF-only relocations
are now absent. A second four-vCPU KVM load produced 24/24 verdicts and
`F_GUEST_END`: **24 compiled / 0 admitted** both before and after this
follow-up. Three first diagnostics moved: two to the missing component
fault import and one to another tracepoint variable. No component was
bound or run by this load-only probe. Raw output is under
`results/u-unused-extern-2-20261005/` (`comparison.tsv`, `guest.log`,
`decoded-guest.log`, `stock-loads.tsv`).

The newly pinned 1,015-function `de109b8a1` cohort has not finished its
unified build. Its compiled, admitted and composed deltas remain unmeasured;
the 24-case comparison above uses the previous matching-image cohort.
