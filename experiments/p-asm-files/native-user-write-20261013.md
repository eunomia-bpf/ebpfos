# Checked user-store callers, 2026-10-13

Raw: `results/p-native-user-write-20261013/`; [key CSV](native-user-write-20261013.csv), [57 failed declarations](native-user-write-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Checked `put_user` macro/register ABI; source stack identity | 0 measured; `bpf_task_fd_query_copy`, `__x64_sys_sendfile` newly compile | None for unchanged native entries; 30 caller controls and 9 read-regression controls pass |
| Bulk BTF registration | 135 native entries from all 192 declarations; 57 failures | One bounded KVM registration boot, rc 0; no entry execution |

Frozen WK `132940Z` lowering stages compare the same 14 CALL/DF-failure callers, same image and plugin, with/without the four declarations. Native imports rise 16→30 across six store callers. Native import runs before and after ordinary O2 so existing register-result transports simplify; no full-image batch. `bpf_task_fd_query_copy` still needs `bpf_copy_to_user`/`strlen`; sendfile needs `do_sendfile`. Twelve callers retain the CSV's real compiler failures; no original caller was loaded in this check.

WK handoff: `.build/p-native-user-write-20261013/image`, bzImage SHA256 `7d62b346d571` prefix, kernel `f37bb9351`. Same configuration and 1,044 retained body members; only registration/header-retention objects change. User addresses stay opaque, the original checked Linux macro supplies range checks/fixups, and actual image BTF validates every imported prototype. WK measures admission/closure at its next boundary.

SC/P: `__emulate_vsyscall` and `do_arch_prctl_64` each reach 838 overlapping recorded BusyBox source paths but now expose CPU/context or other register-call barriers. The larger IRQ-stack class still needs its immediate callback target preserved by a typed native boundary; no dynamic callback ABI is guessed. The initial stack-hint codegen crashes and corrected host-test assertion remain compressed; the guest powered off and was reclaimed.
