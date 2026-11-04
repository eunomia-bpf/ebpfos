# Next-boundary original assembly-prototype image

Raw host readback: `results/wk-20261013T025513Z/native-source-prototypes-handoff-readback.json.gz`
and `native-source-prototypes-handoff-readback.py.gz`. [CSV](wk-native-source-prototypes-handoff-20261013.csv).
P's saved KVM boot remains under `results/p-native-source-prototypes-20261013/`;
its [analysis and CSVs](../../../experiments/p-asm-files/native-source-prototypes-20261013.md)
retain source ABI selection, original body/relocation readbacks and refused extents.

The actual image `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784` and ELF `e4a481228f720e2a471983965e268af8bff9432ef444ea0dad959c1de7903d95` match P's pushed
receipts. Configuration matches canonical/current WK configuration. The frozen
list and actual 968-byte ELF registration set agree on **120** functions. All
32 active imports and all 117 previously queued imports remain; the three
additions are `write_ibpb`, `clear_bhb_loop`, and `nop_func`. This adds 88 versus
the active image. Of 183 declarations, 63 preparation failures remain: 55 extent
refusals, six missing prototypes and two physical ABI limits. They receive no
native dependency credit. No canonical IR/BTF/image is copied.

P's saved four-CPU/1024-MiB KVM command, complete reclaimed guest receipt and
output archive show `ebpfos_native_init` returned zero in 7.535979
seconds. This is registration evidence, not original-body execution, caller
admission or BusyBox replacement. WK starts no new guest. P's retained C
prototypes supply the absent assembly FUNC interfaces; array-decayed pointer
extent proposals remain refused. The body readback records original relocation
semantics rather than claiming byte identity for `write_ibpb`'s changed RIP
displacement. WK does not rewrite any body or verifier rule.

The next-boundary marker selects this image, matching ELF, frozen native list
and libbpf. The prior 117-entry request is retained in the compressed readback;
its published analysis remains historical evidence. WK consumes the new request
only after the active full run's named-verdict audit. Active `wk-20261013T025513Z` keeps
recipe `80d5401cc09f`, image `11d33b167c3e`, four CPUs/4096 MiB and unchanged
limits. Whole-image and BusyBox admission deltas remain pending.
