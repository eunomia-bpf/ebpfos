# Integrate dynamic callee storage into the build-time guest

## Question

Can the real syscall dispatcher JIT and export when the upstream verifier stores native callees according to the program's actual calls?

## Setup

The complete rung 1 export with the refreshed production driver stopped at `x64_sys_call`: both the verified load and trusted retry returned `E2BIG`, with `too many different kernel function calls`. The shared upstream-kernel fix `cd88892a5be7f8c6f7f7d75d9997210008afbcf7`, already published by SECTION, replaces that fixed descriptor array with dynamically allocated storage. It applies to every program. IMAGE integrates that existing implementation; it adds no parallel verifier or special dispatcher rule.

The retained Linux 7.1.8 source tree builds a separate verifier/JIT tool guest with that published patch. The saved configuration matches the target configuration. The original native capture, configured source IR, ABI-restored BPF packages, native object and differential oracle remain unchanged. The tool guest and target are different builds, not a claim of one clean source snapshot. The tool guest keeps its image, configuration and BTF. Its redundant native object and the working link products were retired after the KVM control passed.

The focused export uses the actual failed dispatcher input and the earlier assembly-symbol binding control, with their existing frame and constant metadata. It uses the current production driver and original target native object. Raw output is retained under `results/rung1-minimal/`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Previous complete export | Stops at fixed native-callee storage, in both tiers | `results/measure-supplied-minimal-matched-20261030/01-minimal-current-exporter-verification-kvm` |
| Published patch integration and guest build | Complete | `results/rung1-minimal/dynamic-callee-kernel-integration.log`, `dynamic-callee-guest-build.log` |
| Native-call prototype and source-import units | Pass | `results/rung1-minimal/dynamic-callee-focused-unit.log` |
| Actual inputs in KVM | Dispatcher and assembly-binding control JIT and export | `results/rung1-minimal/dynamic-callee-control-kvm` |
| Retained archive rebuild regression | Pass | `results/rung1-minimal/retained-archive-regression-20261031.log` |
| Supplied recipe stage order | Pass; existing packages are reused before verification | `results/rung1-minimal/dynamic-callee-recipe-unit.log` |

## Input storage

Superseded working link products and the discarded diagnostic guest's native object/BTF were removed; raw results stay intact. Duplicate expanded `source.bc` files were compared byte for byte with the original lowered inputs and replaced by links to those existing node copies. The current prepared objects retain their `load.bc` links into the old prepared IR tree, so that tree must remain. No live BPF input was deleted.

The closed reusable archive `/workspaces/IMAGE-inputs/01-minimal-matched/source-compiled-and-extracted.tar.gz` restores those node inputs with `tar -xzf ARCHIVE -C /var/tmp` if scratch is evicted. The cleanup receipts are `results/rung1-minimal/source-copy-deduplication.json.gz`, `retired-discarded-contract-guest-objects.json` and `dynamic-callee-link-retirement.json`.

## Limits

The focused KVM result establishes JIT emission and relocatable export. It does not execute the syscall dispatcher or interrupt path, and does not establish a full AOT boot. The complete export has restarted with the new tool guest and unchanged target input set. Full image linking and the native/AOT BusyBox and virtio comparison remain pending. MEASURE owns coverage and all-rung measurement.

## Conclusion

The observed descriptor-storage failure is resolved for the actual input by integrating the already-published generic upstream fix. The ladder now uses that tested tool guest for its complete export; rung 1 boot acceptance remains open.
