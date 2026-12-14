## Description

**Problem statement**:

<!-- State the exact reproduced bug, safety gap, or missing capability this PR solves. Cite the failing command, test, workload, or issue. -->

**Necessity & why existing primitives are insufficient**:

<!-- Explain the root cause and why existing Linux/eBPF/eBPFOS primitives or configuration cannot solve it directly. Follow the one-path rule in CONTRIBUTING.md. -->

**Scope & diff size (`prod +X/-Y`, `test +A/-B`, `doc +C/-D`)**:

<!-- Keep to one independent root cause or cohesive capability. Confirm zero unrelated refactors, speculative abstractions, or extra bundled changes. -->

## Type of change

<!-- Delete options that are not relevant. -->

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] Security / verifier hardening (`safe` policy, TCB reduction)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Refactor / cleanup (simplifies or reduces code without changing behavior)
- [ ] Documentation / CI / tooling update

## How Has This Been Tested?

<!-- List the exact host and KVM guest commands you ran, kernel revision, outputs, and any checks you could not run. Host mocks do not establish kernel execution or verifier acceptance. -->

**Test Configuration**:

- Host OS / Python / Clang-LLVM:
- Kernel revision (`eunomia-bpf/ebpfos-linux`):
- Image / execution tier / policy (`safe` vs `livepatch`):

## Benchmark and performance impact

<!-- Required for every pull request. -->

**Performance impact analysis**:

<!-- Which hot paths does this change touch (ordinary call path, indirect ops call, view switch, publication/rollback, load-time verification)? Confirm zero checks are added to ordinary call paths, or explain why untouched paths are unaffected. -->

**Benchmark** (`main` vs. this PR, same machine and build options):

| Benchmark / metric | `main` | this PR | change |
| --- | --- | --- | --- |
|  |  |  |  |

- Command(s):
- Machine / guest configuration and runs per measurement:

## Checklist

- [ ] Follows [CONTRIBUTING.md](https://github.com/eunomia-bpf/ebpfos/blob/main/CONTRIBUTING.md) and the one-implementation-path rule
- [ ] Single responsibility (one PR, one thing): addresses one independent root cause or cohesive capability without bundling orthogonal changes
- [ ] Necessity proven with exact `prod / test / doc` line deltas and zero unrelated changes
- [ ] Verified/trusted/native counts reported separately where applicable; `paper/` untouched
- [ ] Self-reviewed; no new compiler warnings or CI regressions
