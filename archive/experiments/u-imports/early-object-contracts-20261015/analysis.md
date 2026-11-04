# Native argument requirements before read lowering

The shared rule is **advanced 1, admitted 0, lost 0** in the complete
**65-function scalar group**, with both walk regression controls retained.
`task_dump_owner` now stops on an **untrusted nullable field** at instruction33,
where it previously stopped on an untyped scalar. Its field lifetime still
needs proof. This is one removed scalar failure instance, not a repair of the
whole scalar class. [Groups](groups.csv), [verdicts](verdicts.csv),
[reproduction](screens.csv), [controls](controls.csv).

This lands V's previously withheld
[early requirement pass](../../../../experiments/v-verifier/NATIVE-CONTRACTS-BEFORE-READS-20261015.md)
under the coordinator's progress criterion. The C++ pass composes the existing
checked native argument contracts immediately after memory lowering, before
read outlining and loop captures hide source accesses establishing them.
Every real caller must satisfy the resulting prototype. It adds no trusted
field, non-null promise, reference, RCU lifetime or write authority. Later
type recovery still handles newly generated functions.

All **67 early modules reproduce V's measured candidates byte-for-byte** with
the new isolated product plugin. V's actual134 paired KVM loads remain the
execution evidence for that cohort: three bodies retain admission, both walks
remain rejected, no original executes. The existing source-instruction
comparison covers all67. No additional KVM run or admission is claimed from
reproduction. Only `task_dump_owner` is counted as advanced; a stronger input
requirement that merely exposes an unproved caller is not credited as a body
advance. V retains provenance and the walk producer obligations.

The complete **17-function U ownership group** is also checked in one new
paired scoped KVM run: **advanced0, admitted0, lost0; 0→0** in this frozen
recipe/image context. All34 ELF files and writer tables are equal across the
pair, and all34 measured files were recovered and hash-checked from retained
product bitcode. Fifteen pre-read modules are identical; `add_wait_queue` gains
one early requirement already recovered by later typing. The other module
change emits no new parameter description. The early pass therefore supplies
no new U body admission. These17 are not representative evidence that the
new global-storage class has been repaired.

This fresh diagnostic uses WK003254 extraction and plugins with the new type
plugin and driver, image **c74a822dde65**. It is a separate context from U's
preceding matching-image ownership result, which retained
`mlock_drain_local`. Five fresh roots stop before verification because
`init_task`'s retained initializer refers to unavailable native
`do_no_restart_syscall`. The frozen WK subprogram plugin also predates U's
landed CPU call boundary, so mlock retains its direct native argument stop.
These common baseline failures receive no candidate regression or admission
credit. They are directly relevant to the superseding real-global-storage
work. The previous1-admission result is not transferred to this diagnostic.

An attempted refresh of that common subprogram plugin was interrupted; its
retry found that WK had retired the borrowed compiler tree after finishing
its run. A later diagnostic guest contains partial refresh outputs and is
excluded from every count. The **first complete34-load pair**, its exact
objects, commands and receipts are retained under
`results/u-early-object-contracts-20261015/initial-old-subprogram-plugin/`.
No mixed or incomplete refresh is treated as a verified candidate.

Host checks pass **65 existing native-argument controls**, the same **65 with
the early pass**, and **20 frozen object-argument controls**, including source
body identity, qualifier/layout exclusions, repeated typing and packet
lowering. A concurrent live test added a context-contract assertion beyond
the frozen compiler and failed; it is retained separately, while the
matching frozen20-case suite passes. A concurrent compiler hunk initially
entered the private source copy and failed to build against the frozen
headers. Final source was reconstructed from **3506bca2c** plus only this
pass; all67 V modules then matched. Initial cache misses, missing inline-body
input, mixed source, and refresh failures remain raw.

Raw evidence is compressed in `results/u-early-object-contracts-20261015/`:
source/derived archives, original17 inputs and compiler commands, both
complete diagnostic guests, separate discarded refresh, exact67-module
reproduction and full host controls. V's original134 receipts remain in its
cited raw directory. No kernel change, new KOperation, verifier change,
budget increase, whole-image batch, target execution or runtime claim.
After source/evidence commit **b7db031ba** was pushed, all34 archived ELF and
writer tables and three source files matched. The sole owned build was
deleted (**275748193 bytes**); raw evidence remains. See [retirement](retirement.csv).

The coordinator's newer plan now supersedes ownership-first work: U's next
proof of concept covers5–10 functions using **real typed Linux globals**, then
the complete map-value/pointee-scalar/scalar class with V. Loop budgets follow
with an explicit exhaustion error/trap and real-workload exhaustion counts.
This pass does not implement either mechanism. `pcpu_next_md_free_region`
admits in V's earlier scoped read check; containing current WK status remains
separate. `pcpu_chunk_refresh_hint` last stopped on the native `pcpu_chunk`
pointee check35 and is not rechecked here.
