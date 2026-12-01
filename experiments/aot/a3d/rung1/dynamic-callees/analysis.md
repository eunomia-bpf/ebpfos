# Match the configured image after the native-callee storage fix

## Question

Can the published dynamic callee-storage fix export the actual syscall dispatcher while keeping private symbol bindings matched to the configured source image?

## Setup

The complete rung 1 export with the refreshed production driver stopped at `x64_sys_call`: both the verified load and trusted retry returned `E2BIG`, with `too many different kernel function calls`. SECTION had already published upstream-kernel fix `cd88892a5be7f8c6f7f7d75d9997210008afbcf7`. It replaces the fixed descriptor array with storage sized to the program's actual calls, retaining existing lookup, contracts and freeing. IMAGE integrates that implementation, with no second verifier or dispatcher-specific rule.

An initial separate tool guest used that patch with the old target input set. The focused dispatcher and earlier assembly-binding controls JITed and exported. The complete export then exposed a private-symbol mismatch in `btf_prepare_func_arg_info`: its old `.str.380.10761` import was absent from the rebuilt guest. The diagnostic found the same string bytes under `.str.380` there. Matching configurations did not preserve generated private names. No partial image was linked from that failed export.

The existing `tools.aot.build` now captures the native image, native object, optimized full-LTO IR and non-LTO C modules together at `/workspaces/IMAGE-inputs/01-minimal-dynamic-matched`. This Linux 7.1.8 retained source includes the published storage fix and the previously recorded source repairs; it is not a clean pinned snapshot. That same image supplies both build-time verifier/JIT and the next native differential reference. The earlier capture and failed separate-guest attempt remain preserved.

The compiler input snapshot at `/workspaces/IMAGE-inputs/compiler-dynamic-matched` consists of hard links to the existing frozen compiler tools, with its backend replaced by the already-tested native assembly binding repair. The focused source test extracts the actual dispatcher and private-string input from the new captured IR, then uses the existing source compiler, census packaging, pool preparation and production exporter. Selection belongs only to this focused test; the supplied production recipe attempts the complete configured source set.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Complete export before storage fix | Verified and trusted loads stop at native-callee storage | `results/measure-supplied-minimal-matched-20261030/01-minimal-current-exporter-verification-kvm` |
| Separate tool guest, focused controls | Dispatcher and assembly-binding input JIT and export | `results/rung1-minimal/dynamic-callee-control-kvm` |
| Separate tool guest, complete export | Stops at a changed private read-only symbol name | `results/measure-supplied-minimal-matched-20261030/01-minimal-dynamic-callee-verification-kvm` |
| Private-symbol diagnostic | Old name exists in target; equal string bytes have another name in tool guest | `results/rung1-minimal/dynamic-callee-private-symbol-diagnostic.json` |
| Matching native/source build | Complete, including non-LTO source capture | `results/rung1-minimal/dynamic-matched-native-build.log` |
| Focused recipe, import and retained-link units | Pass | `results/rung1-minimal/dynamic-matched-focused-unit.log` |
| Fresh actual source inputs in KVM | Dispatcher and private-string input compile, JIT and export | `results/rung1-minimal/dynamic-matched-control-kvm` |
| New native image versus earlier native reference in KVM | BusyBox and virtio stdout and stderr match | `results/rung1-minimal/dynamic-matched-native-control-kvm/comparison.csv` |

Both arms of the last comparison are native images. The common comparison runner labels its second arm `aot`; its saved configuration explicitly marks this as `native-reference-control`. It is an input control, not an AOT execution claim.

## Input storage

The single KBuild directory is reused. Superseded working link products and the discarded diagnostic guest's native object/BTF were retired; raw results stay intact. Duplicate expanded old `source.bc` files were compared byte for byte with the original lowered inputs and replaced by links to those existing node copies. Old prepared `load.bc` and constants remain available for the earlier emitted packages.

The old capture's closed reusable archive `/workspaces/IMAGE-inputs/01-minimal-matched/source-compiled-and-extracted.tar.gz` restores its node inputs with `tar -xzf ARCHIVE -C /var/tmp`. Old node compiler/extraction caches are retired before the new complete compilation, keeping the workstream under its scratch allowance. The original compilation receipt is retained beside the old native inputs and at its earlier node receipt path. The complete archive retains its original source, lowering inputs and backend logs. Cleanup receipts remain under `results/rung1-minimal/`; no raw result directory is deleted.

## Limits

Focused KVM export establishes real JIT emission and relocatable export, not execution of either exported body. The native workload control establishes a bootable matching input image only. Complete new-source compilation and build-time verification belong to MEASURE and remain pending through `experiments/measure/ladder/supplied-inputs.json`, with separate new input and raw directories. No old completed stage receipt is reused for the new source capture. Full AOT linking and the native/AOT BusyBox and virtio comparison remain open.

## Conclusion

The published generic callee-storage rule resolves the observed dispatcher barrier. Its image integration also requires a coherent native/source capture: substituting a separately rebuilt guest broke private-symbol binding. The existing capture pipeline now supplies matching inputs, and the actual failure cases pass focused KVM export. Rung 1 boot acceptance still requires the complete new-source image.
