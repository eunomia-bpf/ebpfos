# eBPFOS

**Turning all of Linux into dynamically composable eBPF components: the running kernel replaces any function for one service at a time.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/eunomia-bpf/ebpfos?include_prereleases)](https://github.com/eunomia-bpf/ebpfos/releases)

![How eBPFOS works](docs/images/overview.svg)

For the zero-hardware paper verification script (`python3 tools/verify_artifact.py`), structured arXiv provenance ledger (`docs/evaluation/arxiv-paper-summary.json`), and KVM reproduction guide, see [ARTIFACT.md](ARTIFACT.md).

Linux runs every service on a machine over one kernel image.
A kernel change reaches every process, so a change that speeds up one workload and slows another is taken or refused for the whole machine, and code differs per process only at extension points prepared in advance.
eBPFOS compiles Linux's own C source into eBPF components that the kernel's verifier checks, and lets the running kernel publish a new version of any component for one machine, process tree, cgroup or object while everything else keeps its version.

## What eBPFOS supports

- **All of Linux as eBPF.** Every C function of Linux 7.1.8 compiles to an eBPF program, and 66.8–76.9% pass the in-kernel verifier (24,362 of 31,692, or 76.9%, in `04-isolation`, and 80.6% within verifier budgets; the frozen `v0.1.0` bundle ships the `2026-11-20` baseline at 20,980 / 66.2%).
- **Any function, replaced live.** 91.5–91.8% of the functions are each replaced and restored in the running kernel, with no hook prepared in advance.
- **Whole subsystems.** A file system or a driver from another upstream release replaces the running one under load; upstream fixes publish one after another.
- **Scoped versions.** A version is selected for the whole machine, a process tree, a cgroup, one object, or per request inside one application; versions run side by side over shared kernel objects.
- **Verified and trusted tiers.** Each component records whether the in-kernel verifier accepted it; a container can run on a view of verified code only.
- **Rollback.** Detaching a publication restores the earlier selection while applications keep running.
- **Proved guarantees.** A Lean 4 model of the running system proves four guarantees for these updates (174 files, ~42K lines, 2,182 theorems and lemmas, free of `sorry` and custom axioms).
- **One command.** `ebpfos fetch`, `component build`, `list`, `publish`, `rollback` and `vm` cover the release bundle, components and guests; `ebpfos mcp` offers the first five to agents as tools.

| Kernel configuration | C functions | Compiled to eBPF | Verified | Replaced and restored live |
|---|---:|---:|---:|---:|
| 01-minimal | 22,217 | 22,217 | 15,540 (69.9%) | 20,117 |
| 02-network | 26,867 | 26,867 | 18,794 (70.0%) | 24,327 |
| 03-filesystems | 30,738 | 30,738 | 20,539 (66.8%) | 28,132 (91.5%) |
| 04-isolation | 31,692 | 31,692 | 24,362 (76.9%) | 29,094 (91.8%) |

*`04-isolation` verification reflects the [2026-12-26 census](experiments/measure/rungs/04-isolation/2026-12-26/analysis.md) on `ebpfos/v7.1.8@f736aeb034` (80.6% of the 30,226 functions completing within verifier budgets); `01-minimal`, `02-network`, `03-filesystems`, and the prebuilt `v0.1.0` bundle use the [2026-11-20 baseline](experiments/measure/rungs/04-isolation/2026-11-20/analysis.md) (`20,980` / `66.2%` on `c6426300d8`).*

## How it works

1. **Compile.** The component compiler turns each C function of the configured kernel, as written, into an eBPF program and groups programs with their private members into components.
2. **Verify and link.** The in-kernel eBPF verifier and JIT run on every program at build time, and the results are linked into the boot image; the booted kernel runs the compiled code with zero checks on its ordinary paths.
3. **Publish per scope.** A new version of a component loads beside the running one and is selected for one scope; each operation runs under exactly one version, and other scopes keep theirs.
4. **Roll back.** Detaching the publication restores the earlier selection.

The design is in [docs/design.md](docs/design.md) and the proofs in [formal/](formal/).

## Use cases

Recorded runs on 4-vCPU KVM guests; every number links to its record, and the full list with every cost is in [docs/evaluation/paper-numbers.md](docs/evaluation/paper-numbers.md).

**A kernel fast path for one service**, every program verified, beside an nginx neighbour under load:

| Service | Throughput against Native |
|---|---:|
| [BIND, DNS over TCP](experiments/usecases/uc1-specialized/bind-tcp-20261201/) | **14.0×** |
| [Unbound, DNS over TCP](experiments/usecases/uc1-specialized/dns-tcp-20261130/) | **11.6×** |
| [Apache, static HTTP](experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/) | **11.0×** (13.45× alone) |
| [Memcached GET](experiments/usecases/uc1-specialized/memcached-tcp-20261130/) | **2.9×** |
| [Redis GET](experiments/usecases/uc1-specialized/redis-tcp-20261127/) | **2.5×**, p99 2.6–2.9 ms → 0.58–0.85 ms |

**Changes that only a replaceable kernel can make:**

| Use case | Recorded result |
|---|---|
| [A whole upstream file system](experiments/final-real-applications/ext4-whole-component-runtime.md) | Upstream-sourced ext4, 692 components, replaces 800 entries and 36 operations tables of the running ext4 with zero errors; HTTP +1.3%, PostgreSQL −5.8%, Redis −3.4% to −4.0%, so each service picks its file system |
| [A whole upstream driver](experiments/final-real-applications/upstream-live-20261128/) | virtio-net of v7.2-rc1 (101 programs) over the running v7.1.8 driver; HTTP throughput +4.4%, p99 −4.6% |
| [A stream of upstream fixes](experiments/usecases/update-stream-20261124/) | 12 versions published one after another under PostgreSQL load, 200,179 transactions, zero failures; median publication 87 ms |
| [A verified view for a container](experiments/case5-verified-view/) | 1,368 of 2,218 definitions on its paths verify; nginx 69.9% and PostgreSQL 93.3% of Native inside the view (gVisor nginx: 7.3%); a fixed `clone_mnt` passes an upstream test 6/6 inside, 1/6 outside |
| [Kernel configuration per process](experiments/case1-per-process-config/) | Selected process maps page zero in 7 of 7 boots, its peer in 0 of 7 |
| [Kernel code per request](experiments/usecases/uc1-specialized/request-http-20261123/) | 994,872 byte-checked responses inside one nginx; selected requests +296.6% throughput |
| [An agent changing its own kernel](experiments/usecases/uc2-agent-self-change/) | Changed BPF map ID allocator in its own scope: LLVM build −40.9 s, kernel build −1.57 s, npm test +19.2 s |

Running Linux as linked eBPF costs 1.014× (Redis GET) to 1.142× (nginx) of the native build over ten alternating pairs ([record](experiments/final-real-applications/)).

## Quick start

You need an x86-64 Linux host, Python 3.12 or newer, LLVM 18 (`clang-18`, `opt-18`), QEMU and access to `/dev/kvm`.
The VM launcher also needs `cpio` and a C compiler (`cc`) with static libc development files.
The release bundle supplies the prebuilt kernels and guest userspace. Use the sparse checkout below to skip the full historical experiment archive under `experiments/` and `archive/`.

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
git sparse-checkout set configs docs examples runtime tools
python3 -m venv .venv && . .venv/bin/activate
python3 -m pip install -e .

export BUNDLE="$HOME/.local/share/ebpfos/bundle"
ebpfos --bundle "$BUNDLE" fetch            # release v0.1.0 bundle, 1.6 GB
cd examples/hello
ebpfos --bundle "$BUNDLE" component build syscall.c:__x64_sys_getpgid --catalog catalog.json --out syscall.component
OUT=$(mktemp -d)
ebpfos --bundle "$BUNDLE" vm --image aot --out "$OUT" --command 'python3 run.py'
gzip -dc "$OUT/vm/scopes.json.gz"
```

The [hello example](examples/hello/README.md) changes `getpgid(0)` to 63001 for a worker in one cgroup: the worker sees 0 → 63001 → 0 across publication and rollback, and a peer outside the cgroup keeps 0 on the same kernel.
The release page also carries the kernel images alone (`ebpfos-image-x86_64.tar.gz`), which boot directly in QEMU.

## Examples

[examples/](examples/README.md) holds runnable components with their recorded guest results:
[hello](examples/hello/README.md) (a system call for one cgroup),
[mmap-min-addr](examples/mmap-min-addr/README.md) (kernel configuration per process),
[redis-get](examples/redis-get/README.md) (requests answered by a kernel component),
[bbr-local-port](examples/bbr-local-port/README.md) (congestion control by port),
[pg-wakeup](examples/pg-wakeup/README.md) (a scheduler decision for one service: 34,113.83 → 40,502.67 TPS),
[apache-fastpath](examples/apache-fastpath/README.md) (verified HTTP fast path: 13.45×) and
[unbound-fastpath](examples/unbound-fastpath/README.md) (verified DNS fast path: 3× lower mean latency in the single-guest example; 11.6× throughput in the co-located cohort).
The executable checks are in [runtime/tests/test_examples.py](runtime/tests/test_examples.py).

## Build from source

From the repository root, expand the quick start checkout. Even a build of
`libcomponent.so` alone configures a target that uses `control.cpp` from the
livepatch experiment. The example smoke tests also read the linked
experiment reports.

```sh
git sparse-checkout set --no-cone '/*' '!/*/' /.devcontainer/ /configs/ /docs/ \
  /examples/ /formal/ /kernel /runtime/ /scripts/ /tests/ /tools/ /verifier/ \
  /experiments/eval/livepatch-tty-20261024/control.cpp '/experiments/**/analysis.md'
git submodule update --init --depth 1 kernel
docker build -t ebpfos-dev -f .devcontainer/Dockerfile .
docker run --rm -it --device=/dev/kvm --mount type=bind,src="$PWD",dst=/src --workdir /src ebpfos-dev bash
```

Kernel and compiler builds follow the [developer build guide](docs/dev/building.md); code locations and tests are in the [developer documentation](docs/dev/README.md).
The repository holds [runtime/](runtime/README.md) (the `ebpfos` command, loader and scopes), [tools/](tools/README.md) (component compiler, image build, evaluation, release), [verifier/](verifier/README.md), [formal/](formal/README.md) (Lean proofs), [configs/](configs/README.md), `kernel/` (pinned Linux 7.1.8 with the eBPFOS integration), [examples/](examples/README.md), [experiments/](experiments/README.md) (recorded studies and data) and [docs/](docs/getting-started.md).

## Status

eBPFOS is a research prototype for x86-64 on a pinned Linux 7.1.8.
Verified components carry the in-kernel verifier's guarantees under their load contracts; trusted components run with those checks recorded as skipped.
A scope selects code while kernel state stays shared and is read through declared data; rollback restores the code selection, and application writes stay as they are.
A component is built against the catalog and type information of the kernel it runs on.

## Documentation and community

[Getting started](docs/getting-started.md) ·
[Concepts](docs/concepts.md) ·
[Writing a component](docs/writing-a-component.md) ·
[Scopes and rollback](docs/scopes-and-rollback.md) ·
[Developer guide](docs/dev/README.md) ·
[Evaluation and data](docs/evaluation/README.md) ·
[Release notes](tools/release/RELEASE-NOTES.md) ·
[Paper](https://github.com/yunwei37/ebpfos-paper)

Questions and problem reports go to [GitHub issues](https://github.com/eunomia-bpf/ebpfos/issues); changes follow [CONTRIBUTING.md](CONTRIBUTING.md), and results are recorded as described in [docs/dev/recording-results.md](docs/dev/recording-results.md).
Security issues go to the private contact in [SECURITY.md](SECURITY.md).

## Citation

```bibtex
@software{ebpfos,
  author = {Yusheng Zheng and Weichen Tao and Zhengjie Ji and Hao Sun and Jianchang Su and Wei Zhang and Andi Quinn and Dan Williams},
  title  = {{eBPFOS}: Turning All of {Linux} into Dynamically Composable {eBPF} Components},
  year   = {2026},
  url    = {https://github.com/eunomia-bpf/ebpfos}
}
```

## License

All original code in `eunomia-bpf/ebpfos` (`formal/`, `verifier/`, `tools/`,
`runtime/`, `scripts/`, `docs/`, `examples/`, `tests/`) is licensed under the
**MIT License** ([LICENSE](LICENSE) / [LICENSES/MIT](LICENSES/MIT)).

Original eBPF programs and kernel-interface C/header units intended to load into
the Linux kernel (`*.bpf.c` and kernel-facing interface files) are dual-licensed
under **MIT OR GPL-2.0-only** (`SPDX-License-Identifier: GPL-2.0-only OR MIT`),
preserving Linux kernel BPF loader compatibility.

The `kernel/` submodule (`eunomia-bpf/ebpfos-linux`, derived from upstream Linux)
and any verbatim upstream Linux-derived files retain their upstream
**GPL-2.0-only** license ([LICENSES/GPL-2.0-only](LICENSES/GPL-2.0-only)).
