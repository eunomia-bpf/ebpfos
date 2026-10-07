# GS address operands and memcpy loops (2026-10-05)

The C++ MC lifter binds an inline-asm `i` constraint containing a constant
pointer as an address symbol. LLVM's `:a` modifier selects that symbol as a
memory address. The parsed MOV8/16/32/64rm must use exactly that symbol,
without a base/index or additional displacement, and the GS segment. The
original operand must resolve to a named per-CPU global; constant GEPs are
reapplied after `bpf_this_cpu_ptr`. A symbol is an MC parsing placeholder,
not pointer authority. The stock verifier still checks the actual global and
helper input. Other segments, ordinary globals and template-added offsets
remain unsupported. Existing indirect-memory MOV fixtures remain intact.

`copy_mm` then exposes a separate LLVM 18 backend failure. Its 64-byte-aligned
memcpy reaches an unsupported MC instruction. The upstream
[BPF memcpy expander](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/BPF/BPFInstrInfo.cpp)
accepts only alignments 1/2/4/8; larger values reach `llvm_unreachable`.
The compiler now requests at most eight-byte scalar access alignment. This
relaxes a compiler assumption, preserving the original copy and its length.

Copies exceeding the backend's 128-store expansion and dynamic copies beyond
the existing short-copy rule use LLVM's `expandMemCpyAsLoop`. They retain the
original byte count, volatility and non-overlap semantics. The existing loop
passes receive those explicit loops: a derivable bound uses stock numeric
iterators; unsupported state remains an admission failure. There is no native
memcpy import or shortened copy. Three unbounded tree-walk rejects still need
typed persistent pointer state.

New loop/address arithmetic is normalized with LLVM InstCombine before and
after iterator construction. Four compiler worklist iterations, with the
fixpoint check retained, avoid the observed late single-iteration compiler
failure in `copy_mm`. Verifier rules and budgets are unchanged.

## Verification

- Ten original/lifted native GS fixtures: **1,000,000 comparisons**, covering
  all four widths, the existing memory constraints, address immediates,
  `this_cpu_off` and a constant field offset. Unsupported provenance and
  additional template displacement remain in asm. LLVM verification and
  direct BPF emission pass.
- Five original/lifted memcpy fixtures: **50,000 comparisons**, checking
  complete memory, guard bytes, unchanged source, zero length, aligned short
  copies, large constants, variable lengths and tails. LLVM verification and
  direct BPF emission pass. Both current and frozen cohort plugins pass.
- **11,000 numeric-iterator regressions** and **12 large-bound native cases**
  pass after iterator normalization.

## Paired cohort

The baseline is P `3297336a`: the frozen R 5ed native recipe with **993 roots,
730 compiled / 13 admitted / 12 running without fallback**. Only the lifter
and loop normalization change. The current canonical cohort has different
source/runtime inputs; these paired results must not be projected onto it.

| Result | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 730 | 739 | +9 |
| Stock admitted | 13 | 13 | 0 |
| Running without fallback | 12 | 12 | 0 |
| Substituted / exercised | 13 / 13 | 13 / 13 | 0 / 0 |

All **739 emitted objects** are attempted in a full stock KVM load, then all
**13 admissions** are substituted/exercised together in one composed guest.
The run has **1,026 compiled calls / 17 existing sigaction fallbacks**, matching
stdout and first divergence **-1**. `sigaction_compat_abi` stays excluded from
running. Invocation totals vary between runs; their difference is not a
compiler gain. Both QEMU runs exit zero. No compiled or admitted functions
are lost. Every previous admission remains byte-identical and unchanged;
554 previous objects match bytes and 176 differ. Forty previous first load
outcomes change, without an admission change.

| Newly compiled root | First admission failure |
| --- | --- |
| _get_random_bytes | crng_make_state native permission |
| blake2s_update | scalar dereference |
| copy_mm | mm_cachep extern variable BTF |
| copy_sighand | sighand_cachep extern variable BTF |
| copy_string_kernel | page_offset_base extern variable BTF |
| perf_event_exit_task_context | bit_wait_table extern variable BTF |
| pgd_alloc | contig_page_data extern variable BTF |
| uart_write | readonly memory write |
| unshare_sighand | sighand_cachep extern variable BTF |

The matching native image SHA-256 is
`9a64073c50455026d8368705c0f8bd7652c2c3b62d93c3ca803075d427bcd876`;
source **5ed9fab6c**, LLVM **18.1.3**. No kernel change is needed.
Raw `results/p-x86-next-20261005.tar.gz` holds the compiler recipe, native
tests, initial failed/incomplete diagnostics, full cohort build, stock and
composed guests, reporter output and `comparison.json`. The initial prefix
and targeted fixpoint failures are diagnostics, not cohort measurements.
Previous evidence is `results/p-loop-large-20261005.tar.gz`. Completed own
outputs were removed; one kernel build is retained, with images/IR outside
results. No deleted Python generator is restored or called.

## Instruction residue

Plain instruction sites in the frozen round's codegen-failed source roots,
with MC identities from LLVM 18's X86 assembler:

| Unlifted opcode | Sites | Affected roots | Owner |
| --- | ---: | ---: | --- |
| CLI | 32 | 30 | Q: IRQ scopes |
| STI | 36 | 28 | Q: IRQ scopes |
| FNINIT | 1 | 1 | Q: architectural state |

Roots overlap. This table excludes section-wrapped/fixed-register conventions:
REP MOVS exception handling and runtime dcache shifts remain U's; native thunk
calls, segment/control reads and MSR exception handling keep their own
convention/permission blockers. The raw backend number 1536 is not relabelled
using X86's unrelated opcode namespace. No removed Python producer is used.
