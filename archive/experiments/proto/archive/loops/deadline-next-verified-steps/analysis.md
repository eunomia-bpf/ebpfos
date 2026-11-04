# Nested successor steps retain scheduler selection

`results/proto-deadline-next-20261013-02/` contains the frozen C++ transform,
controller, checked reader, unchanged shared cut, derived units/objects,
commands and compressed serial/guest reports. Separate four-vCPU, 1-GiB KVM
guests complete with return code zero and no host reclamation. Native runs
300 original source calls and 300 observed calls. Both match the independent
in-order model. Compiled one-/sixteen-call forms each match all 300 results,
17,134 reads and complete input images; all error columns are zero.
[Measurements](measurements.csv) and [cases](cases.csv) retain the counts.

WK `wk-20261013T084455Z` rejects the original at instruction 49. Its recorded
graph reaches 15,416 callers, including 12,944 compiled originals; its BusyBox
table lists 838 overlapping paths. The prototype's unsplit diagnostic instead
rejects at instruction 45 after 53 processed instructions. These forms have
different entry/read interfaces; their instruction numbers do not establish a
compiler delta. The split primitive verifies independently after 333 processed
instructions, its group after 396; named checked readers also admit. Limits
remain 1,000,000. The diagnostic map is 203,488 bytes, mostly private tasks and
read histories; the continuation itself is 168 bytes, with fifteen unchanged
full-width spill slots. [Priority](priority.csv) distinguishes original and
prototype scope.

The source already contains three loops. The outer backedge follows a failed
`on_cpu` test and completed successor selection. The two inner backedges
continue down a left child or up a parent after masking the packed parent tag.
The shared transformation stores predecessor PHI values before returning
pending, preserves the already captured runqueue and current node, and resumes
at the selected loop header. [Boundaries](boundaries.csv) records 2,882/644/1,030
executed outer/left/parent continuations. No pending prefix publishes a result.
Every source read prefix and unchanged input image match native before another
entry executes. Finished and invalid-phase calls change nothing.

A selected task still performs two volatile reads from task offsets 20 and
104 in this configured original, even though its WARN diagnostics were compiled
out. The original and observed native bodies retain those effects. All 200
found cases preserve both reads; all 100 absent cases perform neither. The
native trace parser checks this ordering independently of the LLVM cut.
Complete all-black trees have valid balance; chains, spare parent tags,
inconsistent root/cache pairs and marked-empty nodes remain diagnostics.
No concurrent live scheduler execution is inferred. [Coverage](coverage.csv).

The first object build, `results/proto-deadline-next-20261013-01/`, fails before
any guest: the selected module retains unrelated translation-unit assembly,
including native return thunks. LLVM BPF reports `invalid register/token name`
and cannot write a native NOP sequence. The selected function itself has no
assembly or external callee. Clearing only that unused module assembly repairs
preparation; the source function's instructions and reads are unchanged. This
is extraction repair, not an assembly lowering. The preflight checks complete
source layouts before reducing metadata; an initial `strip-debug` pass spelling
was corrected to LLVM 18's `--strip-debug` option. [Attempts](attempts.csv).

The published runner repeats only that selected extraction, or consumes its
retained compressed leaf. A fresh host extraction/reduction check under
`results/proto-deadline-next-20261013-reproduce/` reproduces all three forms' instruction bytes in `.text` and `tc`
exactly; it supplies no new KVM result. Its first full-object equality assertion
fails because BTF debug paths identify different reader build directories.
[Reproduction](reproduction.csv) keeps that difference, including BTF and line
metadata, instead of treating object identity as a requirement. The source-layout reduction removes
unused module text and declarations, without touching any source instruction.

The original body still needs live object authority, locking and same-context
compiled re-entry. This prototype adds no original admission, native-set entry,
KOperation, product rule or full batch. The already published
[core and RT handoff](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/handoff.md) retains the other
core-family results and the 8/32/128-entry timing answer without repetition.
