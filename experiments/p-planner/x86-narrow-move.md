# Byte and word memory MOV lifting (2026-10-05)

The C++ lifter binds 8/16-bit `r`/`q` register operands and `i`, `ri` or `qi`
immediates, then parses the expanded instruction with LLVM's X86 MC parser.
`MOV8mr`, `MOV8mi`, `MOV16mr` and `MOV16mi` become LLVM stores. Promoted
byte/word constants use the encoded immediate at the instruction's width.
Tied outputs retain their input register value. GS destinations use the
existing helper 154 path; dynamic inputs must retain stock per-CPU BTF pointer
provenance. Writes remain volatile and aligned to one byte, with memory
clobber barriers preserved. No pointer cast or kernel/verifier change is added.

The exact `movb $1, %gs:$0` / `=*m,qi,...` and
`movw $1, %gs:$0` / `=*m,ri,...` rules are removed from the machine pass.
Their original forms remain native differential fixtures, including named
per-CPU globals. The machine pass runs first and leaves those calls to the
opcode lifter. Its 32/64-bit legacy rules remain for their separate migration.
Section directives still belong to U; IRQ/control instructions belong to Q.

## Verification and cohort method

Sixteen native fixtures cover the four opcodes: register/immediate stores,
negative and promoted high constants, constant register operands, tied returns,
field offsets, ordinary memory and named per-CPU globals. Guard bytes and
unaligned word destinations are checked. **1,600,000 random comparisons per
invocation** pass on current and frozen lifters and on machine-then-lifter
pipelines. LLVM verification and BPF emission pass. Helper adaptation for
userspace uses LLVM APIs; these host checks are diagnostics, not admission.
Existing MOV fixtures pass another 900,000 comparisons and six dynamic GS
fixtures pass 600,000. Unsupported segments, LOCK MOV, sections, distinct
memory bindings and incompatible tied widths stay excluded.

Baseline is P `c007f949`, paired with R's completed 994-root 6dff/cabd producer,
LLVM 18.1.3 and the actual matching native runtime image. The image SHA-256 is
`fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.
The LLVM API census compares old/new memory-MOV readiness in all source cuts:
31 sites across 29 roots, including dead or already-lowered forms. All 29
units are rebuilt through the frozen entry, publication, lowering and codegen
order; the two retired machine rules are the only other producer change.
Unchanged objects are reused verbatim. All emitted objects are attempted in
stock KVM, then every admission is loaded and bound together in another KVM.
The newer dd9f pin has no completed unified execution result; no paired gain
is projected onto it.

| Outcome | Before | After | Measured change |
| --- | ---: | ---: | ---: |
| Compiled | 764 | 764 | 0 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Clean running, observed | 17 | 16 | -1 coverage |

All previous stock verdicts are unchanged; there are no compile losses.
**763 of 764** prior objects are byte-identical. The changed
`__mark_inode_dirty` object has identical disassembled instructions and
relocations and remains rejected. All 19 admitted objects are byte-identical.
The unchanged `kernfs_active` is uncalled this round (32 calls previously);
`tracefs_d_revalidate` remains uncalled. The observed coverage decrease is
not attributed to this producer change. Clean running matches R's completed
baseline of 16, and there is no compiler-attributed running gain.

Composition binds all 19 admissions, exercises 17, and records 2,703 compiled
calls with the existing 17 `sigaction_compat_abi` fallbacks. BusyBox output
matches native control and first divergence is -1. Both four-vCPU / 3 GiB
KVM guests exit zero. The stock-only guest attempts all 764 objects; its zero
bound count is not reported as composed execution.

The byte store in `rcu_core` now lifts, but its three CLI and three STI
codegen stops remain. This landing unblocks **zero complete roots**. The
remaining tested root failures are fixed AX/RSP/CX conventions, FNINIT,
serial8250 stack usage and two entry ABI errors. None is hidden or bypassed.

## Examined opcode residue

These counts describe this step's source census and final codegen diagnostics,
not the whole-tree inventory. A diagnostic occurrence is an emitted asm error;
roots can appear in more than one row.

| Opcode | Examined source sites | Unlifted diagnostic occurrences | Affected rejected roots |
| --- | ---: | ---: | ---: |
| MOV8mr | 19 | 0 | 0 |
| MOV8mi | 10 | 0 | 0 |
| MOV16mr | 1 | 0 | 0 |
| MOV16mi | 1 | 0 | 0 |
| CLI | — | 8 | 4 |
| STI | — | 6 | 4 |
| FNINIT | — | 1 | 1 |

CLI/STI remain in `do_exit`, `invoke_rcu_core`, `rcu_core` and
`ret_from_fork`; FNINIT remains in `kernel_fpu_begin_mask`. These are Q's
architectural operations. `ret_from_fork` also retains a fixed AX error;
`switch_mm_irqs_off` and `vfs_readlink` retain RSP/CX errors. P's next loop
work still requires typed persistent-pointer state for unbounded tree walks.

The first diagnostic used the pre-resolution native-address index. It stopped
at a missing indirect-target address; the baseline's recorded effective
identity table was recovered before the final paired rebuild. The failed
attempt is retained. No removed generator is restored or called.

Raw output: `results/p-narrow-mov-20261005.tar.gz`. No image or large IR is
stored there. Current cohort objects remain compressed in the active P build
directory; completed guest/function outputs and the superseded object archive
are retired after measurement. One P kernel fixture build variant is retained.
