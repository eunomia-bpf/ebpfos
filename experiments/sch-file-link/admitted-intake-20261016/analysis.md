# Scheduler intake and constant-specialized compiled calls

**237/827 scheduler functions link in place**, adding `update_deadline`.
Core91/331, fair27/87, rt5/42, deadline17/76; [all23 files](files.csv) and
[all827 originals](functions.csv) retain the other counts. No file is complete.
The807 compiled headline is reused from WK, not remeasured as a whole here.
Both initial and final KVM pairs preserve278 prior bindings and link/restore
279 across all modules. The sole new binding already emits before the compiler
change below; it is an intake gain, not a causal admission gain from that rule.

Following the preceding [42-entry contract audit](../../../archive/experiments/sch-file-link/body-providers-20261016/analysis.md),
whose arguments are all used, this step takes WK's next SCH-owned class:
15 own-body-admitted functions with missing runtime providers, plus9 admitted
functions without a fresh entry verdict. All24 are prepared in scheduler file
order. Their older retained source and WK121809 admitted source each emit13
objects, with all13 object/table pairs byte-identical. The typed-source
BTF-bearing ELF is captured before depending on another lane's scratch and
matches WK's actual ELF checksum. These are separate source histories; WK's
own-body admission is not reused as a replacement-entry verdict.
[Caller rows](arrivals.csv), [object comparisons](objects.csv).

The two I/O completion callers expose one generic compiler defect.
`wait_for_common_io` has two physical arguments after its third source formal,
the sleep state, becomes a constant. The C export kept the full source type
but dropped `ebpfos.native.constant-formals`, the existing description of
which original formals become physical arguments or constants. Equal physical
registers alone cannot distinguish different specializations of that source
function. The original compiled-import checker correctly refused the incomplete
composition.

The C++ export now preserves that existing description because it keeps exactly
the same physical formals and implementation. The C++ import checker permits
the existing Fast-to-C conversion for this case only after proving:

- Both interfaces retain complete, equal original source types and the same
  source formal count, with an actual C provider export.
- Every original formal has the same physical argument index or the same
  scalar/null constant on both sides, with its actual source/LLVM type checked.
- Every physical argument occurs exactly once in that description. Missing,
  duplicated, out-of-range and unsupported descriptions refuse.
- Physical types, address space, argument/result attributes and every direct
  call still match. Escapes, musttail calls and operand bundles refuse.

The private implementation's `DW_CC_nocall` debug marker can then be replaced
by the established public C convention while retaining every source type.
No argument value, body computation, memory permission, pointer capability,
native binding or verifier check changes. This is compiler C++; Python only
selects inputs, runs tools and extracts reports.

All40 saved providers receive a fresh preparation attempt:39 compile, while
`select_fallback_rq` retains its native-boundary refusal and keeps its previous
compiled-only body. The resulting pool still has40 unverified providers.
Only `wait_for_common_io` gains the retained constant-parameter record; its
object and field table remain byte-identical. Every provider's field table
stays identical, while7 regenerated provider executable sections change from
their historical recipes. [Provider rows](providers.csv) retain these separately;
no provider is newly credited as independently verified or linked.

The same24 callers now emit **15 rather than13**. Both I/O completion wrappers
advance past the checked import. Twelve common caller objects/tables remain
byte-identical; `get_params` changes executable bytes after provider refresh,
keeps the same fields and still rejects in KVM. This broader refresh is not
presented as a bytecode-isolated compiler experiment. The actual I/O provider's
byte identity and the controls isolate the missing parameter record.
[Preparation dependency edges](preparation-causes.csv).

All four KVM arms link/restore279, including237 scheduler entries, with zero
cold-link/controller errors or duplicate observations. The initial pair offers
291 emitted entries and rejects12; the final pair offers293 and rejects14.
Each ordinary workload succeeds. Each injected-failure arm reports the expected
workload failure and restores every binding. All **8388 entry-byte observations
match** across these four arms. [Arms](arms.csv), [entry observations](entry-bytes.csv).

Both new I/O objects retain the real verifier failure in `wait_for_common_io`:
storing the address of a stack wait-list node into the kernel completion list
is rejected as **stored value is not a BTF pointer**. U/V need a checked
representation and lifetime for that source stack object while it is linked
in the kernel wait list. The import fix supplies neither. Other actual load
errors and native-entry refusals remain in [caller rows](arrivals.csv) and raw
verifier logs; P/SC/RT still own unavailable interfaces, closed dispatch and
entry availability. No rejection is suppressed to increase the linked count.

All17 new controls pass. The scalar positive case supplies4097 host
return/store pairs and BPF code generation. The controls retain different-constant, missing-map, invalid-index/width/kind,
source-record, escaped-address and physical-call-attribute refusals; matching
scalar and null projections succeed and repeated import conversion is
idempotent. Existing12 source-C controls pass4097 host pairs and24 packet
controls pass1285 pairs. [All53 controls](controls.csv), [counts](control-counts.csv).
The inherited source/header comparison and [diagnostics](diagnostics.csv)
retain provider-refresh refusal, a collector syntax fix, and an initially
incorrect comparison of a raw BTF section to a checksum of its enclosing ELF.
The corrected whole-ELF comparison matches. No setup failure supplies compiler
or execution credit. A separate retained diagnostic identifies five-versus-one
private read-helper prototypes after ODR coalescing; that issue is not repaired
or hidden by this rule.

Raw evidence is `results/sch-admitted-intake-20261016-02/`: actual commands,
both source manifests, preparation/import logs, controls and
`kvm-{initial,final}/{compiled,failure}` verifier/link/rollback receipts.
Execution uses the unchanged
`results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
LLVM18.1.3, BPFv4,7369 original registered IDs; vmlinux SHA256
`20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
The historical2048 subprogram cap remains distinct from pristine stock256;
no kernel, budget, verifier semantic, registration or whole-image change is
made. This is a61-original source scope with at most293 entry offers, retaining
the278-entry regression set. Individual function hits, Linux state/return
differentials and per-call costs are unmeasured. There are zero new timing
samples. The separate native oracle remains the preceding retained native run.

`compiler.zip` retains exact owned C++ sources, headers, tools and tests;
`inputs.zip` retains selected sources and all compiler intermediates;
`orchestration.zip` retains the frozen runtime/controller and run recipes.
Inherited tools are the preceding SCH compiler archive; the two changed C++
tools are rebuilt with its unchanged headers, with commands retained.
[Source comparison](source-comparisons.csv), [archive readback](archives.csv).
The old source producer remains at
`results/sch-native-link-20261016-01/source-producer-vmlinux.gz`; the matching
current typed-source ELF is compressed beside this run's receipts.

The stable `current-functions.json.gz` preserves278 prior artifact triples and
adds `update_deadline`, for279 verified linked/restored bindings. Separately,
`compiled-providers.json.gz` contains40 stable **unverified** body triples,
without native entry sites. RT can consume the verified binding immediately;
the latter manifest only supplies ordinary checked compiled imports. After feature commit `581e444ce` was pushed, all three archives passed a
second full readback and the owned build was removed. All957 stable artifact
paths remain:837 for279 verified entries and120 for40 unverified providers.
Zero SCH build trees remain. Borrowed and raw evidence remain.
[Retirement](retirement.csv).
