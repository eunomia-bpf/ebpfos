# Dead copied native data on the matching BusyBox set

The M2 runner now explicitly applies the generic post-P dead-data pruning
pass. It internalizes copied native definitions unreachable from the BPF
entry and lets LLVM remove them. Reachable source instructions and verifier
rules are unchanged. This targets unavailable native-data BTF imports carried
only by unused initializers.

The paired complete **1,021-function** comparison used Clang/LLVM 18.1.3,
the matching Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
and real four-vCPU KVM guests. F, P, U, ABI, machine, splitter, entry-root,
machine-table and KOperation-generator source snapshots are byte-identical
across arms. Both arms use the same 4,096-byte diagnostic entry roots. Only
the generic pruning pass is enabled in the candidate. Both candidate guests
reached `F_GUEST_END` and QEMU exited zero.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| No-pruning control | 163 | 40 |
| Pruned copied data | 163 | 41 |
| **Change** | **0** | **+1** |

All 1,021 compilation outcomes match. Of 35 previous first missing-BTF
failures, 13 reach later checks and `count` passes the stock verifier. All
40 prior admissions remain. A focused real-KVM run of those 35 rows gave
the same new admission.

Raw control: `results/m2-busybox-postdom-20261003/full/`. Raw candidate and
focused run: `results/m2-busybox-prune-20261003/{full,btf35}/`.
These are synthetic map-backed load probes, not composed BusyBox execution
or live replacement. Arena isolation is not verification.
