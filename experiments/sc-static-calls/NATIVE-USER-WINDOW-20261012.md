# Native hardware boundaries

Raw: `results/sc-native-user-window-20261012/` (compressed, retained).
[Key CSV](native-user-window-20261012.csv); [58 differential rows](native-user-window-20261012-differential.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register original calibrated `__const_udelay`; preserve caller arithmetic | `__udelay`, `__ndelay`, scoped KVM loads; both unadmitted in WK `115821` | Multipliers 4295/5 and native relocations retained; delay callers were not executed |
| Register complete original `strncpy_from_user`, `strnlen_user`, `check_zeroed_user` windows after stock-interface audit | 0 original callers credited | Separate native/eBPF KVM: 58/58 returns, complete 64-byte destinations and guards match, including truncation and partial faults |
| Share nonadjacent count descriptions with kfunc stack liveness; retain signed-count bounds | 0 original callers credited | Same eleven objects: final four admit/seven reject; bounded signed control recovers without bytecode changes |

The first contract guest failed one expected admission because stack liveness
used the character pointee size. Both attempts are retained. The source guest
admits both delay callers but exits 1: `bpf_check_uarg_tail_zero` fails libbpf
opening on ordinary unresolved `memchr_inv`. `do_getname` stops at its captured
cache pointer; `copy_strings` stops at its assembly C-call direction-flag
requirement. No closure gain or whole-image count is claimed; WK measures next.

Kernel [db8367eb5](https://github.com/eunomia-bpf/ebpfos-linux/commit/db8367eb5241bea3b0840c8917576dd9cebbc988),
LLVM 18.1.3, four-vCPU/1-GB KVM. Compiled image Linux 7.1.8 #4,
SHA256 `2a7586863abb417d15cba317c9414485e8b0906690e24b24d441414e9b82c802`;
guest BTF `219e4f949318ef59c6bc5efdf9feaa91efa00cd4dc877445a5dfa6cef4c43fd9`.
The separate oracle is existing Linux #63 (`b809cfaaf37b-dirty`, MODULES=y),
image `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
the three original source bodies agree with the current pin. Configs, module,
caller, verifier output and both complete guest exports are retained; the
executed caller is diagnostic and supplies no Linux-source admission credit.

WK handoff: `--native-set --kernel-build .build/sc-native-set/image`, with
`EBPFOS_LIBBPF_ARCHIVE=.build/sc-native-set/image/tools/bpf/resolve_btfids/libbpf/libbpf.a`.
The executable list now registers ten declared entries. [Per-entry choices](../../docs/native-set.md#existing-interface-choices).
