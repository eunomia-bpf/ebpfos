# Assembly batch handoff

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Whole-inventory MC decoding, tail prototypes and identical ELF-extent ABI propagation | All 120 rows attempted; 11→14 IR bodies initially; two empty exports admitted individually by WK | Copy family: 1,024 separate native/eBPF KVM pairs, zero differences; full buffers, guards and returns |
| Retain declared C types and emit debug records for decoded extents | +1: `__static_call_return`; SSSE3 Blake progresses from missing BTF type to nullable-pointer rejection | Instruction IR unchanged; existing copy-family differential retained |
| Decode original caller bytes around alternatives; project register results proven identical to inputs at every return | +2: `__sw_hweight32`, `__sw_hweight64`; 14→16 IR bodies | Register/arithmetic family: 1,024 separate native/eBPF KVM pairs, zero differences; source alternatives remain in callers |

Current complete assembly batch: **16 lifted, 47 weak C-body alias obligations,
57 unavailable**. WK compiled **14/16** and the canonical stock verifier admitted
**5/16** individually. These are assembly counts; whole-image admission and
closure-complete await WK's full run. `__SCT__*` remains SC's lane.

Remaining lift failures: exception recovery 24; caller state/ABI 17; stack
addressing 4; typed data relocation 4; call ABI 2; direction flag 2; external
branches 2; opcodes 2. Latest codegen/load failures: incomplete pointer BTF types
8; nullable-pointer access 1; BPF stack limit 2. Every failure is retained raw.
Core: `copy_mc_enhanced_fast_string` requires machine-check recovery (type 14);
`__switch_to_asm` requires P7/P8 task-context bindings. Computational local
frames need compiler frame recovery. No native whole-function substitutions.

Native oracle and stock admission: canonical Linux 7.1.8 `#10`. Differential
eBPF execution: Linux 7.1.8-00269-gb809cfaaf37b-dirty `#63`; differential guests
have four CPUs. Register-family admission processed 99 instructions at the
unchanged 1M limit, states 0/6/6. The tests retain the lifted function bodies.
Host diagnostics: three batch tests, twelve MC tests and 28 direction controls.

Raw latest: `results/p-asm-projection-batch-20261007.tar.gz` (16-body IR,
CLI/pass agreement, host diagnostics), `results/p-asm-projection-admission-20261007.tar.gz`
(all 16 WK results), `results/p-asm-register-family-20261007.tar.gz` (differential).
Before result projection: `results/p-asm-register-batch-20261007.tar.gz` and
`results/p-asm-register-admission-20261007.tar.gz` (aggregate-return failures).
Earlier evidence: `results/p-asm-copy-family-20261007.tar.gz`,
`results/p-asm-types-batch-20261007.tar.gz`, `results/p-asm-types-admission-20261007.tar.gz`,
`results/p-asm-abi-batch-20261007.tar.gz`, `results/p-asm-wk-admission-20261007.tar.gz`
and `results/p-asm-batch-20261007.tar.gz`.

WK invokes `ebpfos-asm-file-batch` on its original module before extraction.
Rerun all bodies: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
Canonical IR/BTF/images are referenced; only small assembly IR and logs are archived.
