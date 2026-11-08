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

The default [source-to-A/B command](tools/aot/README.md) builds the encoder,
matching native/source inputs, compiler and exporter, then prepares the full
corpus, runs A in KVM and links B from the exact manifest A produced:

```sh
export PYTHON=/workspaces/.agent-state/full-test/venv/bin/python
"$PYTHON" -m tools.eval measure --rung 01-minimal \
  --work /workspaces/repro-inputs --out experiments/measure/repro --raw results/repro-rung1
make test
```

This command uses the default source rebuild without `--config`. The [ladder recipe](experiments/measure/ladder/config.json) records retained-cohort inputs. Reproduction attempts and their limits are recorded in the [reproduction analysis](archive/experiments/aot/a3d/repro/analysis.md); current receipt-backed results are in the [generated table](docs/function-status.md).

In the shared Workspace, MEASURE owns the rebuild/measurement command and TEST
owns the serialized `make test` run. Use the current owner and work directory recorded in [implementation work](docs/implementation.md) and the existing run configuration. Follow
[AGENTS.md](AGENTS.md) for the shared-node memory check before a large build.
The [function-check documentation](docs/testing.md#function-checks) and
[test configuration](experiments/testclean/config.json) select retained A/B
checks through the same Make/pytest test path. Finish A and B for a rung before
advancing to the next.
Raw guest outputs and status receipts go under untracked `results/`.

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
