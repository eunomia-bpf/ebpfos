# eBPFOS

**Turning all of Linux into dynamically composable eBPF components: the running kernel replaces any function for one service at a time.**

[![License: GPL-2.0-only](https://img.shields.io/badge/license-GPL--2.0--only-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/eunomia-bpf/ebpfos?include_prereleases)](https://github.com/eunomia-bpf/ebpfos/releases)

Linux runs every service on a machine over one kernel, and that kernel is one program.
A kernel change reaches every process, by a new kernel and a reboot or by a live patch applied to every task, so a change that speeds up one workload and slows another is taken or refused for the whole machine.
Code differs per process only at the extension points the kernel's developers prepared in advance.

eBPFOS makes the existing Linux kernel dynamically composable, with its own C source and the checker Linux already ships for eBPF:

- **Every function becomes a component.** eBPFOS compiles Linux 7.1.8 from its own C source, as written, into eBPF programs, grouped into components with their private state.
- **The kernel's own verifier checks them.** Each program runs the in-kernel eBPF verifier and JIT at build time and is linked into the boot image; a component is *verified* (the verifier accepted it) or *trusted* (it runs with the checks recorded as skipped).
- **Versions run side by side and are chosen per scope.** While applications run, a new version of any component is published for the whole machine, a process tree, a cgroup or one object, and every other scope keeps the version it had. Rollback restores the earlier selection.
- **The guarantees are proved.** A Lean model of the running system proves four guarantees for these updates, which hold for the implementation under stated component contracts.

## Results

All numbers below are recorded runs on 4-vCPU KVM guests, with the job, command and raw data kept in the linked records; the full list, including every cost, is in [docs/evaluation/paper-numbers.md](docs/evaluation/paper-numbers.md).

### Replace whole subsystems in a running kernel

| What was replaced while applications kept running | Recorded result |
|---|---|
| **A whole upstream file system.** An upstream-sourced ext4 compiles to 692 components (842 programs, 24.2 MB of JIT code). | Published together, they replace 800 entries and 36 operations tables of the running ext4, on the native build and on the AOT image, with zero publication and restoration errors. HTTP throughput +1.3%, PostgreSQL −5.8%, Redis −3.4% to −4.0%: a newer file system becomes a choice per service. [record](experiments/final-real-applications/ext4-whole-component-runtime.md) |
| **A whole upstream driver.** The virtio-net driver of Linux v7.2-rc1, one publication of 101 programs (21 verified), over the running v7.1.8 driver. | All 96 entries and 6 operations tables publish and restore with zero errors; HTTP throughput +4.4% and p99 −4.6%, Redis SET +2.6% and GET +3.4%, over five pairs in one boot. [record](experiments/final-real-applications/upstream-live-20261128/) |
| **A stream of upstream fixes.** Successive upstream ext4 fixes, each a component. | 12 of 14 fixes reach a live entry, with a median publication time of 87 ms; in one guest, twelve versions publish one after another under PostgreSQL load with 200,179 transactions and zero failures. [record](experiments/usecases/update-stream-20261124/) |
| **The whole kernel, function by function.** All 31,692 C function definitions of the isolation configuration. | 31,691 run as eBPF and one stays native; 20,980 (66.2%) verify and 10,711 run trusted; 29,094 (91.8%) are each replaced and restored in the running kernel. [record](experiments/measure/rungs/04-isolation/2026-11-20/analysis.md) |

### Give one service its own kernel code

| Scoped to one service | Recorded result |
|---|---|
| **DNS over TCP answered inside the kernel, every program verified.** | BIND reaches **14.0×** and Unbound **11.6×** Native throughput beside an nginx neighbour under wrk load, with zero lost queries. [BIND](experiments/usecases/uc1-specialized/bind-tcp-20261201/) · [Unbound](experiments/usecases/uc1-specialized/dns-tcp-20261130/) · [service heartbeat version](experiments/usecases/uc1-specialized/dns-heartbeat-20261201.md) |
| **Static HTTP served inside the kernel, verified.** | Apache reaches **11.0×** Native with the neighbour, and **13.45×** alone (18,538.73 → 249,368.77 requests/s). [record](experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/) · [example](examples/apache-fastpath/README.md) |
| **Key-value GET inside the kernel, verified.** | Memcached GET **2.9×**; Redis GET **2.5×** with p99 from 2.6–2.9 ms to 0.58–0.85 ms. [Memcached](experiments/usecases/uc1-specialized/memcached-tcp-20261130/) · [Redis](experiments/usecases/uc1-specialized/redis-tcp-20261127/) |
| **A different kernel per request.** Inside one nginx, a component is selected per request. | 994,872 byte-checked responses; a static component for the selected requests raises their throughput by **296.6%**. [record](experiments/usecases/uc1-specialized/request-http-20261123/) |
| **A verified kernel view for a container.** | 1,368 of the 2,218 definitions on a container's paths verify, and the container runs on verified bodies for them while other services keep the full kernel; inside the view nginx reaches 69.9% and PostgreSQL 93.3% of Native throughput (nginx under gVisor: 7.3%). A verified fixed `clone_mnt` passes an upstream mount test 6 of 6 inside the view and 1 of 6 outside. [record](experiments/case5-verified-view/) |
| **Kernel configuration per process.** | Under a scoped `mmap_min_addr` component, the selected process maps page zero in 7 of 7 boots and its peer in 0 of 7, while the machine keeps its limit. [record](experiments/case1-per-process-config/) · [example](examples/mmap-min-addr/README.md) |
| **An agent changing its own kernel.** An agent proposes a change to the BPF map ID allocator and tries it on its own scope first. | Over five pairs each: Linux kernel build −1.57 s, LLVM build −40.9 s (−4.9%), npm test +19.2 s, so the agent publishes it for its builds. [record](experiments/usecases/uc2-agent-self-change/) |

### Cost and guarantees

| | Recorded result |
|---|---|
| **Cost of running Linux as linked eBPF** (AOT image against the native build, ten alternating pairs each) | 1.014× (Redis GET) to 1.142× (nginx). [record](experiments/final-real-applications/) |
| **Proofs** | A Lean development of 164 files and about 30K lines with 1,704 theorems and lemmas, free of `sorry` and project axioms. [formal/](formal/) |

## Quick start

You need an x86-64 Linux host, Python 3.12 or newer, LLVM 18 (`clang-18` and `opt-18`), QEMU, and access to `/dev/kvm`.
The release bundle supplies the frozen kernels, compiler helpers and guest userspace, so this route uses the prebuilt kernels.
Get the code with a light checkout:

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
git sparse-checkout set configs runtime tools examples
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
ebpfos --help
```

`ebpfos fetch` downloads the bundle of release [v0.1.0](https://github.com/eunomia-bpf/ebpfos/releases/tag/v0.1.0) (1,592,592,262 bytes); `--url` selects another copy (HTTPS or `file:///.../ebpfos-x86_64.tar.gz`).
Then build a component, list it, and run the hello example in a guest:

```sh
export BUNDLE="$HOME/.local/share/ebpfos/bundle"
ebpfos --bundle "$BUNDLE" fetch
cd examples/hello
ebpfos --bundle "$BUNDLE" component build syscall.c:__x64_sys_getpgid --catalog catalog.json --out syscall.component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image aot --command 'python3 run.py'
```

The [hello example](examples/hello/README.md) changes `getpgid(0)` to 63001 for a worker in one cgroup, while a peer outside the cgroup keeps the original implementation on the same kernel:

| Phase | Inside the selected cgroup | Outside the cgroup |
|---|---:|---:|
| Original | 0 | 0 |
| Published | 63001 | 0 |
| Rolled back | 0 | 0 |

Use a fresh `BUNDLE` directory for the first fetch and reuse it across examples.
Logs and compressed guest output stay under `output/`.
The release page also carries the kernel images alone (`ebpfos-image-x86_64.tar.gz`), which boot directly in QEMU:

```sh
qemu-system-x86_64 -enable-kvm -cpu host -m 1024 -smp 2 -kernel aot.bzImage -initrd initramfs.cpio.gz -append "console=ttyS0" -nographic
```

## Examples

Each [example](examples/README.md) carries its source, catalog and commands for the release bundle; the release guest checks of 2026-12-01 recorded:

| Example | What it shows | Recorded result |
|---|---|---|
| [hello](examples/hello/README.md) | A system call changed for one cgroup | Selected worker 0 → 63001 → 0; peer stays 0 |
| [mmap-min-addr](examples/mmap-min-addr/README.md) | Kernel configuration per process | Selected PID maps page zero while published; peer keeps EPERM; machine policy stays 4096 |
| [redis-get](examples/redis-get/README.md) | Requests answered by a kernel component | First two GETs reach Redis 2 → 0 → 2 times; peer receives 2; binary replies match |
| [bbr-local-port](examples/bbr-local-port/README.md) | Congestion control chosen by port | Port 8080: cubic → bbr → cubic; port 8081 stays cubic |
| [pg-wakeup](examples/pg-wakeup/README.md) | A scheduler decision for one service | 34,113.83 → 40,502.67 TPS, zero failures |
| [apache-fastpath](examples/apache-fastpath/README.md) | Verified HTTP fast path | 18,538.73 → 249,368.77 requests/s (13.45×), two verified programs |
| [unbound-fastpath](examples/unbound-fastpath/README.md) | Verified DNS fast path | 7,795.79 → 4,665.06 queries/s (0.60×), all queries on the fast path, zero lost, two verified programs |

The executable checks are in [runtime/tests/test_examples.py](runtime/tests/test_examples.py).

## How it works

```mermaid
flowchart LR
    A[Linux C source] --> B[Component compiler]
    B --> C[In-kernel verifier and JIT]
    C --> D[Boot image with every function linked as eBPF]
    E[New version of a component] --> C
    D --> F{Scope: machine, process tree, cgroup, object}
    F --> G[Running applications]
    H[Previous version] -. rollback .-> F
```

1. **Compile.** The component compiler turns each C function of the configured kernel, as written, into an eBPF program and groups programs with their private members into components.
2. **Verify and link.** The kernel's eBPF verifier and JIT run on every program at build time; the results are linked into the boot image, so the booted kernel runs the compiled code with zero decoders or checks on its ordinary paths.
3. **Publish per scope.** A new version of a component loads beside the running one and is selected for one scope; each operation runs under exactly one version, and other scopes keep theirs.
4. **Roll back.** Detaching a publication restores the earlier selection while applications keep running.

The design is in [docs/design.md](docs/design.md), the concepts in [docs/concepts.md](docs/concepts.md), and the proofs in [formal/](formal/).

## Repository layout

| Path | Contents |
|---|---|
| [runtime/](runtime/README.md) | The `ebpfos` command, loader, publication and scope runtime |
| [tools/](tools/README.md) | Component compiler, image build, evaluation and release tooling |
| [verifier/](verifier/README.md) | Verifier integration and refusal analysis |
| [formal/](formal/README.md) | Lean model and proofs of the four guarantees |
| [configs/](configs/README.md) | Kernel configurations (minimal, network, file systems, isolation) |
| `kernel/` | Pinned Linux 7.1.8 source with the eBPFOS integration (submodule) |
| [examples/](examples/README.md) | Runnable component examples |
| [experiments/](experiments/README.md) | Recorded studies with their configurations and data |
| [docs/](docs/getting-started.md) | User, developer and evaluation documentation |
| `paper/` | The research paper ([separate repository](https://github.com/yunwei37/ebpfos-paper)) |

## Build from source

Add the source directories and the kernel submodule to the light checkout:

```sh
git sparse-checkout set .devcontainer configs formal runtime scripts tests tools verifier kernel docs examples
git submodule update --init --depth 1 kernel
docker build -t ebpfos-dev -f .devcontainer/Dockerfile .
docker run --rm -it --device=/dev/kvm \
  --mount type=bind,src="$PWD",dst=/src --workdir /src ebpfos-dev bash
```

The project code is about 40 MB plus the Linux submodule.
Add a study when you need it, for example `git sparse-checkout add experiments/case1-per-process-config`.
Kernel and compiler builds follow the [developer build guide](docs/dev/building.md); code locations and focused tests are in the [developer documentation](docs/dev/README.md).

## Status

eBPFOS is a research prototype for x86-64 on a pinned Linux 7.1.8.

| Topic | Current position |
|---|---|
| Verified components | Accepted by the in-kernel verifier under their load contracts |
| Trusted components | Run with the verifier's checks recorded as skipped |
| Native code | One function body stays native on every configuration |
| Scope | Selects code; kernel state stays shared and is read through declared data |
| Rollback | Restores the code selection; application writes and memory stay as they are |
| Inputs | A component is built against the catalog and type information of the kernel it runs on |

## Documentation

- [Getting started](docs/getting-started.md)
- [Components, scopes, versions and tiers](docs/concepts.md)
- [Writing a component](docs/writing-a-component.md)
- [Scopes and rollback](docs/scopes-and-rollback.md)
- [Developer documentation](docs/dev/README.md)
- [Evaluation, paper numbers and recorded data](docs/evaluation/README.md)
- [Release notes](tools/release/RELEASE-NOTES.md)

## Community and contributing

Questions and problem reports go to [GitHub issues](https://github.com/eunomia-bpf/ebpfos/issues); include the kernel version, the command, the scope you selected and the output you saw.
Changes follow [CONTRIBUTING.md](CONTRIBUTING.md); results are recorded as described in [docs/dev/recording-results.md](docs/dev/recording-results.md).
Security issues go to the private contact in [SECURITY.md](SECURITY.md).

## Citation

```bibtex
@software{ebpfos,
  author = {{eBPFOS contributors}},
  title  = {{eBPFOS}: Turning All of {Linux} into Dynamically Composable {eBPF} Components},
  year   = {2026},
  url    = {https://github.com/eunomia-bpf/ebpfos}
}
```

## License

eBPFOS is released under [GPL-2.0-only](LICENSE), except where a file's SPDX identifier states another license; additional license texts are in [LICENSES](LICENSES/).
The Linux submodule and other dependencies keep their own license terms.
