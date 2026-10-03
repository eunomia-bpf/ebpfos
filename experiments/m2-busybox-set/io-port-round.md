# Byte port I/O lowering on the matching BusyBox set

The two exact x86 inline-assembly forms `inb ${1:w}, ${0:b}` and
`outb ${0:b}, ${1:w}` now select the existing typed I/O effect calls in the
BusyBox runner. `apply-lowerings.py` matches kind, assembly, constraints,
signature, side-effect bit, and call kind, then changes only an `unmapped`
table row. The resulting table is byte-identical to the candidate input.

The complete 1,021-function matching-image comparison used pass revision
`04fe5fdc`, Clang/LLVM 18.1.3, image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and the stock Linux 7.1.8 verifier in two real four-vCPU KVM guest batches.
F, P, U, machine, ABI, splitter, and driver source snapshots are pinned to
the control. Only the two form-table rows change; both guest logs end with
`F_GUEST_END` and QEMU exit zero.

| Arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Control | 130 | 20 |
| Byte port I/O rules | 132 | 20 |
| Change | +2 | 0 |

`io_serial_in` and `io_serial_out` are the two new BPF objects. Their guest
loads stop at unresolved `bpf_ebpfos_effect_io_port_read8` and
`bpf_ebpfos_effect_io_port_write8` BTF symbols in this image; neither is a
verifier admission. All 20 previously admitted functions remain admitted.
The earlier run made with a concurrently edited driver is excluded from this
comparison.

Raw control: `results/m2-busybox-percpu-write8-20261003/control/`.
Raw candidate: `results/m2-busybox-io-port-20261003/frozen/`.
Synthetic-entry admission is not live execution; arena compat isolation is
not verification.
