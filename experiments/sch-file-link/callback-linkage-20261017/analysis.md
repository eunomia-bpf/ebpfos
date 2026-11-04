# Static function addresses in joined scheduler functions

**Scheduler linked in place:240/827, unchanged.** Core93/331, fair27/87,
rt5/42, deadline17/76; [all23 file counts](files.csv). One generic linker rule
removes ten first stops, with **zero complete admissions and zero new links**.
RT has no new entry-ready arrival. The preceding343-function runtime set
remains [separate execution evidence](../../../archive/experiments/sch-file-link/cpu-offset-joins-20261017/entry-analysis.md).

Reading the saved WK221501 scheduler verdicts directly finds nine
`callback function not static` failures: fair_server_init, four rt.c roots,
three deadline.c roots and init_rootdomain. find_lowest_rq reaches the same
stop after SCH's earlier CPU rule. Larger prototype/storage groups retain
their P/U/V owners. Original nine-function verifier/libbpf logs and loader
receipts are under `results/sch-callback-linkage-20261017-15/saved-WK/`.
[Source and actual compiled-unit hashes](source-inputs.csv) distinguish the
original inputs from the prepared LLVM units joined here. An initial
cpu_util ABI inspection is diagnostic only; its shortened transport is not
assumed to match the original native registers.

Individual compilation makes each root global for independent checking.
When that root becomes another entry's address target, stock
`BPF_PSEUDO_FUNC` requires `BTF_FUNC_STATIC`. The C++ linker now internalizes
**defined non-entry BPF functions with actual address uses**; the existing
finalizer gives their BTF the same locality. Explicit entries, manifest-declared exports, direct-only callees and
native-target compilations keep their interfaces. Retention-only
and casted direct calls do not trigger it. Actual caller/callback contexts
still check the original bodies; linkage adds no target-set, trust, lifetime,
code-pointer storage or callback-argument contract.

Rule version `13f7ef044` has two real4-CPU/4GiB KVM boots loading twenty
complete paired graphs, with twenty
actual attempts and no retries. All ten baselines reproduce the linkage
failure; all ten corrected graphs advance:

| Next failure | Roots | Owners |
|---|---:|---|
| Code-pointer store: stored value is not a BTF pointer | 9 | SC/U/V |
| Callee FUNC_PROTO argument has no fixed data size | 1 | SC/P/V |

The stores target fair-server, balance-callback or irq-work function fields;
the argument is rt_task_fits_capacity passed to cpupri_find_fitness. A
PTR_TO_FUNC is not a BTF data pointer. Both checks retain their refusals.
[Paired verdicts/instructions](functions.csv), [next classes](next-classes.csv),
[actual receipts](loader-receipts.csv). All inside scheduler bodies remain
compiled: zero missing providers in [twenty emitted graphs](preparation.csv).
Rejected programs are not executed.

All284 definition occurrences retain identical executable LLVM instructions
(excluding debug instructions/metadata numbering); all ten field-authority
tables are byte-identical. [Preservation](preservation.csv), [address targets](static-targets.csv).
Seven new controls check exports, direct/address uses, native targets,
self-addresses, ELF linkage and repeat stability. Seven existing data-alias
controls and four bounded host return comparisons also pass.
[Controls](controls.csv), [existing controls](legacy-controls.csv). These are
compiler diagnostics, not scheduler differentials or semantic proofs.

Review caught an omitted manifest-export guard: the retained failing control
shows a declared export incorrectly becoming internal. The correction uses
the existing manifest export owners, with no new refusal. All eleven
[expanded compiler controls](manifest-controls.csv) pass, including empty
export lists and exports belonging to another component. **This correction
has no KVM result.** Two host reproduction attempts stop on a differing
fair_server_init ELF; [actual mismatching hashes](manifest-object-recheck.csv).
The first omits EBPFOS_TYPE_BTF; restoring that input still does not reproduce
the tested bytes. The difference remains undiagnosed. The earlier ten-root
KVM verdicts are evidence for the original rule, not this failed replay.
Raw failed controls, replay objects, commands and both source/binary versions
are retained. U takes over reproduction and any subsequent KVM admission.

Both linkers use the same frozen current C++/header tree except this rule;
companion tools are frozen SCH14 binaries, not a latest-main full compiler
claim. [Tool hashes](tools.csv). Actual image Linux7.1.8 build6, LLVM18.1.3/BPFv4:
vmlinux SHA256`77147199900a2fd1f139f490406ee554faa4e99f512a7d06b140c6dc843441bd`,
boot SHA256`aeda2428a840a13c3a661bbb34bcd439255c63a45771f7aba73cd34dd72f8ced`.
Approved typed-store/global-argument checks, instruction/state budgets and
the historical2048-subprogram ceiling remain unchanged (upstream256).
This admission image has no RT entry substrate. No timing or function hits
are measured; no whole-image batch or kernel change is made.

Raw inputs, paired source/header trees, tools, full graphs/field tables,
commands, controls and actual KVM output are retained under
`results/sch-callback-linkage-20261017-15/`; [counts](counts.csv).
After handoff commit `58c985cea` was pushed, both archives passed another
full CRC/hash readback and all3370 owned files matched archived bytes.
The one build directory is removed; [retirement counters](retirement.csv) use
lstat file blocks, not net filesystem reclamation. All343 earlier runtime
source/object/authority triples remain. Raw KVM/replay evidence and borrowed
images/builds remain untouched. Remaining SCH builds:0. U takes over;
SCH is stopped under the five-lane limit.
