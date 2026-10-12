# Native IRQ flags differential

Raw: `results/p-native-irq-differential-20261012/` (compressed, retained).
[Paired CSV](native-irq-differential-20261012.csv): 4,096 rows, 257,507 bytes.
[Image and run counts](native-irq-differential-20261012-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Original registered `native_save_fl`; compiled caller arithmetic | 0 original bodies; WK pending | 4,096/4,096 complete flags snapshots and IF-derived outputs match across four CPU affinities |

Separate four-vCPU/1-GB KVM guests use the same new fourteen-entry image.
The oracle calls the existing original native C flags service through BPF
transport; the candidate imports the original `.noinstr.text` assembly body.
Both callers admit at 20 instructions/108 JIT bytes and execute; every full
snapshot is 582. The IF contract and complete observed snapshots match, without
claiming other IRQ contexts or CLI/STI state transitions. Both guests request
power-off and are reclaimed in 8.569/9.538 seconds, with 240-second owned limits.

Image: `.build/p-native-irq-image-20261012/image`. Its thin archive references
the retained thirteen-entry objects in place, replacing only the registration
object from kernel `6c3903a85`; Linux regenerates initcall order, BTF, kallsyms
and the compressed boot header. Original thirteen contracts are unchanged;
the new flags interface gains its expected `bpf_kfunc` marker. The base image
hash is unchanged. The version object is reused, so uname still reports base
Linux 7.1.8 #6; this is an incremental native link, not a full source rebuild.
No canonical IR, BTF or image was copied, and no whole-image batch was run.
The default CR4 driver's 208 instruction bytes remain identical.

Initial linker metadata orphaned the new counter-derived initcall section;
regenerating it fixes that warning. Default pahole 1.25 and missing `XZ`
environment failed preparation; configured pahole 1.31 and complete Linux
tool settings fix it. Those failures and the expected new-tag comparison
remain compressed. SC/WK can consume the frozen fourteen-entry list under
`image/native-list/linux/ebpfos_native_set.def`; their queued thirteen-entry
image remains unchanged, and WK alone measures original caller admission.
