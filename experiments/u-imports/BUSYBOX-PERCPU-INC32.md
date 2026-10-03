# Loaded per-CPU increment, 2026-10-03

The generic U machine pass now lowers `incl %gs:$0` when both tied operands
are the same pointer loaded from a native object. It passes that pointer to
BPF helper 154, whose result retains the stock verifier's per-CPU pointer
type, then emits a 32-bit atomic add of one. The x86 increment has no return
value; the atomic add preserves its effect and is stronger than the source
instruction. The named `__preempt_count` path still uses the separate
preemption effect. The form table records both uses of the instruction.

`clang++` built the LLVM 18.1.3 plugin, and `opt-18` verified extracted
`path_get` IR with the inline asm replaced by helper 154 and `atomicrmw add`.
Both full arms used the same 993 BusyBox-executed roots, IR, matching image
SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
bindings, KOperation IDs, committed ABI pass, and pinned other passes.
Clang/llc reported Ubuntu LLVM 18.1.3. All three batches in each arm ended
in real four-vCPU KVM guests. Raw coverage, preflight and guest logs are in
`results/u-busybox-inc32-20261003/{baseline-full,candidate-full}/`.

| Matching-image set | Control | Candidate | Change |
| --- | ---: | ---: | ---: |
| BPF objects | 238/993 | 241/993 | +3 |
| Stock verifier admissions | 61/993 | 61/993 | 0 |
| Preflight closure stops | 12,444 | 12,442 | -2 |

Five path-related roots newly emit BPF: `__legitimize_path`,
`legitimize_root`, `set_root.14172`, `path_get`, and `__legitimize_mnt`.
`___task_rq_lock` and `get_fs_type` lose codegen in this paired run on
different x86 forms, giving the net +3; their regression cause is unresolved.
Each new object fails libbpf open before verifier admission because the
closure imports `__SCT__tp_func_contention_end` without external BTF.
The 16-function pipe-write slice remains 4 compiled and 1 admitted.
These are synthetic-entry load probes, not BusyBox execution in compiled
form; arena compatibility provides isolation, not verifier admission.
