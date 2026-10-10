# p-wait-lock-identity-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-wait-lock-identity-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 684,032 bytes.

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
> means shared-field sites plus private sites outside the entry closure plus
> external calls. After means field sites cut by the solver plus private sites
> outside the closure plus retained imports. Both are site counts, not runtime
> call counts. The combined cut's `weighted_cut_cost` includes its optimizable
> field, direct-call and import edges; fixed foreign private sites are counted
> in crossings but do not change the cut objective.
> `inlined_helper` counts local call sites retained inside the cut; it is
> separate from the crossing total.
> The replacement unit is a class or module; entry closures are verification
> units; publication is one atomic package. Tables whose entry closures each
> write one owned struct at at least four exact IR sites are merge candidates.
> Actual verifier-limit splitting requires a real verifier log. `crossings` lists exact field sites and cut
> calls; `imports` lists external call sites. Each has `classification`:
> `handle_call`, `L1_service`, or `unmapped_import`. `inlined_helpers` lists local
> call sites kept inside. Both the local plan and `combined_cut` define
> `transaction_families` for every `handle_call` in their `crossings` and
> `imports`; the sum of family `sites` equals the handle split. Field families
> list observed fields and directions. Imported-function families use
> `import_<callee>`, empty fields/directions, and list candidate providers.
> The `handle_call` name is a proposed API name, not a typed runtime signature
> or atomicity proof. Consumers Z, M1, and M2 must
> resolve unmapped imports and validate transaction invariants before compiling
> or admitting a compat component. Arena compat safety is isolation, not
> verification.
> Each exact field crossing in both cuts retains E2's `scope_candidate` and
> `memory_ssa` label, including private-state sites outside the entry closure.
> A scope candidate records an acquire/release dominance pattern; it does not
> establish lock object identity, a held lock on every path, or pointer
> lifetime. Imported calls have no field-site MemorySSA label.
> Exact field crossings also carry E2's `mustlock` result as
> `must_lock_candidate_paths`, `must_lock_unknown_kinds`, and
> `must_lock_records`. Empty candidate lists mean no named path; the latter two
> fields appear only for unresolved operands or a record count other than one.
> The planner intersects multiple records with the same
> source site and excludes `kind:unknown` f [context excerpt ends]

From [docs/history/retired-experiments/p-planner/effect-classification/wait-lock-identity.md](../../../docs/history/retired-experiments/p-planner/effect-classification/wait-lock-identity.md):

> Raw re-emitted IR, saved compiler command, source hashes, DWARF layout,
> positive report, and negative fixtures are under
> `results/p-wait-lock-identity-20261002/`.

Recorded command/input/tool observations:

- `p-wait-lock-identity-20261002/command.txt`: clang -Wp,-MMD,kernel/sched/.build_utility.o.d -nostdinc -I/workspaces/repository/kernel/arch/x86/include -I./arch/x86/include/generated -I/workspaces/repository/kernel/include -I./include -I/workspaces/repository/kernel/arch/x86/include/uapi -I./arch/x86/include/generated/uapi -I/workspaces/repository/kernel/include/uapi -I./include/generated/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -include /workspaces/repository/kernel/include/linux/compiler_types.h -D__KERNEL__ --target=x86_64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument -fmacro-prefix-map=/workspaces/repository/kernel/= -Werror -fshort-wchar -funsigned-char -fno-common -fno-PIE -fno-strict-aliasing -std=gnu11 -fms-extensions -Wno-gnu -Wno-microsoft-anon-tag -mno-sse -mno-mmx -mno-sse2 -mno-3dnow -mno-avx -mno-sse4a -fcf-protection=branch -fno-jump-tables -m64 -falign-loops=1 -mno-80387 -mno-fp-ret-in-387 -mstack-alignment=8 -mskip-rax-setup -march=x86-64 -mtune=generic -mno-red-zone -mcmodel=kernel -mstack-protector-guard-reg=gs -mstack-protector-guard-symbol=__ref_stack_chk_guard -Wno-sign-compare -fno-asynchronous-unwind-tables -mretpoline-external-thunk -mindirect-branch-cs-prefix -mfunction-return=thunk-extern -fpatchable-function-entry=16,16 -fno-delete-null-pointer-checks -O2 -fstack-protector-strong -fomit-frame-pointer -ftrivial-auto-var-init=zero -fno-stack-clash-protection -falign-functions=16 -fstrict-flex-arrays=3 -fno-strict-overflow -fno-stack-check -fno-builtin-wcslen -Wall -Wextra -Wundef -Werror=implicit-function-declaration -Werror=implicit-int -We
- `p-wait-lock-identity-20261002/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-wait-lock-identity-20261002/reordered.tsv`: counts.status.unresolved=1
- `p-wait-lock-identity-20261002/reordered.tsv`: outcomes[0].status=unresolved
- `p-wait-lock-identity-20261002/mismatched.tsv`: counts.status.unresolved=1
- `p-wait-lock-identity-20261002/mismatched.tsv`: outcomes[0].status=unresolved
- `p-wait-lock-identity-20261002/handoff.tsv`: counts.status.same_operand_ordered_block=1
- `p-wait-lock-identity-20261002/handoff.tsv`: outcomes[0].status=same_operand_ordered_block

The extract contains 99 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-wait-lock-identity-20261002.tar.gz.key-001.csv](p-wait-lock-identity-20261002.tar.gz.key-001.csv).
