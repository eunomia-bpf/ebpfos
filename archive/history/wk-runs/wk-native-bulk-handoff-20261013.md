# Next-boundary bulk native image

Raw host readback: `results/wk-20261013T025513Z/native-bulk-handoff-readback.json.gz`
and `native-bulk-handoff-readback.py.gz`. [CSV](wk-native-bulk-handoff-20261013.csv).
P's saved KVM boot remains under `results/p-native-bulk-20261013/`.

The actual image `55dc6d5a6721d8d5348c1f48086385741a231f455aaf7fa9a56d048ac80b987b` and ELF `57006261961d8d6326d7037109ca7cecca55145d7f4807aa5e16511859bc08c2` match P's
handoff receipts. Configuration matches the canonical/current WK configuration.
The frozen list and ELF registration set agree on **116** functions; the set
occupies 936 bytes. All 32 active imports are retained, adding 84 versus the
active image. P's 79-addition number instead compares its prior 37-entry image.
Of 182 declarations, 66 remain preparation failures and receive no satisfied
native dependency credit. No canonical IR/BTF/image is copied.

Readback of P's actual four-CPU/1024-MiB KVM command, complete reclaimed guest
receipt and output archive confirms `ebpfos_native_init` returned zero. Its
8.035121-second boot is registration evidence, not per-function admission or
BusyBox replacement. This observer starts no guest and claims no new admission.
P's bulk build uses base kernel `b98a4f01b04bd2c6bd7af51538c9a9c177bd431e`;
its registration/build sources and analyses remain P's publication responsibility.

The next-boundary marker selects this image, its matching ELF, frozen native
list and libbpf. WK consumes it only after the current full run's named-verdict
audit. The active run `wk-20261013T025513Z` keeps image `11d33b167c3e`, recipe
`80d5401cc09f`, four CPUs, 4096 MiB and unchanged limits. New compiler changes
wait for that boundary. Whole-image and BusyBox deltas remain pending.
