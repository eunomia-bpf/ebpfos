# Wide native/eBPF composition audit, October 3

Raw: `results/r-composed-wide-20261003.tar.gz`. The [retired route ABI report](../runtime-before-end-state/composed-abi-check.md) analyzes this earlier provider cohort separately from later compiler-load censuses. The archive retains entry builds, source signatures and successive real four-vCPU KVM composition attempts. The completed `admitted11` guest identifies Linux 7.1.8 #15, Clang/LLD 18.1.3; earlier guest identities vary and remain in the extract.

The [provider CSV](r-composed-wide-20261003.tar.gz.providers.csv) records per-function compiled calls, fallback, provider and epoch separately for every saved attempt. The [diagnostic CSV](r-composed-wide-20261003.tar.gz.diagnostics.csv) preserves entry-build outcomes, explicit load refusals, aggregate results, guest exits and runner observations. In the completed admitted subset, the saved native/substituted BusyBox output blocks agree, and summed provider calls reproduce the saved aggregate. Some providers fall back and `sigaction_compat_abi` has no compiled invocation. Agreement of output and no recorded divergence does not show every selected provider executing or establish complete admission.

The wider strict attempt reports incomplete admission and exits unsuccessfully despite matching output and some compiled calls. Compiler entry assembly failures, borrowed-pointer verifier refusals and unavailable symbols remain recorded. `done_second` is a runner completion observation, not an independent workload oracle or a call count. The source-ABI guard's separate control and later full-set census are not relabelled as runs inside this archive; the linked historical report explains those boundaries.

The extraction hold was headerless `kop-current.tsv`. The [historical image-ID writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/plan/koperation_image_ids.sh) emits operation and decimal BTF function ID for the matching image's descriptor. The named supplemental CSV preserves these inputs; they are neither counters nor current portable identities. Original [data](r-composed-wide-20261003.tar.gz.001.csv) and [exception observations](r-composed-wide-20261003.tar.gz.exceptions.csv) remain intact.

The bounded run remains historical evidence for a retired native/eBPF route with native entry adapters, fallbacks and arena compatibility. [The current design](../../design.md) removes that architecture. This result supplies no current component admission, pointer authority, safe replacement proof or all-eBPF BusyBox boot. This data review streamed selected text and compared saved blocks without a new compiler/guest run or copying images, IR, BTF or objects. Storage and raw retirement are in the [inventory](INDEX.md).

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
