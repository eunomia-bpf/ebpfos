# Dynamic per-CPU MOV operands (2026-10-05)

The C++ instruction lifter now accepts dynamic pointer operands for GS memory
MOV stores. Constraint binding and LLVM's X86 MC parser still determine the
instruction, width, source and destination. The existing GS address lowering
uses stock helper 154 (`bpf_this_cpu_ptr`) and reapplies field offsets. Its
input must pass the verifier's per-CPU BTF pointer check. No pointer cast,
new kernel service, template rule or verifier change is introduced. Writes
retain their existing volatile semantics and memory-clobber barriers.

This targets the `ignore_task_cpu` helper visible in 18 import-cut source
units, rather than ranking its two templates by whole-tree site frequency.
The LLVM API census finds 18 `MOV32mi` and 18 `MOV32mr` sites. This census
covers the completed R cohort; it is not a whole-tree inventory.

## Differential checks

Six fixtures compile the original x86 template and the lifted LLVM IR to
native objects and compare random inputs: 32/64-bit register and immediate
stores, a field offset, and a tied register return. Each invocation passes
**600,000 comparisons**, including surrounding bytes, with four different
GS bases. Both current source and the frozen R compiler pass. A C++ LLVM
fixture checks the actual helper inputs and volatile stores before adapting
the helper for userspace execution. LLVM verification and BPF emission pass.
These host tests are diagnostics, not guest admission evidence.

The existing nine memory-MOV fixtures pass **900,000 comparisons**. Their
negative segment fixture now uses FS, which remains unsupported; dynamic GS
is covered by the new positive fixtures. LOCK MOV, section-bearing calls,
distinct memory bindings and incompatible tied-output widths remain excluded.
The new test is wired into the aggregate differential runner.

## Paired cohort method

Baseline: completed R `results/r-unified-6dff-20261005`, 994 executed roots,
LLVM 18.1.3, source `6dffecb30`. The same native image and frozen C++ recipe
are used. Only the dynamic-operand argument in the memory-MOV lowering
changes. All 18 eligible source units are rebuilt through the actual cut,
entry, publish, lowering and codegen order. The 751 previous objects are
retained verbatim and all emitted objects are attempted in the stock guest.
Every admitted object is then loaded and bound together in a second guest.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 751 | 764 | +13 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Clean running, observed | 16 | 17 | +1 coverage |

All **751** previous objects are byte-identical and all previous stock
verdicts are unchanged. There are no compiled losses. The extra exercised
provider is the already-admitted `kernfs_active` (32 calls, no fallback).
None of the 13 new objects is admitted, so no running-provider gain is
attributed to the compiler change. `tracefs_d_revalidate` remains uncalled;
the existing 17 `sigaction_compat_abi` fallbacks exclude that provider from
the clean-running count.

The composed guest loads and binds all 19 admissions, exercises 18, and
records 3,595 compiled calls. BusyBox output matches native control, first
divergence is -1, and both four-vCPU / 3 GiB KVM guests exit zero. The image
SHA-256 is `fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.

Newly compiled roots: `__flush_smp_call_function_queue`, `__mark_inode_dirty`,
`__split_vma`, `call_timer_fn`, `direct_file_splice_eof`, `dup_mmap`,
`handle_edge_irq`, `i_callback`, `new_slab`, `path_openat`, `put_fs_context`,
`sync_lazytime`, and `task_work_run`.

Eleven stop at **too many different kernel function calls**, the stock
descriptor-count rejection. `__flush_smp_call_function_queue` stops at
unsupported `_printk` varargs; `handle_edge_irq` lacks extern BTF. These
objects are not executed. The descriptor-count class needs fewer reachable
native imports, not a larger verifier limit; this is an imports/dispatch
handoff. Exact per-root output is in `comparison.json` and the guest logs.

The first composed setup attempt lacked entry reports because R archived its
completed raw directory concurrently. The recorded reports were recovered
from R's archive and composition rerun successfully. The failed setup log is
retained. No reports or providers were synthesized to bypass the producer.

## Residue

The rebuilt `rcu_core` unit retains a byte GS store in `ignore_task_cpu.8189`:
LLVM MC identifies **MOV8mr** for its constraint-bound instruction. The
remaining `serial8250_tx_chars` stop is the BPF stack limit;
`vfs_readlink` retains a user-access CX constraint. `finish_task_switch` and
`pick_link` still fail entry generation. None of these failures is hidden.

| Opcode | Unlifted sites | Affected roots | Scope |
| --- | ---: | ---: | --- |
| MOV32mi / MOV32mr, dynamic GS | 0 / 0 | 0 | All 18 eligible source units |
| MOV8mr, dynamic GS | 1 | 1 (`rcu_core`) | Diagnosed rebuilt residue; next P form |

Section-wrapped shifts, user-access exception conventions and architectural
IRQ/control instructions retain U/Q ownership. This table reports the forms
examined in this step, not the complete whole-tree inventory.

An initial probe of `copy_mm` used an older comparison compiler that lacked
the already-landed memory-loop rule. R's completed newer build already emits
that root. The redundant memory-pass refactor was reverted; no extra pass or
old Python generator was added. Its captured diagnosis and the older
18-root rebuild are retained as diagnostics, not a second cohort measurement.

Raw output: `results/p-instruction-20261005.tar.gz`. No image or large IR is
stored in the raw archive. Current objects are kept compressed under the
active P build directory after verification; older P build outputs are retired.
