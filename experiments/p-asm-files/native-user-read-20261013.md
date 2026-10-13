# Checked user-read register ABI

Raw: `results/p-native-user-read-20261013/` (compressed).
[Key CSV](native-user-read-20261013.csv), [nine callers](native-user-read-20261013-callers.csv),
[family comparisons](native-user-read-20261013-pairs.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Bind checked RAX/RDX user-read results through original Linux macro boundaries | WK pending; all nine saved syscall/exec callers newly compile; four native boundaries registered | 1,408 separate-native matches across 1/2/4/8-byte valid, protected, split, NULL and invalid-address reads; three valid/six refused ABI controls |

The original `.S` entries have a custom register convention despite their
`int(void)` symbol declarations. Four C-callable boundaries emit Linux's
unchanged `do_get_user_call` macro. BTF checks their status/sized-output ABI;
user addresses stay opaque in eBPF. Only compiler-marked register calls with
the correct widths and 32-bit status consumers bind. Ordinary lookalikes,
wide/pointer status consumers and wrong address spaces remain refused.
No new lifting, KOperation or verifier rule is introduced.

The shared user-window family reconstructs the same register-call surface;
its oracle runs original `get_user` in separate native Linux. The final guards
produce exactly the KVM-executed object. Nine original bodies are codegen
checks, not original execution or admission. Their retired V inputs were
recovered from its retained archive; no canonical IR/BTF/image is copied.

WK next-boundary image: `.build/p-native-user-read-20261013/image2/arch/x86/boot/bzImage`
(`ff14c29a7e2f`); matching BTF/ELF: `.build/p-native-user-read-20261013/image2/vmlinux`;
frozen list: `.build/p-native-user-read-20261013/image2/native-list/linux/ebpfos_native_set.def`.
187 declared / 124 registered; the same 63 preparation failures remain.
Two successful owned four-CPU/1-GiB guests exit; the compiled guest needs forced
reclamation after power-off halts. Each has a 240-second independent timeout.
Initial modifier/header/static-link errors, two unrelated inline-template
replay failures and one dynamic-runner guest setup failure remain recorded.
WK's active full run is unchanged; admission and BusyBox gains remain pending.
