# eBPFOS

eBPFOS aims to compile unmodified Linux source into statically verified eBPF
and replace components while the kernel runs. The end state leaves only
single-instruction KOperations outside compiled eBPF. Objects stay in place,
with typed access and no added checks on ordinary call paths.

The current stages start with dyn link of the running kernel, then grow the
compiled and verified tiers. Verified eBPF, trusted eBPF and native code are
reported separately. Components start as individual functions; functions
that cannot be replaced alone are attached to their component. Native Linux
runs separately as the differential oracle.

See the [current design](docs/design/README.md), the
[frozen end-state design](docs/design.md), and the
[current work](docs/implementation.md). The formal design is in
[formal/design.md](formal/design.md), and its paper is in
`formal/paper/`. Current results are in
[WK STATUS](experiments/wk-whole-kernel/STATUS.md).
This is a research prototype.

## Build and test in KVM

```sh
git clone --recurse-submodules https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
make kvm-test
```

Execution results count only from a real 4-vCPU KVM guest; raw runs are
written under `results/`.

## Repository layout

| Path | Contents |
|---|---|
| `tools/componentizer/` | Shared compiler and LLVM passes, dispatched by `tools/compiler.py`. |
| `tools/aot/` | Ahead-of-time native section replacement and image build. |
| `tools/eval/`, `tools/kvm_guest/` | Evaluation libraries and shared KVM transport. |
| `runtime/` | Component loading/linking, native versions, observations and runtime tests. |
| `kernel/` | Pinned Linux submodule and upstream verifier/JIT implementation. |
| `tests/`, `formal/` | Integration fixtures and the formal model. |
| `experiments/` | Active work and retained configured inputs; [directory index](experiments/README.md). |
| `experiments/archive/` | Finished reports grouped by family, with their analysis and CSVs. |
| `docs/` | Current documentation and the [module map](docs/code-map.md). |
| `docs/lessons/`, `docs/history/` | Indexed lessons and finished historical records. |
| `docs/paper/` | Current paper, maintained by the PAPER lane. |
| `results/` | Untracked raw execution output; reusable external inputs keep their configured `/workspaces` paths. |
