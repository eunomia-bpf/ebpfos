# BusyBox pipe-write slice, 2026-10-02

The matching Clang/LLVM 18.1.3 image has SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
In a real four-vCPU KVM guest, `busybox sh -c 'echo EBPFOS | cat; cat /hello'`
printed `EBPFOS` and `hello from the initramfs`. The function-graph tracer,
rooted at `ksys_write`, captured the pipe write from `echo`. All four CPU
trace buffers reported zero overruns and drops. Raw console and complete
graph: `results/m2-busybox-slice-20261002/`; reproducible capture:
`experiments/m2-busybox-set/trace-slice.sh`.

This is the **complete ftrace-visible call tree for that one pipe write**,
in entry order (indentation is call depth). Inlined and uninstrumented calls
are outside ftrace's view. Status comes from the latest complete same-image
1,021-function run, `results/m2-busybox-percpu16-20261002/full-local/coverage.tsv`.
The reason column is that run's first preflight stop; a named callee is in
the extracted direct-call closure, and a blank class means the exact x86
form has no classified KOperation yet.

| Function | BPF / stock verifier | First blocker; closure function |
| --- | --- | --- |
| `ksys_write` | fail / not run | x86 per-CPU access needs typed pointer proof; `__mutex_unlock_slowpath` |
| ↳ `fdget_pos` | fail / not run | x86 per-CPU access needs typed pointer proof; `__mutex_lock` |
| ↳↳ `fdget` | fail / not run | x86 per-CPU access needs typed pointer proof; `__fget_files` |
| ↳ `vfs_write` | fail / not run | unmapped x86 form in `vfs_write` |
| ↳↳ `rw_verify_area` | **pass / pass** | — |
| ↳↳ `anon_pipe_write` | fail / not run | x86 per-CPU access needs typed pointer proof; `schedule` |
| ↳↳↳ `__alloc_frozen_pages_noprof` | fail / not run | atomic OR8 needs descriptor; `get_page_from_freelist` |
| ↳↳↳↳ `get_page_from_freelist` | fail / not run | atomic OR8 needs descriptor; self |
| ↳↳↳↳↳ `_raw_spin_trylock` | fail / not run | x86 per-CPU access needs typed pointer proof; self |
| ↳↳↳↳↳ `_raw_spin_unlock` | fail / not run | x86 per-CPU access needs typed pointer proof; self |
| ↳↳↳↳↳ `prep_new_page` | fail / not run | unmapped x86 form; `kernel_init_pages` |
| ↳↳↳ `__wake_up_common_lock` | fail / not run | unmapped x86 form; `_raw_spin_unlock_irqrestore` |
| ↳↳↳↳ `_raw_spin_lock_irqsave` | fail / not run | unmapped x86 form; self |
| ↳↳↳↳ `__wake_up_common` | fail / not run | unmapped inline assembly; self |
| ↳↳↳↳ `_raw_spin_unlock_irqrestore` | fail / not run | unmapped x86 form; self |
| ↳↳↳ `kill_fasync` | fail / not run | x86 per-CPU access needs typed pointer proof; self |

One of the 16 visible functions compiles and loads; the other 15 stop before
BPF emission. This is a dynamic call tree, so repeated uses of a function
appear once in the table. `vfs_write` calls `anon_pipe_write` through its
`file_operations` pointer; the graph supplies that edge. The `ksys_write`
root excludes an inlined syscall wrapper above it.

## Composed oracle status

The coordinator's 14-admission count corresponds to the earlier
`results/m2-busybox-constant-callbacks-20261002/full/coverage.tsv` run. The
latest complete matching-image run has **122/1,021 BPF objects and 17/1,021
stock-verifier admissions**. Those objects are standalone `syscall` load
probes: e.g. `rw_verify_area` has a `syscall` section named `f_probe_entry`,
while its copied source body is a BPF subprogram. The F loader opens each
object, loads it, reports admission, then closes it. It neither attaches the
program nor redirects the native kernel function. The existing L1 file-ops
route changes registered operations, not direct calls such as
`vfs_write → rw_verify_area`. Therefore no admitted source function was
executed in compiled form by the BusyBox run; **observed compiled-call share
is 0%**, and a replacement-versus-native output comparison has not occurred.
The native KVM command output matched the baseline, but that is not a
composed-replacement result.

For scale only, the earlier full function trace has 107,269 visible calls;
570 calls (0.53%) name the earlier 14 admitted functions, and 604 (0.56%)
name the latest 17. These are **potential** substitution counts from the
native trace, not measured compiled execution. A generic native-call route
with the function's real typed arguments is needed before the composed
oracle can run. Synthetic-entry verifier admission and arena isolation do
not establish live execution or function correctness.
