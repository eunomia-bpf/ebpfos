# eBPFOS

eBPFOS is a research Linux kernel for developers who want to replace kernel functions for selected applications while their programs keep running.

## Demo: two shells, one kernel

You can give one shell a changed kernel function while another shell keeps
the original implementation. Both shells run on the same kernel.
After rollback, new calls use the original implementation again.

With a matching component prepared using the
[component guide](docs/writing-a-component.md), your control session is:

```sh
# Run inside the matching eBPFOS guest as root.
mkdir -p /sys/fs/cgroup/demo
ebpfos publish change.component --scope cgroup --cgroup /sys/fs/cgroup/demo
ebpfos list
ebpfos rollback
```

Publication prints JSON containing its `id` and `scope`; listing reads the
kernel link; rollback prints the detached publication ID.
You enter the cgroup from a second shell before running your component's
test command. Run the same command outside it to compare the two behaviors.
The [two-shell walkthrough](docs/scopes-and-rollback.md) explains the setup.

The packaged demonstration and downloadable bundle are being prepared.
Until they are available, use the [developer setup](docs/dev/building.md)
for matching build inputs; this is a workflow, not a recorded terminal trace.

## What you can do

- Replace kernel-function components while your applications keep running,
  without requiring a pre-existing subsystem hook.
- Select a version for the whole machine, a process tree, a cgroup, or a
  supported object.
- Keep component versions side by side and roll back a publication.
- Check components with the in-kernel eBPF verifier and distinguish verified
  execution from trusted execution.

## Quick start

You need an x86-64 Linux host, Python 3.12 or newer, QEMU, and access to
`/dev/kvm`. The prebuilt route is intended to take about ten minutes after
you have downloaded a matching bundle; it avoids building Linux yourself.

The public command is `ebpfos`. Its committed interface includes:

```sh
ebpfos --help
ebpfos fetch --help
ebpfos vm --help
```

These commands print the available options without downloading or booting
anything. Install the command from your source checkout as described below.

The bundle download and ready-made example are not yet a verified quick
start. Follow [getting started](docs/getting-started.md) and the
[developer build guide](docs/dev/building.md) for the current setup.
Once a matching bundle is available, `ebpfos fetch` downloads it and
`ebpfos vm` starts its kernel with QEMU/KVM.

You can find published downloads on the
[releases page](https://github.com/eunomia-bpf/ebpfos/releases).
Use a bundle matching your kernel and component inputs.

## Examples

You can browse the source recipes, configurations, and retained data in
these directories:

- [Per-process kernel configuration](experiments/case1-per-process-config/): select kernel behavior for an application group.
- [Application-specific components](experiments/usecases/uc1-specialized/): HTTP, key-value, and request-specific paths.
- [Application-driven changes](experiments/usecases/uc2-agent-self-change/): component changes used by build workloads.
- [Live component replacement](experiments/final-real-applications/): application runs during publication and rollback.

These are study records, rather than a promise that every directory is a
self-contained demonstration. Use their configuration and source references
when you reuse a result.

## Build from source

You can fetch the code without checking out the large archive and experiment
collections. Root files such as the Makefile and package metadata are
included by sparse checkout.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
git sparse-checkout set .devcontainer configs formal runtime scripts tests tools verifier kernel docs
git submodule update --init --depth 1 kernel
```

The project code is about 40 MB; the Linux submodule needs additional space.
The full archive and experiment collections are much larger and are not
needed for the code checkout above.

You can add a particular example later without checking out every dataset:

```sh
git sparse-checkout add experiments/case1-per-process-config
```

Build the supplied development container:

```sh
docker build -t ebpfos-dev -f .devcontainer/Dockerfile .
docker run --rm -it --device=/dev/kvm \
  --mount type=bind,src="$PWD",dst=/src --workdir /src ebpfos-dev bash
```

Inside your checkout, install the Python command:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
ebpfos --help
```

You should see `fetch`, `vm`, `component`, `publish`, `list`, and `rollback`
in the help output. A source installation supplies the command; it does not
build or install a kernel image for you.

For kernel and compiler builds, use the
[developer build guide](docs/dev/building.md). For code locations and
focused tests, use the [developer documentation](docs/dev/README.md).

## How it works

```mermaid
flowchart LR
    A[Linux C and your change] --> B[Component compiler]
    B --> C[Kernel loader and verifier]
    C --> D[Component version]
    D --> E[Publication scope]
    E --> F[Running applications]
    G[Previous version] -. rollback .-> E
```

1. **Build a component.** You compile the relevant Linux C implementation
   against a catalog and type information from the matching kernel.
2. **Load it.** The kernel loads the eBPF programs and emits their executable
   code. The load result distinguishes verified and trusted components.
3. **Publish a version.** You select where the version applies while other
   applications can keep using the original implementation.
4. **Roll back.** You detach the publication and restore the earlier
   selection without restarting the applications.

## Status and limits

You are using a research prototype, not a drop-in replacement for a
production distribution.

| Topic | Current position |
|---|---|
| Architecture | x86-64 |
| Kernel | Pinned Linux 7.1.8 with the eBPFOS integration |
| Verified components | Accepted by the in-kernel verifier under their load contracts |
| Trusted components | Execute with proof checking skipped; they do not provide verifier guarantees |
| Native code | Retained where the compiler or execution path needs the original implementation |
| Scope | Selects code; it does not give each application a private copy of all kernel state |
| Rollback | Restores code selection; it does not undo application writes or imply immediate memory reclamation |

You must match component inputs to the running kernel. You cannot assume
that a component built for one kernel works on an arbitrary stock kernel.
Object-scoped behavior also needs the corresponding object-aware component;
it is not an arbitrary inode or socket selector.

## Documentation

- [Getting started](docs/getting-started.md)
- [Components, scopes, versions, and tiers](docs/concepts.md)
- [Writing a component](docs/writing-a-component.md)
- [Scopes and rollback](docs/scopes-and-rollback.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Developer documentation](docs/dev/README.md)
- [Research paper](paper/) ([separate repository](https://github.com/yunwei37/ebpfos-paper))
- [Paper, evaluation, and retained data](docs/evaluation/README.md)

## Community and contributing

You can ask questions and report problems through
[GitHub issues](https://github.com/eunomia-bpf/ebpfos/issues).
Include the kernel version, the command you ran, the scope you selected,
and the output that differs from what you expected.

For a change, follow [CONTRIBUTING.md](CONTRIBUTING.md) for build, test,
and submission instructions. Start with the [developer guide](docs/dev/README.md)
to find the shared implementation and existing tests.
Report security issues through the private contact in [SECURITY.md](SECURITY.md).

## Citation

You can cite the software as:

```bibtex
@software{ebpfos,
  author = {{eBPFOS contributors}},
  title = {{eBPFOS}},
  year = {2026},
  url = {https://github.com/eunomia-bpf/ebpfos}
}
```

## License

You can use eBPFOS under [GPL-2.0-only](LICENSE), unless a file's SPDX
identifier states another license. Additional license texts are in
[LICENSES](LICENSES/). The Linux submodule and other dependencies retain
their own license terms.
