# eBPFOS

eBPFOS turns an unmodified Linux kernel into a dynamically composable system. It compiles the kernel's own C source into eBPF components, checks each one with the in-kernel verifier, and links the JIT-emitted code into the boot image ahead of time. A running system can then publish a new version of any component for the whole machine, a process tree, a cgroup or a single object, keep several versions side by side, and roll back, while applications keep running.

eBPFOS is a research prototype from [eunomia-bpf](https://github.com/eunomia-bpf). Its results, limits and open work are tracked in the documents listed under [Documentation](#documentation).

## How it works

1. **Compile.** The componentizer ([`tools/componentizer/`](tools/componentizer/README.md)) reads a kernel configuration and compiles each C function definition of the [pinned Linux source](https://github.com/eunomia-bpf/ebpfos-linux) into an eBPF program with LLVM.
2. **Check and assign a tier.** Each program loads through the kernel's verifier and x86 JIT. The verdict decides its tier: *verified* (the verifier accepts the body), *trusted* (it runs with its proof skipped) or *native* (the original object). The evidence behind every decision is kept beside the program.
3. **Link ahead of time.** The AOT tools ([`tools/aot/`](tools/aot/README.md)) link the emitted machine code into the boot image through Kbuild. Ordinary calls go straight to the linked code, and the original native objects stay in place.
4. **Replace at run time.** The runtime ([`runtime/`](runtime/README.md)) publishes component versions to a scope, runs them beside the shared kernel, and restores the previous version on rollback. Four guarantees cover each switch: an operation sees one version from start to end, code published to one scope runs only there, deferred work completes, and new calls reach only the currently published version.

The design is described in [docs/design/README.md](docs/design/README.md), [docs/design.md](docs/design.md) and the Lean models in [formal/](formal/design.md).

## Status

| Topic | Where to read it |
|---|---|
| Per-function verdicts, verified shares, runtime and live-replacement results | [docs/function-status.md](docs/function-status.md) |
| Where each result and its raw evidence live | [docs/results-index.md](docs/evaluation/results-index.md) |
| The six measured numbers and how they are produced | [docs/measurement.md](docs/measurement.md) |
| Evaluation questions and case studies | [docs/evaluation.md](docs/evaluation/protocol.md), [docs/case-studies.md](docs/evaluation/case-studies.md) |
| Experiment reports and retained inputs | [experiments/](experiments/README.md) |

## Getting started

### Requirements

- An x86-64 Linux host with KVM (`/dev/kvm`), QEMU, `cpio` and a static BusyBox for guest runs.
- LLVM/Clang 18 with its AST development headers (`libclang-18-dev`) and FileCheck 18.
- A C compiler, libelf and zlib development headers, and pahole with BTF global-variable support (1.31 is the tested version).
- Python 3 with the packages in [`requirements-test.txt`](requirements-test.txt).
- [Pueue](https://github.com/Nukesor/pueue) for queued build and guest jobs.
- Lean 4 for the proofs in [`formal/`](formal/README.md) (the version is pinned in `formal/lean-toolchain`).

A matching development container is defined in [`.devcontainer/`](.devcontainer/).

### Get the source

```sh
git clone https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
git submodule update --init kernel
```

The `kernel/` submodule tracks the `ebpfos/v7.1.8` branch of [eunomia-bpf/ebpfos-linux](https://github.com/eunomia-bpf/ebpfos-linux): Linux v7.1.8 with the eBPFOS verifier, JIT and loader integration.

### Build an image

Image builds, guest boots and measurements run as queued jobs:

```sh
python3 -m tools.jobs submit --heavy --lane NAME -- COMMAND ARGUMENTS...
make kernel-image      # queues the image build for one configuration
make busybox-kernel    # adds the BusyBox guest image
```

`make kernel-image` drives [`tools/aot/tree.mk`](tools/aot/README.md) through [`tools/aot/pipeline_run.sh`](tools/aot/) in one persistent build tree. Each configuration in [`configs/`](configs/README.md) publishes its results under `experiments/measure/rungs/<configuration>/`. [tools/README.md](tools/README.md) describes the tree layout and the job rules.

### Reproduce the four configurations

The evaluated source pins `kernel/` at
`c6426300d83284b1a41d6fc039ca20944912e017`. The configuration ladder is
`01-minimal`, `02-network`, `03-filesystems`, and `04-isolation`.
Each uses the same persistent tree. Build one configuration at a time and
save its completed image set to an external artifact store before selecting
the next configuration. Existing frozen experiments use their retained images.

Set `rung` to each configuration above in order:

```sh
tree=/workspaces/store/trees/edit-loop-native
rung=01-minimal
make -n -f tools/aot/tree.mk T="$tree" RUNG="$rung" \
  OUT="$tree/raw/reproduce-$rung" IMAGE_TARGETS="config boot" image
make kernel-image RUNG="$rung" TREE="$tree" LANE=BUILD
```

The first command prints the host plan; the second queues the build and boot.
Read the returned job's `receipt.json` and the boot transcript under the
run directory before selecting the next rung. The output set lives in
`$tree/inputs/`: `native.vmlinux`, `native.bzImage`, and `aot.bzImage`.
The shared producer updates the configured tree incrementally.
[tools/aot/README.md](tools/aot/README.md) describes the compilation stages.

### Boot the selected image in KVM

The guest launcher accepts a JSON file listing guest files and launch commands.
This minimal example records the running kernel and exits:

```sh
mkdir -p results/boot-example
cat > results/boot-example/config.json <<'JSON'
{"files": {}, "launch": ["/bin/busybox uname -a > /output/uname.txt"]}
JSON
python3 -m tools.jobs submit --kvm --lane BUILD -- \
  python3 -m tools.kvm_guest --config results/boot-example/config.json \
  --image "$tree/inputs/aot.bzImage" --work /var/tmp/ebpfos-boot-example \
  --out results/boot-example
```

The queue receipt records the command status. The guest launcher writes the
compressed serial transcript and `guest/launch.rc.gz`; read those together
with `guest/uname.txt.gz` to establish which kernel ran.

### Publish one component to a cgroup and roll back

Use a catalog discovered from the selected image's original IR and one
version's BPF IR emitted by the existing component producer. Set `CATALOG`,
`COMPONENT`, and `VERSION_IR` to those matching inputs; `COMPONENT` is one
syscall-entry component ID from `components list --catalog "$CATALOG"`.
The [component guide](runtime/link/component_version.md) describes discovery,
source preparation, entry coverage, and the supported scope operations.
Package the selected IR on the host before staging it into the guest:

```sh
python3 tools/rt.py components load --catalog "$CATALOG" \
  --component "$COMPONENT" --ir "$VERSION_IR" --prepare-only \
  --work "$tree/component-example" --out "$tree/component-example/version.o"
```

Run the following in the matching KVM guest, as root, with the repository,
Python runtime, component library, catalog and prepared object staged there.
The existing [cgroup guest fixture](runtime/tests/test_component_cgroup_kvm.py)
shows that staging through the shared guest launcher. Set `CATALOG`,
`COMPONENT`, and `VERSION_OBJECT` to their guest paths/ID, and
`RT_COMPONENT_LIBRARY` to the staged `libcomponent.so`.

```sh
mkdir -p /sys/fs/bpf /sys/fs/cgroup
mount -t bpf bpf /sys/fs/bpf
mount -t cgroup2 none /sys/fs/cgroup
mkdir /sys/fs/cgroup/component-example
python3 tools/rt.py components load --catalog "$CATALOG" \
  --component "$COMPONENT" --object "$VERSION_OBJECT" --pin /sys/fs/bpf/example-v1
python3 tools/rt.py components bind --catalog "$CATALOG" \
  --component "$COMPONENT" --version-pin /sys/fs/bpf/example-v1 \
  --scope cgroup --cgroup /sys/fs/cgroup/component-example --pin /sys/fs/bpf/example-link
python3 tools/rt.py components list --link-pin /sys/fs/bpf/example-link
sh -c 'echo $$ > /sys/fs/cgroup/component-example/cgroup.procs; exec /path/to/workload'
python3 tools/rt.py components unlink --link-pin /sys/fs/bpf/example-link
python3 tools/rt.py components unload --catalog "$CATALOG" \
  --component "$COMPONENT" --version-pin /sys/fs/bpf/example-v1
```

The selected workload joins the cgroup before it starts. Unlinking detaches
the publication and restores the image's original entries; unloading releases
the pinned version. Compare the workload's recorded behavior before publication,
while selected, and after unlinking. These commands describe reproduction;
this guide does not claim a new run or a new component's admission.

### Run the tests

```sh
make test
make test JOBS=3 PYTEST_ARGS='--guest --kernel-image=/path/to/bzImage --guest-results=results/guest-run'
make formal
```

Set `PYTHON=/path/to/venv/bin/python` to use a virtual environment. [docs/testing.md](docs/testing.md) lists the host and guest test options.

## Repository layout

| Path | Contents |
|---|---|
| `kernel/` | Pinned Linux source with the verifier, JIT and kernel integration (submodule). |
| `tools/` | Compiler, AOT image tools, evaluation commands, job runner and KVM transport ([guide](tools/README.md)). |
| `runtime/` | Component loading, entry links, native source versions and workload interfaces ([guide](runtime/README.md)). |
| `verifier/` | Standalone verifier prototypes, tests and checks ([guide](verifier/README.md)). |
| `tests/` | Compiler integration tests and kernel-function behaviour fixtures ([guide](tests/README.md)). |
| `formal/` | Lean models, proofs and their assumptions ([guide](formal/README.md)). |
| `configs/` | Kernel configuration fragments for each evaluated configuration ([guide](configs/README.md)). |
| `scripts/` | Kernel-image, BusyBox and pahole build support ([guide](scripts/README.md)). |
| `experiments/` | Experiment reports, analyses and retained inputs ([index](experiments/README.md)). |
| `docs/` | Design, implementation, measurement, testing and results ([code map](docs/code-map.md)). |
| `archive/` | Earlier documents and finished experiment records ([guide](archive/README.md)). |
| `results/` | Raw job output (untracked); cited records stay at their reader paths. |

## Documentation

- Design: [docs/design/README.md](docs/design/README.md), [docs/design.md](docs/design.md), [formal/design.md](formal/design.md)
- Implementation map: [docs/implementation.md](docs/implementation.md), [docs/code-map.md](docs/code-map.md)
- Measurement and testing: [docs/measurement.md](docs/measurement.md), [docs/testing.md](docs/testing.md)
- Results: [docs/function-status.md](docs/function-status.md), [docs/results-index.md](docs/evaluation/results-index.md)
- Background and related work: [docs/background-related-work.md](docs/evaluation/background-related-work.md)

## Contributing

Bug reports, questions and pull requests are welcome through [GitHub issues](https://github.com/eunomia-bpf/ebpfos/issues) and pull requests. Before opening a pull request, run `make test` and describe the configuration and host you tested on. Each new source file starts with an `SPDX-License-Identifier` line; the project default is `GPL-2.0-only`.

## License

eBPFOS is free software, licensed under the GNU General Public License, version 2 only ([LICENSE](LICENSE)), the license of the Linux kernel it builds on. A file that carries a different `SPDX-License-Identifier` line is covered by that license; the MIT text is in [LICENSES/MIT](LICENSES/MIT). The `kernel/` submodule carries its own license terms in its `COPYING` file, and other submodules under `references/` keep their own licenses.

Copyright © the eBPFOS authors.
