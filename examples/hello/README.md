# One syscall, one cgroup

The component changes `getpgid(0)` to 63001 for one cgroup. A peer keeps the original answer; rollback restores both.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch
ebpfos --bundle "$BUNDLE" component build syscall.c:__x64_sys_getpgid --catalog catalog.json --out syscall.component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image aot --command 'python3 run.py'
```

Expected: `0/0`, `63001/0`, `0/0` in this guest, one publication and one rollback. The original process-group value can vary.

Recorded output, job 3219 (2026-12-01), AOT bundle kernel, four vCPUs: guest command exit 0; `scopes.json` reported:

| Phase | `inside` | `outside` |
|---|---:|---:|
| original | 0 | 0 |
| published | 63001 | 0 |
| rollback | 0 | 0 |

`publications=1`, `rollbacks=1`. The selected cgroup changed and its peer stayed at 0; rollback restored the original answer. This example ran once.

See the [installed-command integration check](../../runtime/tests/test_cli_kvm.py) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `scopes.json.gz` contains the observations.
