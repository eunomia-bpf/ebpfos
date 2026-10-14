# Object-use candidate screen

| Candidate / group | Size | Objects changed | Newly admitted | Differential |
|---|---:|---:|---|---|
| Scope pointer-call exclusions to each input / native-pointee | 69 | 0 | Not remeasured | Not run |
| Same candidate / scalar access | 65 | 1 | Not remeasured | Not run |

[CSV](OBJECT-USE-SCREEN-20261014.csv). **Candidate withheld; no product change or KVM run.** Only `unmap_vmas` changes: argument0 gains a contract, while argument1's `unmap_desc.first` still loads scalar R0 at15 and dereferences it at17. Executable sections are identical; `mas_find`'s opaque return is a later issue. Prior 17 typed-entry stops and 52 body rejections remain the latest observations.

Direct libbpf reads confirm canonical `file` is **168 bytes**, including `f_ebpfos_route` at160; WK's image has **160 bytes** without it. Four native-pointee and five scalar argument graphs reach this incompatible record. Layout checks stay intact.

Raw: `results/v-object-use-screen-20261014/`; `checks.tar.gz` retains both compiler arms, all scoped inputs/objects and recipes. Host-only comparison: frozen `af5131125` plus preceding V contract rules, real linked support, borrowed image `fd75117ab8d1`. Named-layout filtering and pahole warnings remain recorded. No admission gain claimed; containing WK checks remain pending.
