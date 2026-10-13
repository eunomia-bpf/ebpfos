# Next-boundary private GS writer image

Raw host readback: `results/wk-20261013T025513Z/native-gs-writer-handoff-readback.json.gz`
and `native-gs-writer-handoff-readback.py.gz`. [CSV](wk-native-gs-writer-handoff-20261013.csv).
P's saved registration boot remains under `results/p-native-gs-writer-20261013/`;
its [analysis and CSVs](../../../experiments/p-asm-files/native-gs-writer-20261013.md)
record the original body and scalar/context contracts.

The actual image `e1949e02a1e8dafbc053732e14bfc5fd604e583e876be664b216f1df809eed56` and ELF `257e1ac2226b08d2b1e5f29b0b6f148ff415afd904731e43c876c6b14d0dafdc` agree with P's
pushed receipts. Configuration matches canonical/current WK configuration.
The frozen list and actual 944-byte ELF registration set agree on **117**
functions. All 32 active imports and all 116 previously queued imports remain;
the sole addition to that queue is `__wrgsbase_inactive`, already declared by WK.
This adds 85 registrations versus the active image. All 183 declarations were
processed, with the same 66 preparation failures receiving no native dependency
credit. No canonical IR/BTF/image is copied.

P's saved four-CPU/1024-MiB KVM command, complete reclaimed guest receipt and
output archive show `ebpfos_native_init` returned zero in 7.537151
seconds. This is registration evidence, with no private-writer execution or
caller admission claim. WK starts no new guest. The original paired swaps,
low-canonical scalar bound, CPU ownership, IRQ-disabled and feature-selected
caller context remain obligations; source reach is no predicted admission gain.

The next-boundary marker now selects this image, matching ELF, frozen native
list and libbpf. The prior 116-entry request is retained in the readback and its
published analysis remains historical evidence. WK consumes the new request
only after the active full run's named-verdict audit. Active `wk-20261013T025513Z` keeps
recipe `80d5401cc09f`, image `11d33b167c3e`, four CPUs/4096 MiB and unchanged
limits. Whole-image and BusyBox admission deltas remain pending.
