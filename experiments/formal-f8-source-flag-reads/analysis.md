# RFLAGS reads preserve context and retain output writes

Question: can source RFLAGS reads preserve the current IRQ state without
supplying IRQ protection, while retaining their actual output writes?

The baseline leaves a plain flags read unresolved. Its source CFG also
omits an assembly output store to a record field. The focused controls
reproduce both defects in `before.log` and `outputs-before.log`.

Setup: [config.json](config.json) identifies the existing Clang/LLVM 18 source
plugin, summary tool, IR lifter and Linux 7.1.8 KVM image. Source fixtures
contain flags-read leaves, typed Native lock effects, a global lock shared
with a hardware IRQ entry, source sleep/assertion duties and task bindings.
They include direct field outputs, read/write outputs, unsupported output
shapes and a still-unproved conditional restoration. Native effects remain
trust premises. Baseline/final facts, source, LLVM and the guest checker
remain in the recorded input directory.

The existing MC lifter now shares its decoded PUSHF64/POP-register recognition
with the source reader. The IR path still requires the existing instruction
recipe and output constraints. The source path recognizes the volatile
x86-64 register-output form with the actual integer width and permitted
clobbers. The decoder excludes extra instructions and data. It derives that
the flags read leaves IRQ state unchanged; it supplies neither disable nor
an IRQ-save token. Original assembly and executable source remain intact.

GNU assembly outputs now contribute ordinary typed source store events.
Read/write outputs also contribute a read at the assembly point. This uses
the same source-address, memory-access and field-user paths as ordinary C
assignments, including outputs from otherwise unresolved assembly. The
output's scalar value remains unknown. Pointer outputs still leave resource
obligations, and assembly-containing memory protocols remain incomplete;
recognizing the context effect does not establish a memory or lifetime proof.

| Focused check | Result |
| --- | --- |
| Baseline plain flags read | Unresolved; gap reproduced |
| Baseline output to a record field | Source store missing; gap reproduced |
| Plain flags read and field output | Context-preserving certificates accepted |
| Sleep after a flags read with IRQs enabled | Accepted |
| Sleep after a flags read with IRQs disabled | Rejected: sleep in atomic context |
| Enabled-state assertion after reading disabled flags | Rejected: interrupts must be enabled |
| IRQ-shared lock after a flags read with IRQs enabled | Rejected: IRQ-shared lock requires disabled interrupts |
| Read within an actual disable/protected-lock/enable sequence | Accepted |
| Output field writes and read/write operand reads | Retained as memory and source-user facts |
| Pointer/narrow output, extra instruction or data byte | Unresolved; no certificate |
| Configured non-x86-64 source target | No x86 flags-read effect inferred |
| Conditional restore from saved scalar flags | Still rejected: return obligations differ |
| Ordinary and observed executable LLVM | Unchanged |
| Existing source/context, blocking, alias and IRQ-transition controls | Pass |
| Actual IR IRQ-region test entry | Pass, including the data-byte exclusion |
| Existing Lean context/resource targets | Check successfully |
| Generated certificates in real KVM | Pass |

[Results](results.csv) links the final focused checks. KVM executes the
unchanged C metadata checker, with both valid and rejected generated
contracts; source functions, BPF bodies and privileged IRQ instructions do
not execute in that guest test.

The preceding [source-IRQ report](../formal-f8-source-irq/analysis.md) incorrectly
called a direct invocation of `test_asm_irq_regions.py` an executed test.
That file defines `main()` for the compiler test runner and does not call it
when run directly. The earlier raw log is empty; its table, CSV and config
now record that correction. This run explicitly invokes the actual main
entry and records `IRQ_REGIONS_PASS`. Existing unit/KVM evidence is unaffected.
A separate earlier hidden-byte diagnostic did not reproduce a lost-byte IR
lowering, and is not claimed as an old IR defect.

Limits: this is source context derivation and metadata execution evidence.
The source/MC mapping, faithful CFG/call/resource facts, Native effects and
code-generation correspondence remain premises. Temporary machine stack
behavior is outside this context model. The scalar value of RFLAGS is not
yet related to later conditions or restore helpers. The conditional-restore
control therefore retains both source branches and cannot establish one
return IRQ state, even when the original sequence is valid. No saved-state
ownership, reference lifetime, complete F8 or whole-image admission claim
follows. The existing Lean targets build without a new correspondence theorem.
No verifier, kernel, runtime checker, tier or ordinary call path changes.
MEASURE owns program-context parity and coverage; the coordinator owns the
full suite.

Conclusion: RFLAGS reads now preserve the recorded context without granting
IRQ protection, and assembly outputs retain their memory duties. Saved-flag
value flow and conditional restoration remain the next source-analysis gap.
