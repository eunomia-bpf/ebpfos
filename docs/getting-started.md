# Getting started

Use the [quick start](../README.md#quick-start) to check the host
dependencies and clone the repository through the `git sparse-checkout`
step. That checkout is enough when you have a matching prebuilt kernel
and component library.

## Install the command

In the repository root, install the command in a virtual environment.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
ebpfos --help
```

You should see the component lifecycle and VM commands in the help output.
Installing the Python command does not create a kernel or a component bundle.

## Choose your build inputs

Fetch the prebuilt release bundle from [release downloads](https://github.com/eunomia-bpf/ebpfos/releases)
with `ebpfos --bundle "$BUNDLE" fetch` (see the [quick start](../README.md#quick-start)
and [examples](../examples/README.md)), or build from source following the
[developer build guide](dev/building.md). Run `ebpfos fetch --help` and
`ebpfos vm --help` for download, image, memory, and output options.

For another edit against the same base, keep the first build's
`component.json` and pass its directory as `--catalog`. See
[repeating an edit](writing-a-component.md#repeat-an-edit-against-the-same-base)
for the build command and BTF selection.

## Work inside the matching guest

Publication changes a running eBPFOS kernel. Run the publication commands
inside that kernel as root, rather than on an arbitrary host kernel.
Use a component built from the matching catalog and type information.

For a single boot with the installed host command, run
`ebpfos --bundle "$BUNDLE" vm --current-cli` from your component folder.
This supplies the host's Python sources for `runtime`, `tools` and
`elftools` together on a separate guest import path. The release's
compiler, native library and BTF remain in use. The VM makes the bundled
compiler's built-in headers available for guest builds, including
`<stdbool.h>` in [pg-wakeup](../examples/pg-wakeup/README.md).
An older library still cannot provide newer publication policies.

Use `--kernel-image "$IMAGE"` in place of `--image` to boot a prebuilt
kernel with that userspace. Add `--library "$LIBRARY"` to replace
`/usr/share/ebpfos/libcomponent.so` for this boot. Both the CLI and MCP
use that library by default. The downloaded bundle stays unchanged.
The guest compiler still needs the matching catalog and BTF.

Read [writing a component](writing-a-component.md) for preparation and
[scopes and rollback](scopes-and-rollback.md) for selecting a test process.
Start with one small component and a test command whose result you know.

On a matching guest with policy support, `ebpfos publish change.component
--scope pid --pid PID --safe` selects the same policy as `--policy safe`.
Replace `PID` with the test process ID. Use one policy option per command.
`--livepatch` and `--policy livepatch` select the default behavior.

## Run hello with safe publication

Start in the repository root with the current command installed. Set
`BUNDLE` to the fetched release directory, `IMAGE` to a prebuilt x86-64
eBPFOS kernel with safe policy support and `LIBRARY` to its matching
`libcomponent.so`. Use absolute paths. The v0.1.0 release supplies the
guest compiler and userspace. Its original kernel and library predate
safe publication. The current command also requires a library that can
report calls across the component boundary. If it reports that the library
predates safe call boundary enforcement, check the path passed to
`--library`. Updating the Python command alone leaves the guest library
unchanged.

If you only have the kernel image, use its matching source revision.
Follow the [source checkout](../README.md#build-from-source) through
the submodule step, install the [build dependencies](../CONTRIBUTING.md#test-your-change)
and run this from the repository root to build just the library.

```sh
LIBRARY=$(python3 -m tools.toolchain libcomponent.so)
```

The guest builds the example in a temporary directory using the running
kernel's BTF. A previous host build can stay in place.
To check the entry and component ID before booting, run
`ebpfos list --catalog examples/hello/catalog.json --summary`.

```sh
OUT=$(mktemp -d)
(
  cd examples/hello || exit 1
  ebpfos --bundle "$BUNDLE" vm --current-cli --kernel-image "$IMAGE" \
    --library "$LIBRARY" --out "$OUT" --command 'set -e
cd "$(mktemp -d)"
ebpfos component build /workspace/syscall.c:__x64_sys_getpgid --catalog /workspace/catalog.json --btf /sys/kernel/btf/vmlinux
python3 /workspace/run.py --mcp safe'
)
gzip -dc "$OUT/vm/commands.jsonl.gz"
```

Look for `63001` inside the selected cgroup and an unchanged peer.
Both should return to their original values after rollback. The command
log contains the MCP publication ID, entry tier, live list and rollback
reply. A policy error calls for checking the image and library pair.

## Check what happened

Use the same state directory for publication, listing and rollback.
New publications record absolute paths for the pinned link and any cgroup.
This lets other clients distinguish scopes even when two publishers use
the same relative `--cgroup` name in different directories. If an older
record has a relative `pin`, run `list` and `rollback` from the directory
where you published it.

Use `ebpfos list` to read the installed kernel links. Keep the publication ID
so you can pass it to `ebpfos rollback`. Read the component's load output and
verifier logs separately: publication success alone does not establish a
verified tier.

## Drive the commands over MCP

`ebpfos mcp` is a Model Context Protocol server on standard input and output.
Its tools `fetch`, `component_build`, `publish`, `list` and `rollback` take
the same arguments as the commands and run them as the same user, so start it
where you would run the commands. Each call returns the command's exit status,
the JSON it printed and its other output. `--bundle`, `--state` and `--pins`
given to `ebpfos mcp` apply to every call. The output shapes are not a stable
interface yet, and the server keeps no history beyond the live publications
that `list` reads.

For example, send these arguments to `publish` inside a matching guest:

```json
{"component":"syscall.component","scope":"cgroup","cgroup":"/sys/fs/cgroup/hello","policy":"safe"}
```

Use `tools/list` to discover the allowed scopes and policies in the
`publish` input schema and the receipt fields in its `outputSchema`.
Send one scope and one target per publication. An array of scopes or PIDs
returns JSON-RPC error `-32602`. You can correct the request in the same session.
The optional `policy` matches `publish --policy` and defaults to `livepatch`.
An older bundle without policy support rejects `safe`. On success,
`structuredContent.result` contains the component, scope, selected PID or
cgroup, policy and publication ID. Pass its `rollback` object unchanged to
`list`, then to `rollback`, and finally to `list` again. For example,
`{"publication":"abc"}` selects just that ID. Expect one link before
rollback and an empty array afterwards, even if another scope still uses
the same component.

The CLI equivalents are `ebpfos list --publication abc` and
`ebpfos rollback abc`. Replace `abc` with your ID. Without an ID, `list`
returns all publications and `rollback` selects the latest one in the state
directory. An explicit null or empty MCP publication ID is an error.

`tier` reports what the kernel loaded for the entry programs, independently
of policy. It is `verified`, `trusted`, `native`, `mixed` for different tiers,
or `null` when information is missing, including with older libraries
that expose only the program ID and type. See `entry_tiers` for each entry.
`list` preserves these fields for new publications. A `verified` entry
does not report its callees' tiers. On kernels with the
[safe call checks](https://github.com/eunomia-bpf/ebpfos-linux/pull/9),
an external kernel function can still be denied under `--safe` even when
its signature matches. Check the verifier log for the target name and see
the [call boundary tests](testing.md#safe-call-boundary). A
`verified -> unlisted` message means the library could not match a local
call or callback to a component member. Check the member list and the
compiled object. Listing an external function there cannot grant
permission to call it.

If setup fails, use [troubleshooting](troubleshooting.md).
