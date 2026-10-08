# Assembly batch handoff

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Whole-inventory MC decoding, tail prototypes and identical ELF-extent ABI propagation | All 120 rows attempted; 11→14 IR bodies initially; two empty exports admitted individually by WK | Copy family: 1,024 separate native/eBPF KVM pairs, zero differences; full buffers, guards and returns |
| Retain declared C types and emit debug records for decoded extents | +1: `__static_call_return`; SSSE3 Blake progresses from missing BTF type to nullable-pointer rejection | Instruction IR unchanged; existing copy-family differential retained |
| Decode original caller bytes around alternatives; project register results proven identical to inputs at every return | +2: `__sw_hweight32`, `__sw_hweight64`; 14→16 IR bodies | Register/arithmetic family: 1,024 separate native/eBPF KVM pairs, zero differences; source alternatives remain in callers |
| Recover bounded private frames; scalar memory arithmetic, rotates/double shifts, aligned vector stores and SSE/VEX qword shifts | +0 admitted; `sha256_transform_avx` gains an IR body and BPF code (16→17 lifted); next failure is nullable-pointer access | Existing SHA family: 1,024 separate native/eBPF KVM pairs and independent SHA calculations, zero differences; original lifted AVX body retained |
| Prove SIMD table-induction alignment with LLVM ScalarEvolution | +0 admitted; `sha256_transform_ssse3` gains an IR body and BPF code (17→18 lifted); next failure is nullable-pointer access | Existing SHA family with SSSE3: 1,024 separate native/eBPF KVM pairs and independent SHA calculations, zero differences |
| Prove narrow-register upper halves from original MC callers and project register results constant at every return | 18→19 lifted (`__clear_pages_unrolled`); admission increase awaits WK | Four host batch tests pass; page-family KVM attempt interrupted before execution, no differential claim |
| Rerun every emitted body with current WK lowering and its KVM stock loader | 17/19 compiled, 7/19 admitted individually; shared compiler changes included, whole-image delta pending | Existing family differentials retained; stock admission only in this run |

Current complete assembly batch: **19 lifted, 47 weak C-body alias obligations,
54 unavailable**. Current WK lowering tools compile **17/19** and the
canonical stock verifier admits **7/19** individually. These are assembly counts; whole-image admission and
closure-complete await WK's full run. `__SCT__*` remains SC's lane.

Remaining lift failures: exception recovery 24; caller state/ABI 16; indexed
frames 2; bootstrap stack context 1; typed data relocation
4; call ABI 2; direction flag 2; external branches 2; opcode 1.
Latest codegen/load failures: pointer return ABI 5; incomplete pointer BTF
types 2; nullable-pointer access 3; BPF stack limit 2. Every failure is retained raw.
Core: `copy_mc_enhanced_fast_string` requires machine-check recovery (type 14);
`__switch_to_asm` requires P7/P8 task-context bindings. Indexed frames need
bounds and initialized-byte proofs.

Native oracle and stock admission: canonical Linux 7.1.8 `#10`. Differential
eBPF execution: Linux 7.1.8-00269-gb809cfaaf37b-dirty `#63`; differential guests
have four CPUs. SSSE3 SHA-family admission processed 11,529 instructions at the
unchanged 1M limit, states 4/9/9. Host diagnostics: three batch tests, twelve MC
tests, twelve frame/opcode controls and two SHA tests; unknown frame bytes,
escaping addresses and unaligned induction starts/strides are rejected.

Raw latest: `results/p-asm-induction-alignment-20261007.tar.gz` (18-body IR,
CLI/pass agreement, host diagnostics), `results/p-asm-induction-admission-20261008.tar.gz`
(all 18 WK results), `results/p-asm-induction-kvm-20261008.tar.gz` (SHA differential).
Tool failures retained in `results/p-asm-induction-stale-tools-20261008.tar.gz`
(cached build lacks arg-packet pass) and `results/p-asm-induction-preparation-build-20261008.tar.gz`
(concurrent SC preparation build errors); the overlay uses rebuilt WK lowering stages.
Frame evidence: `results/p-asm-private-frames-20261007.tar.gz`,
`results/p-asm-private-frames-admission-20261007.tar.gz`,
`results/p-asm-private-frame-kvm-20261007.tar.gz`.
Previous: `results/p-asm-projection-batch-20261007.tar.gz`,
`results/p-asm-projection-admission-20261007.tar.gz`,
`results/p-asm-register-family-20261007.tar.gz`.
Before result projection: `results/p-asm-register-batch-20261007.tar.gz` and
`results/p-asm-register-admission-20261007.tar.gz` (aggregate-return failures).
Earlier evidence: `results/p-asm-copy-family-20261007.tar.gz`,
`results/p-asm-types-batch-20261007.tar.gz`, `results/p-asm-types-admission-20261007.tar.gz`,
`results/p-asm-abi-batch-20261007.tar.gz`, `results/p-asm-wk-admission-20261007.tar.gz`
and `results/p-asm-batch-20261007.tar.gz`.

WK invokes `ebpfos-asm-file-batch` on its original module before extraction.
Rerun all bodies: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
Canonical IR/BTF/images are referenced; only small assembly IR and logs are archived.

Latest caller-state evidence: `results/p-asm-caller-final-20261008.tar.gz`
(all 120 rows, CLI/pass agreement, four host tests),
`results/p-asm-caller-admission-20261008.tar.gz` (before constant projection),
`results/p-asm-caller-kvm-20261008.tar.gz` (interrupted preparation).
Inline assembly failures in WK now take priority over remaining file bodies.
Current complete WK verification: `results/p-asm-wk-current-20261008.tar.gz`
(`summary.json`, `per-function.jsonl.gz`, raw compiler and KVM verifier logs).
Fresh all-120 CLI/pass run: `results/p-asm-bits-all-20261008.tar.gz`;
its assembly IR is byte-identical to the caller-state batch verified above.
