# i-indirect-20261004.tar.gz

Raw: `results/i-indirect-20261004.tar.gz`. Date, storage and raw availability: [inventory](INDEX.md).

The [committed indirect-workstream history](../toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-7-count-native-calls-when-an-export-provider-is-unavailable) analyzes extracted query metadata, unavailable component exports, installed static-key reads, selected-key faults and counter/ABI repairs through Step 10. Clang/LLVM 18.1.3 produced the diagnostic objects. Real fixture KVM uses the preserved `7.1.8-00253-ge2aef8187f19-dirty #85` image, GCC 13.3.0 / GNU ld 2.42, built October 3. Saved inputs and guest lines retain exact identities.

The [export CSV](i-indirect-20261004.tar.gz.exports.csv) resolves the headerless table as native candidate / requested provider name. The [historical C++ consumer](https://github.com/eunomia-bpf/ebpfos/blob/810dae371/tools/componentizer/indirect/pass.cpp) reads whitespace-separated pairs under `EBPFOS_COMPONENT_EXPORTS`; it uses a provider only when its actual definition exists. Compiled-in targets take precedence. These deliberately unavailable mappings exercise fallback to the original counted native call; they do not declare successful exports.

The [case CSV](i-indirect-20261004.tar.gz.cases.csv) preserves load status separately from test-run errors, returned status/value and native-call accounting for every selected fixture attempt. Successful final fixtures retain compiled callback results, one counted native TSC call and null/foreign/unmatched-key faults. Earlier static-provider load failures, scalar key-read rejection, unchanged callback-path failures after map-only repairs and console-interleaved attempts remain distinct. The diagnostics preserve rejected optional BTF and libbpf fallback; successful fixture execution does not establish accepted object BTF.

Installed KVM static-key targets differ from boot initializers, and the original extracted `native_steal_clock` callback is a separate source-body diagnostic. The optimized Step 10 failure required both correct call convention and frame memory effects in ABI packing; exporting state alone did not repair the removed continuation. The saved final fixture result establishes this bounded repair on its stated image, not live component authority today.

The [outcome CSV](i-indirect-20261004.tar.gz.outcomes.csv) records the interrupted new-cohort compile attempt with its actual `not_run` guest verdicts. It never reached KVM census batches. Earlier canonical retries stop on missing matching image/IR or a changed inventory join, so no canonical gain or composed BusyBox result is inferred. These historical lessons remain useful, while native imports, arena/coexistence and their route are retired under the current design. This review ran no compiler or guest and copied no IR, BTF or image.

CSV extracts: [i-indirect-20261004.tar.gz.001.csv](i-indirect-20261004.tar.gz.001.csv), [i-indirect-20261004.tar.gz.exports.csv](i-indirect-20261004.tar.gz.exports.csv), [i-indirect-20261004.tar.gz.cases.csv](i-indirect-20261004.tar.gz.cases.csv), [i-indirect-20261004.tar.gz.outcomes.csv](i-indirect-20261004.tar.gz.outcomes.csv), [i-indirect-20261004.tar.gz.diagnostics.csv](i-indirect-20261004.tar.gz.diagnostics.csv).

Reader inspection version: 9.
Table format revision: 2.
