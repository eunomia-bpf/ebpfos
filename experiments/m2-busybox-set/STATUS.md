# BusyBox end-to-end measurement

**Canonical cohort:** 1,012 functions /107,384 events, committed Linux `2d3e88d9f`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-2d3e88d9f/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU KVM trace. Previous cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**Latest completed end-to-end running: 23/1,020 (previous e8e cohort)**

C++ `5bc8fbaec711`: 26 substituted, 23 exercised, 5,296 compiled calls, zero fallback, equal output, divergence -1. Call share unmeasured. Raw `results/m2-unified-e8e-5bc8-20261006.tar.gz`.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 813 | native permission 293; scalar dereference 97 |
| codegen | 101 | BPF stack 31; invalid asm register/token 28 |
| entry | 66 | nonstruct pointer result 26; native BTF function count zero 18 |
| extract | 11 | unavailable native import 11 |
| lower | 3 | invalid no-CFI record 2; broken module 1 |
| workload | 3 | not exercised 3 |

839 emitted /26 stock admitted; admission-to-running gap 3; BTF-resolution failures 0. This is the latest completed oracle, not current-pin composition.

**Current phase: design before rollout (`b186a217`).** Broad matching round stopped; its absent PIDs, partial logs and unchanged-object reload are archived in `results/m2-unified-2d3e88d-3206-20261006.tar.gz`. Retired own incomplete build scratch; canonical inputs retained.

**Idiom census:** read-only C++ LLVM18 pass covers all 1,012 definitions. [IDIOMS.md](IDIOMS.md) publishes counts, rejected-root sets, allocation sinks and greedy coverage; raw `results/m2-idiom-value-flow-20261006.tar.gz`.

Latest completed outcomes project by name onto 1,008 current roots: load805/codegen99/entry65/extract11/lower2/workload3/running23; four current roots unmeasured. This cross-cohort projection establishes no new admissions.

Largest own-body candidates: field writes597, global writes224, per-CPU460, lock release274/acquire258, unknown constant loop bound264, list/tree260, container122, reference131, tags99. Native effects: possible writes873, RCU305, references180, list/tree210, interrupt state181. Observed sets are not exhaustive blocking proofs.

First-failure cross-check:339/367 comparable load rejections agree (92.4%);28 disagree;438 unclassified. All mismatches are listed. After scoped pilots cover2 prior load-rejected sets, the first conditional bundle {field writes, native possible writes} adds41 (43 cumulative)/792 eligible sets, with16 supported first failures; the next21-idiom bundle reaches447. Conditional coverage, not predicted passes.

43 host idiom fixtures and unchanged normalized IR pass; five report tests pass. Removed Python paths present0/82 (snapshot). Census stays read-only; scoped field pilots below add load-time authority plumbing, no verifier change.

Value-flow census now excludes select conditions and GEP indexes from allocation ancestry, and select conditions from pointer ancestry. Three fixture false positives reproduced and corrected; full-cohort sets/sinks/greedy unchanged. Native effects retain immediate-body inlined API scopes; no scope pairing or admission inferred.

**Scalar-field pilot complete:** [design](../../docs/idioms/kernel-writes.md), [report](WRITE-PILOTS.md):2 emitted, admissions0→2, running0→2;4+42=46 compiled calls,zero fallback,equal BusyBox output,divergence−1 in four-vCPU KVM. No/wrong-width grants reject both. Existing L1; explicit reviewed pilot authority, not automatic ownership. Globals/per-CPU writes unproven. Raw `results/m2-write-pilots-20261006.tar.gz` (666 files /46,121,450 bytes, all archive payloads compared before scratch retirement).

**Coverage refresh:**6 current observed sets complete (+2 former load rejections), scoped to paired proven pilots; U locking and V's single container/bitfield examples remain below the paired threshold. Raw `results/m2-write-design-final-20261006.tar.gz`; five report tests pass. No broad rollout. Latest whole-cohort counts unchanged:839 emitted/26 admitted/23 running on previous cohort. Arena compat isolates, not verifies. [Pin handoff](REPIN.md); [history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->
