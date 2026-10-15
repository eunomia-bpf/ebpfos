# Scheduler checked dispatch — 2026-10-15

| Group / rule | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Typed checked calls in the complete scheduler source cut | 152 calls / 117 functions | 105 calls in 71 functions advance; 47 lack source prototypes | Production importer agrees with the emitter |
| Typed symbol references, including PHI operands | 66 uses / 54 functions | 66 uses advance; combined union **114 functions**, admitted unmeasured, LLVM-validity losses **0** | Critical-edge PHI and retained private-body controls |
| Exports in the original native module | 30 dispatch types + 32 symbols requested | Host provider emits 8 dispatch types + 1 symbol; absent/incompatible originals refuse | 8 signatures × 64 inputs match in separate native/checked host processes; 5 invalid targets trap; 94 compiler controls pass |

All **827** scheduler functions from WK's `large-members.csv` remain LLVM-valid.
The first scoped attempt exposed invalid PHI insertion; native object encoding
then exposed unnamed enum-base DWARF. Both are repaired and retained with the
failures. Empty registration definitions rewrite zero calls/references. These
are compiler/native-BTF checks, **not KVM, module-cut admission or execution**.
WK's completed BusyBox headline remains **82/1,012 closure-complete**. Its latest
published 15 admission losses belong to U/V, with none assigned to SC.

P: consume [requests](scheduler-dispatch-20261015.requests.json) with
`native-function-catalog ORIGINAL_NATIVE_IR SOURCE_BTF OUTPUT_BC REQUESTS_JSON OUTPUT_DEF`
before final native optimization. Private definitions stay in that module;
missing originals refuse. [Requested declarations](scheduler-dispatch-20261015.def)
are **not registered**. Use the matching linked image/definitions with
`ebpfos-checked-indirect-lower` before existing indirect lowering. Default WK
ordering is unchanged until that image exists. The 47 remaining calls include
43 erased trace-probe signatures; global initializer references and published
eBPF ABI lifetimes also remain open.

[Key counts](SCHEDULER-DISPATCH-20261015-counts.csv),
[all function counts](SCHEDULER-DISPATCH-20261015-functions.csv),
[each entry's native/stock-interface choice](SCHEDULER-DISPATCH-20261015-entries.csv).
Raw: `results/sc-scheduler-dispatch-20261015/evidence.tar.gz`, including frozen
compiler sources, failures, commands, generated IR/object/BTF and host outputs.
Canonical IR/BTF are borrowed in place (`d391012a6ba4` / `2148e80a7b61`);
LLVM 18.1.3, pahole 1.25. No new KOperation or verifier change.
