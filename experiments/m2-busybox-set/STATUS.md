# BusyBox matching-image set (canonical)

**One cohort:** 999 distinct BusyBox-executed functions, 107,108 traced calls, all exact function joins to the linked IR from the **same** 4-vCPU KVM guest image. The preserved table is [`canonical-executed.tsv`](canonical-executed.tsv); [`canonical.json`](canonical.json) fixes the image and IR SHA-256 values. Trace: `results/p-atomicxor8-20261003/trace/trace.txt`; image: `/tmp/p-atomicxor8-20261003/build/arch/x86/boot/bzImage`; IR: `/tmp/p-atomicxor8-20261003/vmlinux-save.o.0.4.opt.bc`. Linux 7.1.8 at `515e6c58c`, Clang/LLVM 18.1.3. `canonical.py` checks both image and IR bytes before a run.

The older 993-function cohort used a different image and is **not comparable**. Its results and earlier cohorts are archived in [`docs/history/m2-busybox-set-precanonical.md`](../../docs/history/m2-busybox-set-precanonical.md). Each round below uses the canonical 999-function table, a committed pass and driver, and the stock verifier in real KVM. Compiler and verifier counts are per function; arena compat isolation is not verification, and verifier admission is not live replacement.

## Full-set rounds

Each row names the P/U landing that triggered the run. First failures are mutually exclusive. The linked residue table splits `unmapped_x86_operation` by first opcode or section convention. Raw logs and per-function outcomes are under the cited `results/` path.

- `9185fb2a113a`: compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=33, verifier_invalid_access=31, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=156, section:.altinstructions=144, opcode:orw=115, opcode:movl=66, opcode:shrl=57 ([all](residue/9185fb2a113a.tsv)); 4 four-vCPU KVM batches; raw `results/m2-canonical-p9185-20261003`. Arena compat isolates; it does not verify.
