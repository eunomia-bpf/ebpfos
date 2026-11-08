# Original CPU IPI dispatch

Raw: `results/sc-native-cpu-20261013/` (compressed, retained).
[Key CSV](native-cpu-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared-list original CPU-IPI dispatch, configured-count BTF contract and checked global forwarding | `native_send_call_func_single_ipi`, `native_smp_send_reschedule`: +2 scoped originals | Baselines fail libbpf open at the unresolved binding; both updated bodies load at 12/20 processed instructions. Body bytes remain identical. |
| Configured scalar-count contracts | Included above | All 11 API controls pass; identical call objects fail old-image BTF resolution and load on the new image. Four malformed count host controls refuse. |

Saved WK `212637` ranks this binding at **12,862 compiled roots** blocked,
reaching **1,584 CORE / 14,967 originals / 843 BusyBox functions** (overlap).
WK alone measures full admission and closure. APIC eBPF writer/key closure,
the sibling bitmap offset and four historical delay losses remain open.

Kernel `0a72111cd`; image `e44518936828`, 32 imports; old image `11d33b167c3e`,
31 imports. Both reuse merged-container build `6cb6b4ac3` and the same generic
L1 verifier objects (`607840eab`), configuration and one-million limit.
LLVM 18.1.3, four-vCPU/1-GB KVM, load only. Configured `NR_CPUS=8` gives CPU
index `0..7`; vector `0..255` and destructive-call permission remain checked.
This array bound establishes no online/destination/IRQ protocol. No new
KOperation, verifier change or hardware execution. The initial host test
omitted its newly retained parameter tag from the expected set; its failure
remains raw. The baseline open failures retain `pass=false` in the loader
records and are not verifier rejections.

WK handoff: `/var/tmp/sc-native-cpu-20261013-image`, frozen list
`.build/sc-native-cpu-20261013/native-set.def`, matching libbpf
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf`.
Canonical IR/BTF/images were not copied. [Stock-interface choice](../../docs/native-set.md#existing-interface-choices).
