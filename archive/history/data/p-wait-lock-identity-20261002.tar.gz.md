# p-wait-lock-identity-20261002.tar.gz

Recorded 2026-10-10 from `results/p-wait-lock-identity-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 684,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tools/componentizer/plan/README.md](../../../tools/componentizer/plan/README.md):

> `contract.yaml` is schema `p-plan-1`. Each `objects.<name>` contains source,
> typed table slots, entry closure, inside/outside functions and structs, a
> before/after count, a `split`, callback entries, and granularity choices.
> Top-level `dynamic_key_match` counts measured E2 keys and executions whose
> full recorded identifiers match exact IR sites in this build, alongside
> unmatched and basename-ambiguous counts. `dynamic_key_audit.py` writes the
> per-key report and same-line field alternatives; it never moves a measured
> count to a different field offset.
> `external_entry_slots` resolves table targets defined in another in-Kbuild
> translation unit when the name has one external definition and its LLVM
> function signature matches the table source's declaration. Each records its
> source-unit direct-call/callback closure and remaining cross-unit calls. LLVM
> opaque-pointer signatures do not establish BTF or pointer-provenance agreement.
> For the four selected targets, `combined_cut` places the owner and these
> external source-unit closures in one graph. Direct calls to included
> functions have static unit-weight edges; other imported calls have unit-weight
> sink edges. Exact field edges add E2's matched dynamic count to one static
> site. `combined_cut.crossings` includes exact foreign private-state sites
> outside this closure. `cross_unit_entry_uncut` marks other candidate classes
> whose screen still uses only the owning translation unit.
> `unresolved_entry_slots` records targets with no unique matching definition.
> `boundary-summary.tsv` presents local and combined before/after counts. Before
> m [context excerpt ends]

Recorded command/input/tool observations:

- `p-wait-lock-identity-20261002/command.txt`: clang -Wp,-MMD,kernel/sched/.build_utility.o.d -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h
- `p-wait-lock-identity-20261002/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-wait-lock-identity-20261002/reordered.tsv`: rows=1
- `p-wait-lock-identity-20261002/reordered.tsv`: counts.status.unresolved=1
- `p-wait-lock-identity-20261002/reordered.tsv`: outcomes[0].status=unresolved
- `p-wait-lock-identity-20261002/handoff.tsv`: outcomes[0].status=same_operand_ordered_block
- `p-wait-lock-identity-20261002.tar.gz:artifact-counts`: regular_files=15
- `p-wait-lock-identity-20261002.tar.gz:artifact-counts`: member_bytes=5241304

The extract contains 112 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-wait-lock-identity-20261002.tar.gz.001.csv](p-wait-lock-identity-20261002.tar.gz.001.csv).
