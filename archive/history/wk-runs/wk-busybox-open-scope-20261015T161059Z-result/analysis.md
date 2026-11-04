# Scoped open BusyBox boundary

**21/1,012 (2.08%) admitted with closure**; 760 compiled and 83 own-body admitted. The 810-function target gap is 789. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261015T161059Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261015T161059Z/kvm/`. Missing own-body admission by owner: V 575; SC 164; P 118; U 72. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 149 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 119 |
| own body | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 114 |
| own body | unresolved_symbol: unresolved extern or call binding | 105 |
| own body | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 102 |
| own body | ownership: # must be referenced or trusted | 57 |
| own body | component_link: component unit source type mismatch: <symbol> | 45 |
| own body | inline assembly: inline asm | 0 |
| own body | codegen: unimplemented opcode | 0 |
| own body | dependency not compiled | 0 |
| closure only | callee closure not complete | 62 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 0 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 691 complete KVM triplets replay the named evidence; 691 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 691 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261015T161059Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `f7ca39fc6ff2a9c43afedd4bf68a58022129d06f`; the metadata-only inventory reader is `b7b9b773d5067269460971e575788bc2819522fca4be86432434a9b6ffaf5118`. Actual image `9e5b95be82c80dc6bbd92436404b936df0c78ce7fd054931af6f018d678516ad`, BTF `3dd723a0fc83bb5561ceb1c4a461208c296ef89c0e4875da2f19198752d0a426`, and native definition `fa0f3fc8a6a151ec552ca74ff5079a635c79690f98ca40c3c75cc0ade8d53eca` are recorded in `results/wk-busybox-open-scope-20261015T161059Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261015T161059Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261015T142842Z/result.json.gz`: compiled 823→760 (11 gained/74 lost, net -63); own_body_admitted 109→83 (24 gained/50 lost, net -26); closure_complete 23→21 (3 gained/5 lost, net -2). Recorded identities determine which compiler, image/BTF and native definition inputs changed; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.

[Every first stop](first-stop-functions.csv), [phase-advance classes](first-stop-classes.csv) and [transition totals](first-stop-counts.csv) compare all named roots, including instruction positions and failing subprogram attribution. Newly admitted: 24; advanced to a later check phase without admission: 122 (unresolved_symbol: unresolved extern or call binding=92, btf_prototype: arg## fixed memory cannot erase typed write authority=13, types: unmaterialized native function address=10, other: # type=untrusted_ptr_or_null_ expected=ptr_, trusted_ptr_, rcu_ptr_=4, btf_prototype: Caller passes invalid args into func## ('<symbol>')=2, codegen: unsupported argument ABI=1); earlier-phase/admission regressions: 237. Changed classes or instruction positions within a phase have unestablished direction because compiler/image inputs changed; a larger instruction number alone proves no progress. This diagnostic changes no admission flag.

[Scheduler subset gains/losses](scheduler-admission-kinds.csv): trace-forwarding wrappers 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 4 gained/14 lost. Membership comes from the source module manifest; functions outside kernel/sched are excluded even if their names resemble wrappers. Closure changes remain separate, and admission adds no real-entry credit.

[All original145 regression names, commit evidence and current stops](busybox-145.md) remain separate from the full-cohort net delta.

[Regression typed-input manifest](regression-typed-inputs.csv) retains 163/237 actual current inputs, with 74 explicitly missing, before generated-unit retirement. The compressed `regression-typed-inputs.zip` is diagnostic/non-admitted; its typed-input stage follows the frozen producer, and no pre-lowering hash or previous source substitutes for missing current bytes. [Counts](regression-typed-input-counts.csv).

Final admitted typed source inputs are retained in `admitted-sources.zip`; [availability counts](runtime-source-inputs.csv) and `admitted-sources-01.csv` parts retain missing units explicitly. These derived runtime inputs survive generated-unit retirement and add no admission or execution.
