# Typed callers after literal native binding

The complete **11-function lock-binding group gains two own bodies and two
complete KVM loads**: `futex_exec_release` and `futex_exit_release`. Both arms
apply U's literal-name rule; the candidate also uses V's generic typed task
caller. This is combined evidence for the two already committed compiler
rules, not a new per-function lowering or a WK closure gain.
[Every paired verdict, four invalid callers and 2,048 execution records](data.csv)
are extracted from `results/u-bound-native-callers-20261014/`.

The caller obtains the actual current task through stock helper158. The original
global function's emitted contract and complete native layout govern selection,
and the verifier checks that call. A byte map supplies no typed task capability.
Every original Linux body and real compiled callee is retained and compared with
`llvm-diff`; all eleven source write-authority tables are identical across arms.
Native names, IDs, prototypes and source instructions are unchanged between
arms. NULL and scalar7 callers of both originals reject at load and never run.
There is no kernel, budget, native entry, KOperation or production annotation
change in this step. **Manual annotations added: 0; production total: 1.**

The other nine roots still stop: four untyped callers (`uprobe_clear_state`,
`free_bprm`, `pipe_unlock`, `ps2_command`), two mutex-pointee restrictions,
one callee memory-authority mismatch, one misaligned atomic access and one
scalar access. The CSV and named logs retain each failure.

## Original exec-cleanup execution

The admitted generated caller and unchanged `futex_exec_release` execute on a
live current task in a dedicated KVM guest. A separate native Linux guest calls
the original function through a test-only ioctl module; it registers no kfunc
and changes no product code. Each single-threaded case registers a userspace
robust list with an empty list, an owned futex, a different-owner futex, or a
pending owned operation. Waiter bits vary, with no actual waiters or PI locks.
All **2,048** complete records match: relative owner identity, waiter/death bits,
the adjacent guard word, cleared robust-list pointer and ABI length. Relative
owner records normalize the two guests' process IDs; the original syscall and
function operate on their actual IDs. Repeated completion also exercises the
balanced exit mutex and restoration to the live task state.

This is bounded same-task exec-cleanup coverage. It covers neither contended
PI cleanup nor BusyBox replacement execution or actual Linux caller closures.
`futex_exit_release`, which leaves the task in the dead state, is load-only.

Initial preparation used source units without their real compiled callees and
stopped at an unresolved extern. Final preparation restores the complete saved
load units, removes only the old diagnostic entry/storage and regenerates that
caller. Those failed receipts remain under `scope-*`; the complete pair is
`complete-*`. Two execution loads also rejected for missing field authority:
the executor initially linked stock libbpf, which did not transmit L1's options.
Changing just the reader objects did not repair it. The final executor uses
the frozen WK readers and matching L1 archive, with the exact same BPF object
and authority table. Failed attempts remain `execution-bpf-*` and
`execution-bpf-final-*`; final records are `execution-bpf-matching-library-*`.

## Current frontier

WK's newer [144219Z run](../../../archive/history/wk-runs/wk-busybox-open-scope-20261014T144219Z-result/analysis.md)
has 79/1,012 closures and 52 U failures. Its largest U group is now **20 ownership
failures**, adding `has_pid_permissions` to the previous 19, with no U admission
losses. The source argument, field/CPU reload and callback lifetime obligations
remain open. This combined pair is based on125904Z's matching recipes/image;
the newer WK compiler predates both rules, so it cannot accept this step.
The next containing WK measurement is pending.

`pcpu_next_md_free_region` still rejects **scalar memory access**;
`pcpu_chunk_refresh_hint` still rejects a **native pointee that is not scalar
or a scalar-only structure**. Both are V causes in the current WK result.
Neither allocator is newly admitted here.

## Reproduction

`restore.py` reads eleven selected final units from WK's retained compressed
cache; `strip_entry.cpp` preserves every original body while removing the
measurement entry. `prepare.py` uses frozen baseline/typed drivers and U's final
name plugin, checks bodies/authority and emits paired objects. `scope.py`
checks the group in one four-CPU/4096MiB guest; `negative.py` supplies four
load-only controls. `differential.py` builds the executors/module and launches
separate four-CPU/1024MiB guests. `report.py` checks all completion markers and
records. Raw derived units/objects are compressed in `derived-products.tar.gz`;
compiler commands, identity hashes, serial logs and output archives remain
under the cited raw directory. Canonical IR, BTF and images are referenced in
place. Matching L1 image `c64c4b98d385`, checker `215e4ffe8`; native image
`af0d0727a7a3`.
