# One syscall, one cgroup

The component changes `getpgid(0)` to 63001 for a worker in a fresh cgroup.
A peer keeps the original answer. The example looks up and rolls back its
own publication by ID, so other cgroups can keep their versions installed.

With a policy-enabled image and matching library, follow the
[safe guest quick start](../../docs/getting-started.md#run-hello-with-safe-publication)
to compile and exercise this example in one boot. The release-only steps
below use the original publication policy.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch
ebpfos --bundle "$BUNDLE" component build syscall.c:__x64_sys_getpgid --catalog catalog.json --out syscall.component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
OUT=$(mktemp -d)
ebpfos --bundle "$BUNDLE" vm --image aot --out "$OUT" --command 'python3 run.py'
```

Expected: `0/0`, `63001/0`, `0/0` in this guest, one publication and one rollback. The original process-group value can vary.

With a guest that includes the current `ebpfos mcp`, run the same example
with `python3 run.py --mcp livepatch`. Use `--mcp safe` with a kernel and
library that support the safe policy. Both use the component built above.
The example checks the entry tier when the library reports it,
lists the cgroup publication and passes its rollback arguments back to the
server. MCP runs put observations and verifier logs under
`/output/safe/` or `/output/livepatch/` and append timed requests and
replies to `/output/commands.jsonl`. For a successful publication, look
under `verifier/<id>/` in that policy's output directory. Only the logs
for the returned ID are copied there. The original release predates MCP. The
[KVM test](../../runtime/tests/test_cli_kvm.py) supplies the current command
when testing that release.

## Rebuild an edit and roll it back

Keep each VM output directory outside `examples/hello`. The launcher copies
the current folder into the guest, excluding only the selected output path
and Git metadata. If you used the default `output/` on an earlier run, move
it outside this folder first so the next boot skips the old guest files.

Use a prebuilt kernel with safe publication support and a matching component
library. Set `IMAGE` and `LIBRARY` to their absolute paths on the host.
The original release supplies the guest userspace and compiler, but its
kernel and library predate safe publication. Run from this folder after the
first build above, using the current checkout's command.

```sh
OUT=$(mktemp -d)
ebpfos --bundle "$BUNDLE" vm --current-cli --kernel-image "$IMAGE" --library "$LIBRARY" --out "$OUT" --command 'python3 run.py --edit 63002 && python3 run.py --mcp safe --edit 63003'
gzip -dc "$OUT/vm/commands.jsonl.gz"
```

Both edits use the same guest library in one boot. Each uses a fresh
guest directory to rebuild `syscall.c` from the saved selection in
`syscall.component/component.json` and the running kernel's BTF.
The first edit builds and publishes with the CLI using `--safe`, then uses
MCP to list the link and roll back the returned ID. The second runs in one
MCP session. It passes the directory returned by `component_build` to
`publish` and uses the returned handle for `list`, `rollback` and a final
`list`. Without `--edit`, `--mcp safe` publishes the prepared object.

The selected worker should return 63002 for the first edit and 63003 for
the second. The peer keeps its original answer and each rollback restores
the worker. Each JSON summary gives the policy, entry tier, rolled-back ID
and the `output` directory under `$OUT/vm/` containing observations and
verifier logs. The shared command log records elapsed nanoseconds for each
CLI command and MCP request.

If a check fails after publication, the example still attempts to roll back
that publication before exiting with an error. Inspect `stderr.gz` and the
edit's `scopes.json.gz` under `$OUT/vm/` for the failure and rollback count.

## Original release run

Recorded output, job 3219 (2026-12-01), AOT bundle kernel, four vCPUs: guest command exit 0; `scopes.json` reported:

| Phase | `inside` | `outside` |
|---|---:|---:|
| original | 0 | 0 |
| published | 63001 | 0 |
| rollback | 0 | 0 |

`publications=1`, `rollbacks=1`. The selected cgroup changed and its peer stayed at 0; rollback restored the original answer. This example ran once.

See the [installed-command integration check](../../runtime/tests/test_cli_kvm.py) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier logs are compressed under `$OUT/vm/` on the host. Read `scopes.json.gz` for the observations.
