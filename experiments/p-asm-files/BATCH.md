# Assembly batch handoff

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Whole-inventory MC decoding, tail prototypes and identical ELF-extent ABI propagation | All 120 rows attempted; 11→14 IR bodies initially; two empty exports admitted individually by WK | Copy family: 1,024 separate native/eBPF KVM pairs, zero differences; full buffers, guards and returns |
| Retain declared C types and emit debug records for decoded extents | +1: `__static_call_return`; SSSE3 Blake progresses from missing BTF type to nullable-pointer rejection | Instruction IR unchanged; existing copy-family differential retained |
| Decode original caller bytes around alternatives; project register results proven identical to inputs at every return | +2: `__sw_hweight32`, `__sw_hweight64`; 14→16 IR bodies | Register/arithmetic family: 1,024 separate native/eBPF KVM pairs, zero differences; source alternatives remain in callers |
| Recover bounded private frames; scalar memory arithmetic, rotates/double shifts, aligned vector stores and SSE/VEX qword shifts | +0 admitted; `sha256_transform_avx` gains an IR body and BPF code (16→17 lifted); next failure is nullable-pointer access | Existing SHA family: 1,024 separate native/eBPF KVM pairs and independent SHA calculations, zero differences; original lifted AVX body retained |

Current complete assembly batch: **17 lifted, 47 weak C-body alias obligations,
56 unavailable**. WK compiled **15/17** and the canonical stock verifier admitted
**5/17** individually. These are assembly counts; whole-image admission and
closure-complete await WK's full run. `__SCT__*` remains SC's lane.

Remaining lift failures: exception recovery 24; caller state/ABI 17; indexed
frames 2; bootstrap stack context 1; vector alignment 1; typed data relocation
4; call ABI 2; direction flag 2; external branches 2; opcode 1.
Latest codegen/load failures: incomplete pointer BTF types 8; nullable-pointer
access 2; BPF stack limit 2. Every failure is retained raw.
Core: `copy_mc_enhanced_fast_string` requires machine-check recovery (type 14);
`__switch_to_asm` requires P7/P8 task-context bindings. Frame indices need bounds
proofs; SSSE3 SHA needs a static alignment proof for its table induction.

Native oracle and stock admission: canonical Linux 7.1.8 `#10`. Differential
eBPF execution: Linux 7.1.8-00269-gb809cfaaf37b-dirty `#63`; differential guests
have four CPUs. SHA-family admission processed 11,570 instructions at the
unchanged 1M limit, states 4/9/9. Host diagnostics: three batch tests, twelve MC
tests and eleven frame/opcode tests; unknown frame bytes and escaping addresses
are rejected. The tested and final batch overlays are byte-identical.

Raw latest: `results/p-asm-private-frames-20261007.tar.gz` (17-body IR,
CLI/pass agreement, host diagnostics), `results/p-asm-private-frames-admission-20261007.tar.gz`
(all 17 WK results), `results/p-asm-private-frame-kvm-20261007.tar.gz` (SHA differential).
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
