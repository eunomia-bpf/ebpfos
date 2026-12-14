# Getting started

You need an x86-64 Linux host, Python 3.12 or newer, QEMU, and permission to
use `/dev/kvm`. Use the pinned eBPFOS kernel and component inputs together.

## Install the command

Follow the [light source checkout](../README.md#build-from-source), then:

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

## Work inside the matching guest

Publication changes a running eBPFOS kernel. Run the publication commands
inside that kernel as root, rather than on an arbitrary host kernel.
Use a component built from the matching catalog and type information.

If the bundle ships an older command, start the guest with
`ebpfos --bundle "$BUNDLE" vm --current-cli` from your component directory.
For that boot the guest uses the host command, its Python component
binding and the Python ELF reader. By default the native library, compiler,
BTF and kernel still come from the bundle.
The option cannot add safe publication to a release without policy support.
Use a matching policy-capable library and kernel for `--policy safe`.

To boot a separately built kernel with the release userspace, run
`ebpfos --bundle "$BUNDLE" vm --current-cli --kernel-image "$BZIMAGE"`.
Start it in a directory containing the source, a catalog for that kernel
and its matching `libcomponent.so`. See [building against the running
kernel](writing-a-component.md#build-against-the-running-kernel).

Read [writing a component](writing-a-component.md) for preparation and
[scopes and rollback](scopes-and-rollback.md) for selecting a test process.
Start with one small component and a test command whose result you know.

## Check what happened

Use `ebpfos list` to read the installed kernel links. Keep the publication ID
so you can pass it to `ebpfos rollback`. Read the component's load output and
verifier logs separately: publication success alone does not establish a
verified tier.

## Drive the commands from an agent

`ebpfos mcp` is a Model Context Protocol server on standard input and output.
Its tools `fetch`, `component_build`, `publish`, `list` and `rollback` take
the same arguments as the commands and run them as the same user, so start it
where you would run the commands. Each call returns the command's exit status,
the JSON it printed and its other output. `--bundle`, `--state` and `--pins`
given to `ebpfos mcp` apply to every call. The output shapes are not a stable
interface yet, and the server keeps no history beyond the live publications
that `list` reads.

If setup fails, use [troubleshooting](troubleshooting.md).
