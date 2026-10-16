# Check nullable templates consumed by lifted per-CPU instructions

**One NULL-use blocker removed; zero new admissions or links.** Scheduler
coverage remains212/827, with254 bindings active together: core85/331,
fair16/87, rt5/42, deadline15/76. [All files](files.csv).

Raw: `results/sch-percpu-null-20261016-01/`. Build two NULL-pass plugins from
one captured compiler/header tree, differing only in the lifted-template
consumer rule. Run both on all140 emitted scheduler objects from the preceding
core/all-file preparations. The new rule changes only do_task_dead: one
comparison, branch and existing terminal failure exit before a per-CPU update.
[Complete paired scan](class-scan.csv). Sixteen existing host controls pass,
including exact repeat stability; these are compiler diagnostics, not execution.
[Controls](controls.csv). The successful path preserves the original loaded
pointer, operation, payload, CPU-selection point and ordering. The decoder
checks actual descriptor/footprint identity; no pointer capability or source
permission is inferred. [Argument](../../../docs/idioms/per-cpu-pointers.md#checked-null-templates-at-lifted-instructions).

The current pre-change NULL pass also adds18 checks across16 objects compared
with their older retained products. Replay those16 and do_task_dead through
normal preparation with the new pass:17 emit, all17 owner tables equal their
earlier tables, all17 refuse normal native-entry-context loading.
[Owner tables](owner-tables.csv), [exact refusals](functions.csv).
Do_task_dead advances from a nullable bpf_this_cpu_ptr argument after39 processed
instructions to an opaque first argument of the checked trace callback after57.
The log shows CPU selection and the original counter store before that refusal.
This is progress through verification, not admission or source execution.
[Before/after stop](advanced.csv).

Three owned four-vCPU/2GB KVM arms run separate native Linux, positive activation
and forced workload failure. Both compiled arms retain and restore254, reject
the17 candidates and report zero controller/cold-link errors. All3,944 entry-byte
observations match. [Arms](arms.csv), [bytes](entry-bytes.csv). All32 positive
and32 forced complete workload blocks equal native's2; the239-byte forced tail
has no complete-block credit. [Workload](workload.csv). Individual hits,
return/state differentials and costs remain unmeasured. Existing2,048-subprogram
configuration and all verifier semantics/budgets remain unchanged.

RT's254-entry handoff remains intact. Compiler source, paired binaries and host
controls are archived in `compiler.zip`;17 exact inputs/emitted products are
in `inputs.zip`. The140 scan inputs remain in the prior two pushed preparation
archives. P/SC retain the callback argument/target/layout work; U/V retain the
other memory/reference failures. Completed per-file build subtrees were retired
after their prior report push; only current compiler work remains active.
