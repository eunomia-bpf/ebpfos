# eBPFOS

eBPFOS is a research Linux kernel for developers who want to replace kernel functions for selected applications while their programs keep running.

## Demo: one syscall, one cgroup

The [hello example](examples/hello/README.md) changes `getpgid(0)` to 63001
for a worker in one cgroup. A peer outside the cgroup keeps the original
implementation. Both processes run on the same kernel; rollback restores
the worker's original result.

The release example check recorded these values on a four-vCPU guest on
2026-12-01:

| Phase | Inside the selected cgroup | Outside the cgroup |
|---|---:|---:|
| Original | 0 | 0 |
| Published | 63001 | 0 |
| Rolled back | 0 | 0 |

The run completed one publication and one rollback. The original process
group value can vary between runs. The commands below run the committed
`run.py`, which starts the worker, publishes the component, checks the
selection, and rolls it back. The guest returns the observations in JSON;
the compressed copy is saved as `output/vm/scopes.json.gz`.

## What you can do

- Replace kernel-function components while your applications keep running,
  without requiring a pre-existing subsystem hook.
- Select a version for the whole machine, a process tree, a cgroup, or a
  supported object.
- Keep component versions side by side and roll back a publication.
- Check components with the in-kernel eBPF verifier and distinguish verified
  execution from trusted execution.

## Quick start

You need an x86-64 Linux host, Python 3.12 or newer, LLVM 18 (`clang-18`
and `opt-18`), QEMU, and access to `/dev/kvm`. Start in a source checkout
containing `runtime/`, `tools/`, and `examples/`; see [Build from source](#build-from-source)
for the light checkout. The bundle supplies the frozen kernels, compiler
helpers, and guest userspace, so this route requires no kernel build.

Install the public command from the checkout:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
ebpfos --help
```

The packaged archive is 1,592,592,262 bytes with 10 members. Its local
example check has run, but publication at the default
[release download](https://github.com/eunomia-bpf/ebpfos/releases/latest/download/ebpfos-x86_64.tar.gz)
is still outstanding: the latest-release API returned 404 on 2026-12-01.
The bundle is attached to each release as `ebpfos-x86_64.tar.gz`
(`tools/release/publish.sh <tag>` uploads it with `gh release create`).
For a supplied copy of `ebpfos-x86_64.tar.gz`, set `BUNDLE_URL` to its HTTPS
URL or an absolute `file:///.../ebpfos-x86_64.tar.gz` URL before running:

```sh
export BUNDLE="$HOME/.local/share/ebpfos/bundle"
ebpfos --bundle "$BUNDLE" fetch --url "$BUNDLE_URL"
cd examples/hello
ebpfos --bundle "$BUNDLE" component build syscall.c:__x64_sys_getpgid --catalog catalog.json --out syscall.component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image aot --command 'python3 run.py'
```

Use a new `BUNDLE` directory for the first fetch, then reuse it across
examples. Once the archive is published at the default release URL,
`ebpfos --bundle "$BUNDLE" fetch` selects that download without `--url`.
The build expects `syscall.component` not to exist; it preserves any earlier
component rather than overwriting it.
The VM command prints the JSON observations summarized above and returns
the guest's exit status. Logs and compressed guest output stay under `output/`.

To look at the kernel image without the `ebpfos` command, unpack the release file
`ebpfos-image-x86_64.tar.gz` and boot it in QEMU with its initramfs (details in
`tools/release/RELEASE-NOTES.md`):

```sh
qemu-system-x86_64 -enable-kvm -cpu host -m 1024 -smp 2 -kernel aot.bzImage   -initrd initramfs.cpio.gz -append "console=ttyS0" -nographic
```

## Examples

The [five component examples](examples/README.md) contain source, catalogs,
and commands for the release bundle. The 2026-12-01 guest checks completed
all five examples: four in job 3219 and PostgreSQL in job 3229 after two
setup repairs. Only the failed PostgreSQL example was retried:

| Example | Recorded result |
|---|---|
| [hello](examples/hello/README.md) | Selected worker: 0 → 63001 → 0; peer stays 0. |
| [mmap-min-addr](examples/mmap-min-addr/README.md) | Selected PID maps page zero only while published; peer keeps EPERM; machine policy stays 4096. |
| [redis-get](examples/redis-get/README.md) | First two GETs reach Redis 2 → 0 → 2 times; peer receives 2; binary replies match. |
| [bbr-local-port](examples/bbr-local-port/README.md) | Port 8080: cubic → bbr → cubic; port 8081 stays cubic; each connection transfers 4096 bytes. |
| [pg-wakeup](examples/pg-wakeup/README.md) | Native: 34113.827136 TPS / 1023404 transactions; Native + component: 40502.670693 TPS / 1213923 transactions; failures 0 in both; one publication and rollback. |
| [apache-fastpath](examples/apache-fastpath/README.md) | Native: 18538.73 req/s; Native + verified component: 249368.77 req/s (13.45x); two verified programs; one publication and rollback. |
| [unbound-fastpath](examples/unbound-fastpath/README.md) | Native: 7795.79 queries/s; Native + verified component: 4665.06 queries/s (0.60x), all queries on the fast path, 0 lost; two verified programs. |

Redis and BBR use the existing prepared compat/native packages. These
isolation results do not establish static verification. The executable
checks are in [runtime/tests/test_examples.py](runtime/tests/test_examples.py).
The PostgreSQL numbers come from one functional Native/component pair.
The public download remains outstanding.

For the broader studies, browse the source recipes, configurations, and
retained data in these directories:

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
git sparse-checkout set .devcontainer configs formal runtime scripts tests tools verifier kernel docs examples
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
