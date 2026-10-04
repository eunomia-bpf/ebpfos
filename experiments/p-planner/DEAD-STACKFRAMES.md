# Redundant stack-frame cleanup (2026-10-04)

The pinned cut-mode verifier rejected 12 compiled BusyBox roots before
analysis with `R11 is invalid`. The BPF ISA has registers R0–R10. In the
`set_pte_range` unit, LLVM's post-inline IR retained `llvm.stacksave` and
`llvm.stackrestore` even though every remaining alloca was fixed size in the
entry block. LLVM BPF codegen emitted R11 moves for that pair. The same
invalid register appeared in the other 11 objects.

The new `p-dead-stackframes` pass runs after normal O2 entry optimization.
For a function with no dynamic alloca, it erases a stack save only when all
its uses are matching stack restores. It leaves dynamic allocations and
escaped saved values intact. It acts on LLVM IR before BPF codegen; verifier
limits and pointer rules are unchanged. A native original-versus-cleaned
fixture matched on 100,000 seeded inputs, negative fixtures retained their
stack operations, and the cleaned static fixture emitted BPF ELF. The
matching-image `set_pte_range` object no longer uses R11. In a real KVM load
it reaches the next stock-verifier failure: `folio_add_new_anon_rmap` is not
an allowed kfunc. Raw diagnosis and targeted guest output:
`results/p-asm-lifter-20261004/r11-diagnostic/`.

The complete pinned 1,031-root cut run uses the same `b691a797` passes,
matching Linux `f696333e3` image, source P table and U splitter as the
855-compiled/140-admitted control. Only the post-O2 stack cleanup is enabled.
Raw output: `results/p-asm-lifter-20261004/dead-stackframes/canonical-cut/`.

| Measure | Control | Candidate | Change attributable to this pass |
| --- | ---: | ---: | ---: |
| BPF compiled | 855 | 857 | 0; two unrelated objects compiled |
| Stock verifier admitted | 140 | 140 | 0 |
| Composed BusyBox providers | 25 latest separate route | not rerun | 0 new admitted providers |

The candidate's two extra BPF objects, `do_mmap` and `d_set_mounted`, do not
contain the removed stack pair; both also compiled in an earlier trial without
this pass. All 12 baseline R11 objects now contain no R11 instructions and
advance to pointer or native-import failures. The first 500 selected roots
compile exactly as in the control (371 objects). All nine candidate KVM guest
logs have `F_GUEST_END`. The 94 cut-mode own-body x86 blockers are unchanged.
The separate composed-route result remains 25 providers, 21 exercised; this
pass produced no newly admitted provider and composition was not rerun.

The first-failure category distribution differs substantially between the
control and candidate despite identical admissions: 110 of the control's
`libbpf_open_failed` rows reach later load errors in the candidate. The
candidate used the local static libbpf build, so those shifts are not
attributed to the IR pass. The paired compiled/admitted counts and the 12 R11
object comparisons are the supported result of this step.
