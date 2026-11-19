# eBPFOS

eBPFOS compiles unmodified Linux C source into eBPF and builds the kernel image
**ahead of time**. The production pipeline compiles the configured source,
loads the resulting programs through the kernel verifier and x86 JIT, and
links their emitted machine code into the boot image through Kbuild. Each
function retains its verified, trusted or native tier and the evidence for
that decision. The compiler, verifier and JIT decide which bodies they accept.

The same component identities support live replacement, scoped versions and
rollback. The design keeps original native objects in place and adds no check
to an ordinary call path. This is a research prototype; boot acceptance,
verification coverage and live-update acceptance are separate results.

## Current results

The [generated function table](docs/function-status.md) records receipt-backed A/B verdicts, verified shares, runtime and live-replacement results, their tested cohorts and raw evidence. [Result locations](docs/results-index.md) link to the owning experiments; [implementation work](docs/implementation.md) records current assignments.

The [measurement definition](docs/measurement.md) describes the six numbers. Retained cohort results and fresh-source runs keep their own input identities and limits. Additional project checks are developed separately under [verifier/](verifier/README.md); the current integration state is recorded in [design.md](docs/design.md#verification) and [AGENTS.md](AGENTS.md).

## Build and test

Use the matching Linux Workspace with the pinned `kernel/` submodule, LLVM/Clang
18 and its development headers, the dependencies in
[testing.md](docs/testing.md), and a Python environment containing
`requirements-test.txt`. Real execution checks require `/dev/kvm`, QEMU, cpio
and static BusyBox. The shared Workspace's prepared Python environment is
`/workspaces/.agent-state/full-test/venv/bin/python`.

The one build, boot and measurement path is the persistent tree: `tools/aot/tree.mk` targets run as queued jobs
through `experiments/edit-loop/pipeline_run.sh` (see [tools/README.md](tools/README.md) and
[experiments/edit-loop/](experiments/edit-loop/)). Each configuration publishes its six numbers into
`experiments/measure/rungs/<configuration>/`. Host and guest tests use the shared `make test` entry; guest mode uses `PYTEST_ARGS='--guest ...'`;
see [testing.md](docs/testing.md).
Raw guest outputs and status receipts go under untracked `results/`.

The November 19 no-rebuild instruction keeps the currently installed images
in place. Current work uses compatible retained inputs and raw runs; the
build routes described here are not scheduled to restore a missing image.

## Repository layout

| Path | Purpose |
|---|---|
| `kernel/` | Pinned Linux source, upstream verifier/JIT and kernel integration. |
| `tools/` | Shared compiler, AOT image tools, evaluation and KVM transport; [guide](tools/README.md). |
| `runtime/` | Component loading, entry links, native source versions and workload interfaces. |
| `tests/` | Shared compiler integration and kernel-function behavior fixtures; [guide](tests/README.md). |
| `verifier/` | Standalone verifier PoCs, tests and checks; [integration boundary](verifier/README.md). |
| `docs/` | Living design, implementation, testing, results and the [job-to-module map](docs/code-map.md). |
| `experiments/` | Cited reports, active work and retained inputs; [directory index](experiments/README.md). |
| `archive/` | Historical documents, lessons and inactive experiment records; [guide](archive/README.md). |
| `formal/` | Lean models, proofs and their documented assumptions. |
| `configs/` | Kernel configuration fragments and delta notes; [guide](configs/README.md). |
| `scripts/` | Existing kernel-image, BusyBox and pahole build support; [guide](scripts/README.md). |
| `results/` | Raw job output; cited tracked reproduction records remain at their reader paths. |
| `.devcontainer/` | Development-container configuration. |
| `.github/` | Repository CI workflow. |

Start with the [design index](docs/design/README.md),
[execution design](docs/design.md) and [formal design](formal/design.md).
