# Per-process mmap_min_addr

Select the case-1 zero lower bound for one unprivileged process while a peer retains the machine policy. This is the existing constant-folded `cap_mmap_addr` body.

Set `BUNDLE="$HOME/.local/share/ebpfos/examples"` to a new directory and `EXAMPLES_BUNDLE_URL` to the examples release bundle URL supplied by the release. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch --url "$EXAMPLES_BUNDLE_URL"
ebpfos --bundle "$BUNDLE" component build component.c:cap_mmap_addr --catalog catalog.json --out component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'python3 run.py'
```

Expected: both workers initially fail a page-zero mapping with EPERM. Only the selected PID succeeds after publication. Both fail after rollback. The machine mmap_min_addr stays 4096.

See the [case-1 experiment](../../experiments/case1-per-process-config/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
