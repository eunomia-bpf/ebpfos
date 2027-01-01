# eBPFOS Artifact Guide

This guide provides a fast, zero-hardware verification entry point for the eBPFOS arXiv paper
(`paper/` submodule pinned at [`yunwei37/ebpfos-paper@6074d14`](https://github.com/yunwei37/ebpfos-paper/commit/6074d147820ff45a15432724e086d7fb3f5a6c0b))
alongside the full KVM / kernel-image reproduction paths. All historical records, operator
directions, and raw experiment directories remain preserved in place.

## 1. Zero-Hardware Quickstart (Under 1 Minute)

Verify the structured paper-to-receipt ledger, exact `04-isolation` `summary.json` cross-checks,
primary record presence, and core documentation links without KVM or root privileges:

```bash
python3 tools/verify_artifact.py
```

The machine-readable ledger lives at [`docs/evaluation/arxiv-paper-summary.json`](docs/evaluation/arxiv-paper-summary.json),
and the full claim-by-claim table covering every literal number in the paper lives at
[`docs/evaluation/paper-numbers.md`](docs/evaluation/paper-numbers.md).

## 2. Paper-to-Repository Crosswalk (`ebpfos-paper@6074d14`)

| Paper Claim | Reported Value | Primary Record in Repository | Reproduction Mode |
| --- | --- | --- | --- |
| `04-isolation` verification (overall / within budgets) | 24,362 / 31,692 (76.9%) · 80.6% of 30,226 | [`experiments/measure/rungs/04-isolation/2026-12-26/analysis.md`](experiments/measure/rungs/04-isolation/2026-12-26/analysis.md), [`summary.json`](experiments/measure/rungs/04-isolation/2026-12-26/summary.json) | Zero-HW check + KVM (`python3 -m tools.eval measure`) |
| `04-isolation` trusted remainder | 7,329 (3,588 classified refusals + 3,741 budget/load limits) | [`experiments/measure/rungs/04-isolation/2026-12-26/summary.json`](experiments/measure/rungs/04-isolation/2026-12-26/summary.json) | Zero-HW check |
| `01-minimal`, `02-network`, `03-filesystems` | 69.9% (15,540), 70.0% (18,794), 66.8% (20,539) | [`01-minimal`](experiments/measure/rungs/01-minimal/2026-11-19/analysis.md), [`02-network`](experiments/measure/rungs/02-network/2026-11-19/analysis.md), [`03-filesystems`](experiments/measure/rungs/03-filesystems/2026-11-21/analysis.md) | Zero-HW check + KVM |
| `v0.1.0` frozen release bundle baseline (`04-isolation`) | 20,980 / 31,692 (66.2%) | [`experiments/measure/rungs/04-isolation/2026-11-20/analysis.md`](experiments/measure/rungs/04-isolation/2026-11-20/analysis.md) | `ebpfos fetch` (`v0.1.0`) + KVM |
| Safety & live replacement (`BPF_POLICY_SAFE`, live swap) | 539/539 rejected; 91.5–91.8% live replaceable; 1,165 executed defs | [`experiments/measure/rungs/04-isolation/2026-12-26/analysis.md`](experiments/measure/rungs/04-isolation/2026-12-26/analysis.md), [`experiments/case5-verified-view/README.md`](experiments/case5-verified-view/README.md) | KVM |
| Real-time & networking performance | TCP CUBIC +0.65% / Reno +0.20%; timer overruns 0.35–0.59%; BBR 10.8s → 1.2s; HAProxy 1.44×; 70.1% IPI reduction; 200,179 PG txns | [`experiments/perf/realtime/analysis.md`](experiments/perf/realtime/analysis.md), [`docs/evaluation/paper-numbers.md`](docs/evaluation/paper-numbers.md) | KVM + `v0.1.0` images |
| Image & JIT footprint | `bzImage` 6.7 vs. 5.0 MB (1.34×); `ext4` JIT 24.2 MB | [`docs/evaluation/paper-numbers.md`](docs/evaluation/paper-numbers.md) | Build / `v0.1.0` images |
| Lean 4 formal verification | 174 `.lean` files, 42,223 LoC, 2,182 theorems/lemmas, 0 `sorry`, 0 custom axioms | [`formal/README.md`](formal/README.md) | `cd formal && lake build` |
| Kernel diff vs. upstream Linux 7.1.8 | +38,731 / −3,710 LoC across 268 files (15,517 LoC in 131 new files) | `kernel/` submodule (`v7.1.8..HEAD`) | `git -C kernel diff --shortstat v7.1.8..HEAD` |

## 3. Public Git Inputs vs. External / KVM Prerequisites

- **Directly verifiable from Git (no KVM, no downloads):**
  - `python3 tools/verify_artifact.py` (ledger arithmetic, `04-isolation` `summary.json`, primary record presence, link integrity)
  - `cd formal && lake build` (Lean 4 formalization, requires Lean toolchain pinned in `formal/lean-toolchain`)
  - Unit tests (`pytest`) and component examples CI (`.github/workflows/`)
- **Requires KVM (`/dev/kvm`) and the prebuilt `v0.1.0` release bundle (`ebpfos fetch`):**
  - Live kernel boot (`ebpfos vm --image aot --command ...`), live function replacement (`ebpfos publish` / `ebpfos rollback`), and end-to-end workload replays (Apache, HAProxy, PostgreSQL, Redis, TCP BBR/CUBIC/Reno, `ext4` replacement).
  - Note: raw guest archives and large prebuilt disk images are stored outside Git (release bundle `v0.1.0` and workspace storage); each experiment's `config.json` and `analysis.md` under [`experiments/`](experiments/README.md) records the exact command and setup.

## 4. Navigation

- Repository overview: [`README.md`](README.md)
- Complete paper-numbers audit: [`docs/evaluation/paper-numbers.md`](docs/evaluation/paper-numbers.md)
- Experiment family index: [`experiments/README.md`](experiments/README.md)
- Formal proofs: [`formal/README.md`](formal/README.md)
