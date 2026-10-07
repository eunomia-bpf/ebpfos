# Assembly batch handoff

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Whole-inventory MC batch, with an in-memory WK pass | WK pending; all 120 rows processed, initially 11 IR definitions | 12 existing MC host diagnostics plus batch binding/overlay diagnostic pass; no new opcode semantics |
| All 14 emitted definitions through WK’s compiler and canonical stock loader | 2 individual admissions (`__fentry__`, `nop_func`); 12 compiled; full-image headline pending | Canonical KVM load batch; no opcode changes or new differential test |
| Retain declared C debug types; emit function records for decoded extents | +1 (`__static_call_return`); now 3/14 individually admitted; SSSE3 Blake reaches nullable-pointer checking | No opcode change: LLVM IR diff unchanged; existing copy-family KVM differential applies |
| Tail-transfer prototype worklist and identical ELF-extent ABI propagation | WK pending; 11→14 IR definitions (`memcpy_orig`, `memcpy`, `__pi_memcpy` added) | Full batch output feeds the copy-family test: 1,024 separate native/eBPF KVM pairs, zero differences; full buffers, guards and returns |

Current output: **14 lifted, 47 weak C-body alias obligations, 59 unavailable**.
Latest WK load/codegen failures: missing pointer BTF types 8; nullable-pointer
access 1; BPF stack limit 2. Raw diagnostics retain every failure.

Remaining lift failures: exception recovery 24; ABI 19; stack addressing 4;
typed data relocations 4; call ABI 2; direction flag 2; external branches 2;
opcodes 2. Aliases to `sys_ni_syscall` require prototype-compatible linking;
`__SCT__*` is excluded. Failed bodies remain declarations, with raw diagnostics.

Core first: `copy_mc_enhanced_fast_string` needs Linux machine-check recovery
(type 14); `__switch_to_asm` needs task-context bindings. Faultable instructions
and entry operations need typed single-instruction KOperations and P7/P8
contexts. Ordinary local stack frames in computational code still need compiler
frame recovery. These are open obligations, not implemented substitutions.

The copy-family program retains `__memcpy`, `memcpy_orig` and its test entry.
Stock admission: canonical Linux 7.1.8 `#10`, 4,215 processed instructions at
the unchanged 1M limit, states 4/45/45. Native oracle uses that Linux separately;
eBPF execution uses Linux 7.1.8-00269-gb809cfaaf37b-dirty `#63`; all guests
have four CPUs. The test uses actual 256-aligned private buffers, lengths 0–96,
unaligned accesses and all post-state bytes. This does not admit kernel callers.
No private closure measurement is used as a WK headline.

Raw: `results/p-asm-batch-20261007.tar.gz` (baseline),
`results/p-asm-abi-batch-20261007.tar.gz` (14-body IR, full report, commands,
CLI/pass agreement, host diagnostics),
`results/p-asm-wk-admission-20261007.tar.gz` (initial WK compiler/load results),
`results/p-asm-types-batch-20261007.tar.gz` (typed IR, CLI/pass agreement,
14 host diagnostics, unchanged instruction IR),
`results/p-asm-types-admission-20261007.tar.gz` (all 14 WK results after type repair), and
`results/p-asm-copy-family-20261007.tar.gz` (differential output and verifier logs).

Rerun: `python3 experiments/p-asm-files/run-batch.py --out results/p-asm-batch-RUN --check-pass`.
It references canonical inputs and streams the existing archived image into
memory. Outputs contain only small assembly IR, metadata and compressed logs.

WK now invokes `ebpfos-asm-file-batch` before extraction. Its C++ entry is
`asm_lifter::liftAssemblyBatch` in `tools/componentizer/plan/asm_file_batch.h`;
the plugin is `asm_file_batch.cpp`, built with `-DEBPFOS_ASM_BATCH_PLUGIN`.
The pass preserves original caller/global identities when rebinding constraints.
Its `EBPFOS_ASM_FILES_{CATALOG,FEATURES,IMAGE,REPORT}` inputs are wired in WK's
runner. The standalone `assembly.bc` contains definitions, constants and
referenced declarations only. Admission and closure-complete await WK's full run.
