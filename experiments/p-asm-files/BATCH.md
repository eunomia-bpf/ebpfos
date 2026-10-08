# Assembly batch

All **120 real assembly catalog rows** (66 attributed, 54 decoded extents)
are attempted together: **29 lifted / 47 weak C-body alias obligations /
44 unavailable**. Static-call trampolines belong to SC.

Current code compiles **27/29 source bodies** and admits **eight named own
bodies** in the matched WK replay: **zero admission gain**. WK `215402`'s
prepared SHA-NI body contains the unshipped paired 64-bit vector reads.
Replaying its sampled bodies compiles 26/29; current code restores SHA-NI
(27/29), with eight source admissions in both. This is a recovered compiler
failure; admissions stay unchanged. Completed whole-image WK `191144`:
**13,758 compiled /
2,347 own-body admitted / 2,194 closure-complete of 20,965**; no per-rule
attribution. The next full run is `215402`.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Discard XMM shuffle loops, bounded dword tables, smaller ternary Boolean formulas and their combined trial after replaying every body | **+0**: every trial stays at 27/29 source bodies compiled. Baseline and combined trial each admit the same eight source bodies in stock KVM; no trial code is shipped | No new differential execution: all four trials are discarded. Stock load logs and compiler diagnostics are retained |
| Extend the existing SHA family with explicit-source and destination aliases of the implicit XMM0 message | **+0 source admissions**. All source bodies replayed with WK's recorded recipe and preparation attributes; current 27/29 compile, eight admit. Shared MSG1/MSG2 helper trial is unshipped: 27→27 compiled | **1,024 native/eBPF KVM pairs, zero differences**, canonical stock load; upper lanes, flags, all output bytes, guards and unchanged inputs. Two SHA and 13 file controls pass |
| Reuse one 96-byte private scratch set for every YMM byte-shuffle site; snapshot inputs and results before reuse | **+0 matched WK admissions**: 27/29 source bodies compile and eight admit with both versions. All 120 rows remain 29 lifted / 47 aliases / 44 unavailable. The twelve-site opcode regression exceeds the unchanged BPF stack limit before the fix and compiles after it; whole-image acceptance remains pending | One SIMD family: **1,024 native/eBPF KVM pairs, zero differences**, canonical stock admission; twelve dependent shuffles, destination/mask/data aliases, lane boundaries, flags, complete output and guards. 13 file and 37 SIMD/frame controls pass |
| Earlier SIMD representation and helper trials | **Unshipped**: no source-compilation gain; paired 64-bit reads regress 27→26 and are absent from current code. BLAKE and SHA-RORX still exceed the spill stack | AVX2 KVM: 1,024 pairs, zero differences. EVEX execution untested because the host lacks AVX-512 |

Highest-ranked open bodies need machine-check/exception recovery
(`copy_mc_enhanced_fast_string`, nofault copies), CPU storage identity
(`_prb_read_valid`: scalar `cpu_number`; `native_sched_clock`: `cyc2ns`)
or P7/P8 task-stack context (`__switch_to_asm`). These
requirements remain open; no replacement bodies or verifier-limit changes.
WK preparation leaves `ebpfos.percpu.gs-only` unset on both globals; their
MC register constraints bind, but the reads lack a proven CPU storage identity.

Spill-trial evidence: `results/p-shuffle-xmm-20261008.tar.gz` (four all-120 runs, source IR and compiler snapshots, frozen WK replay of every emitted body, paired stock KVM load logs, and core GS-read diagnostics). The two compiler failures remain `blake2s_compress_avx512` and `sha256_transform_rorx`, both over the unchanged BPF stack limit.

SHA evidence: `results/p-sha-current-all-20261008.tar.gz` (all 120 rows and CLI/pass agreement); `results/p-sha-schedule-20261008.tar.gz` (discarded helper trial, sampled/current all-body compiler and stock KVM replay); `results/p-sha-alias-kvm-20261008.tar.gz` (one SHA family). No helper trial code is shipped.

Scratch-rule evidence: `results/p-shuffle-storage-20261008.tar.gz` (all 120 rows, CLI/pass agreement, paired WK compiler and stock KVM checks, observed baseline stack failure, controls and the unshipped helper experiment); `results/p-shuffle-final-kvm-20261008.tar.gz` (one twelve-shuffle family). The helper adds no source-compilation gain and is unshipped.

Earlier raw evidence: `results/p-vector-loads-20261008.tar.gz`,
`results/p-permute-20261008.tar.gz`,
`results/p-vector-final-kvm-20261008.tar.gz`,
`results/p-vector-pointers-before-kvm-20261008.tar.gz`,
`results/p-vector-pointers-kvm-20261008.tar.gz`,
`results/p-vector-pairs-final-kvm-20261008.tar.gz`.
Earlier rules remain in git history and the existing
[batch history](../../docs/history/2026-10-08-assembly-batch-before-short-report.md).
Canonical IR/BTF/images are referenced; raw directories are compressed.

Rerun: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
WK runs `ebpfos-asm-file-batch` before extracting the image's functions.
