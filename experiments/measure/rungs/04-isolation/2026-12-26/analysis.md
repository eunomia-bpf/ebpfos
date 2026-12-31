# `04-isolation` Verification Census (2026-12-26, `ebpfos/v7.1.8@f736aeb034`)

This record documents the 2026-12-26 `04-isolation` static verification census reported in the arXiv paper (`yunwei37/ebpfos-paper@6074d14`), superseding the verification share of the [2026-11-20 baseline](../2026-11-20/analysis.md) (`c6426300d8`, shipped in prebuilt release `v0.1.0`) while keeping the same 31,692-function `04-isolation` configuration inventory.

## Summary

- **Kernel revision**: `eunomia-bpf/ebpfos-linux` branch `ebpfos/v7.1.8`, commit `f736aeb034` (verifier PRs `#105`, `#107`–`#119`), pinned in `eunomia-bpf/ebpfos` PR `#286` (`ffc38bca6b`).
- **Verification policy**: `BPF_POLICY_LIVEPATCH` (upstream live-replacement tier). The strict `BPF_POLICY_SAFE` negative test suite remained unchanged and rejected **539 / 539** unsafe/forged-contract cases on the same build.
- **Six definition-based quantities (`04-isolation`)**: **31,692 / 31,692 / 31,691 / 24,362 / 29,094 / 1**
  - Configured C function definitions: **31,692**
  - Compiled to eBPF: **31,692** (100%)
  - Running as eBPF JIT from boot: **31,691** (`1` native wrapper: `bpf_ebpfos_x86_wbnoinvd`)
  - Statically verified: **24,362 / 31,692 (76.9%)**, or **24,362 / 30,226 (80.6%)** of the 30,226 functions completing within verifier budgets and load limits (conservative count excluding 72 additional functions verified only on single-function OOM retries, which bring the total to 24,434 / 77.1%)
  - Trusted (eBPF JIT without static verification): **7,329 / 31,692 (23.1%)** (`24,362 + 7,329 + 1 = 31,692`)
  - Standalone live-replaceable and rollback-capable: **29,094 / 31,692 (91.8%)**

## Progression from `2026-11-20` Baseline

| Snapshot | Kernel commit (`ebpfos/v7.1.8`) | Verified (`of 31,692`) | Share (`of 31,692`) | Share (`of 30,226` within budgets) | Classified refusals |
|---|---:|---:|---:|---:|---:|
| [2026-11-20 baseline (`v0.1.0`)](../2026-11-20/analysis.md) | `c6426300d8` | 20,980 | 66.2% | — | 8,165 |
| `pin62` combined replay (PR `#258`) | `bac9a27f9a` | 23,666 | 74.7% | 78.3% | 4,594 |
| **`pm56` (`2026-12-26`, PR `#286`)** | **`f736aeb034`** | **24,362** | **76.9%** | **80.6%** | **3,588** |

The `30,226`-function replay set consists of 30,104 functions across 38 base groups plus 122 functions in the `explicit25` overlay. The remaining 1,466 entries from the [2026-11-20 verification table](../2026-11-20/stages/verification.csv) hit guest load worker OOM (`signal 9`, 1,202) or the 60 s per-load CPU budget (264). Relative to `pin62` (23,666), PRs `#107`–`#119` added **+696** verified functions with **0** regressions.

## Trusted Tier Breakdown (`7,329` Functions)

Among the 7,329 trusted eBPF functions (`31,691 - 24,362`), verifier logs classify the first rejection for **3,588** functions (3,572 on the main pass plus 16 from the 12 GiB OOM rerun), while **3,741** exceed verification budgets or load limits (`1,495` incomplete, `621` load infrastructure, `160` explicit budget exceeded, and `1,465` excluded from the 30,226 replay set):

| First rejection category | `2026-11-20` (`8,165`) | `pin62` (`4,594`) | **`2026-12-26` (`3,588`)** |
|---|---:|---:|---:|
| `pointer_provenance` (unknown pointer origin) | 3,684 | 2,174 | **1,756** |
| `other` (unmodeled helpers & assembly) | — | 585 | **582** |
| `offset_bounds` (offsets out of range) | 1,367 | 552 | **548** |
| `program_context` (program context accesses) | 342 | 228 | **228** |
| `call_structure` | — | 153 | **153** |
| `stack` | — | 84 | **94** |
| `ownership` | — | 90 | **73** |
| `btf_prototype` | — | 68 | **71** |
| `memory_bounds` (accesses past object end) | 1,358 | 520 | **47** |
| `loop_bound` | 17 | — | **22** |
| Remaining minor classes | — | 140 | **14** |

## Safety and Performance Controls (`f736aeb034`)

- **Strict safety policy (`BPF_POLICY_SAFE`)**: negative test suite rejected **539 / 539** unsafe/forged-contract cases (zero relaxations on `safe`).
- **Isolated TCP steady-state latency vs. native Linux**: CUBIC `+0.65%`, Reno `+0.20%`.
- **Container workload verified view (`case5`)**: verified definitions on the PostgreSQL + nginx paths rose from `1,368` (`2026-11-20`) to **1,588** (`1,592` with single-run OOM retries).

## Provenance and Reproduction

- The smaller configurations (`01-minimal`, `02-network`, `03-filesystems`) retain their [2026-11-19 / 2026-11-21 measurements](../../../README.md) (`69.9%`, `70.0%`, `66.8%`); the prebuilt `v0.1.0` release bundle retains the `2026-11-20` `c6426300d8` image (`20,980` verified / `66.2%`).
- Machine-readable summary: [summary.json](summary.json). The full per-function `pin62/replay-30226.csv` and `pm56` raw logs were produced on the external build host (`phobos-vt`), which has been offline since 2026-12-28 awaiting onsite recovery; the exact kernel and compiler commits (`ebpfos/v7.1.8@f736aeb034` and `eunomia-bpf/ebpfos@ffc38bca6b`) are public and can be replayed with `python3 -m tools.aot.census_export --verify-only` against `04-isolation` objects.
