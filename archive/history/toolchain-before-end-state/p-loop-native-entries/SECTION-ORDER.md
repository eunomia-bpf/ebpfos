# Alternatives reach U before machine lifting (2026-10-05)

Removed the old `alternativeBranchFeature` whole-template rule from the C++
machine pass. It replaced three `callbr` edges with two conditional edges
without removing the extra PHI input when default and indirect destinations
coincided. U already selects this alternatives-section form from the image's
feature table and repairs its duplicate edges. The machine pass now leaves
the original call to U. No kernel or verifier change is involved.

## Pinned unified result

The full **1,031-function actual-slot / RAW_TRACEPOINT authority cut** keeps
**13 compiled candidates → 13 (+0), zero gains and zero losses**. Extraction
still excludes 843 roots, entry conversion excludes 168. Lower failures move
**1 → 0** and codegen failures **6 → 7**. The sole changed first outcome is
`fpu_flush_thread`: malformed PHI → retained `__local_bh_enable_ip` callee's
`{rsp}` constraint. Fixing its PHI does not clear that closure.

Stock admission and composed running remain **unmeasured** in this recipe;
no guest command is configured. This landing establishes no admission or
composition increase. The earlier selected-root diagnostic without import
authority emits `fpu_flush_thread` **0 → 1**, but omits the retained blocking
callee and is not the cohort result.

Comparison is against the recorded `fc320532ced5` compiler checkpoint in
`results/m2-unified-validated-slot-20261005/current-slot/`. All C++ compiler
and authoritative-cut sources were rebuilt from that committed snapshot;
only `machine.cpp` changes. LLVM/Clang 18.1.3, canonical Linux `f696333e3`
linked IR/BTF and the pinned cohort are unchanged. The C++ splitter performs
a fresh authoritative cut; no deleted Python generator is restored or run.
Python only invokes those C++ tools and records their results.

Raw: `results/p-section-order-20261005/after/{summary,comparison}.json`,
`build.tsv`, configs, extraction/LLVM failures and selected-root arms.
One reused work variant is `.build/p-section-order/`; no image or IR resides
under results. Native ABI and final residue bitcode stay in that build tree.

## Regression

`test_section_machine_order.py` retains U's original auxiliary alternatives
template and reproduces the actual duplicate-edge PHI. Before, `verify`
rejects it with the recorded PHI diagnostic. After, it survives early U and
machine passes intact, then full U selects and repairs it. Unknown features
leave the call intact. The original x86 template and selected LLVM IR agree
on **400,000 native userspace comparisons** across both feature states,
including the independent predecessor. Both selected fixtures emit BPF
directly through LLVM. Existing machine-import and alternatives differentials
also pass. These are host diagnostics, not KVM admission or execution.

Raw: `differential-{before,after}.log`, `machine-differential.log`,
`sections-regression.log` under the same results directory. The test is in
the aggregate differential runner.

## Remaining x86 operations in the seven rejected units

LLVM API inventory inspects final pre-codegen modules, including retained
callees; LLVM's MC parser confirms the opcode names below. Sites count
unique source instruction locations across units, not duplicated closures.
Root counts overlap. Ordinary MOV opcodes below remain because they manipulate
native RSP; an ordinary scalar MOV lift cannot supply that stack context.

| Opcode | Sites | Affected roots | Remaining requirement |
| --- | ---: | ---: | --- |
| CLI | 2 | 5 | Balanced IRQ scope (Q) |
| STI | 2 | 5 | Balanced IRQ scope (Q) |
| CALL64pcrel32 | 2 | 4 | Preemption thunk / softirq native call and stack context |
| MOV64mr | 1 | 4 | Save original native RSP for stack switch |
| MOV64rr | 1 | 4 | Install native softirq stack |
| POP64r | 1 | 4 | Restore original native RSP |
| MOV32rs | 2 | 1 | FS/GS selector reads |
| RDFSBASE64 | 1 | 1 | Native FS base |
| RDGSBASE64 | 1 | 1 | Inactive GS base in retained callee |
| SWAPGS | 2 | 1 | Balanced active/inactive GS transition |
| INVLPG | 1 | 1 | Descriptor absent from pinned image's KOperation IDs (Q) |
| INVPCID64 | 1 | 1 | Address-space authority (Q) |
| LDMXCSR | 1 | 1 | Native floating-point state (Q) |
| FNINIT | 1 | 1 | Native floating-point state (Q) |
| FXSAVE64 | 1 | 1 | Native floating-point state in retained callee (Q) |

The additional section-wrapped XSAVE alternative/exception-table call in
`save_fpregs_to_fpstate` affects one root and stays with U; its variants are
not counted as selected instructions. Bound BPF descriptor byte sequences
and empty memory barriers are excluded from the x86 residue. First failures
remain four RSP constraints and three invalid x86 assembler-token cases.

Raw final-module records: `residue/*-remaining-asms.txt`, `residue/results.json`,
and `residue-mc.txt`. Next: native call/stack context for the four RSP-blocked
roots, with real admission/composition supplied by the matching direct-entry
guest round. Existing resumable-step and iterator passes are unchanged.
