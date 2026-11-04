# Scoped open BusyBox boundary

**33/1,012 (3.26%) admitted with closure**; 823 compiled and 91 own-body admitted. The 810-function target gap is 777. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261015T105555Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261015T105555Z/kvm/`. Missing own-body admission by owner: P 383; V 322; SC 158; U 58. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 362 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 125 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 63 |
| own body | ownership: # must be referenced or trusted | 44 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 35 |
| own body | btf_prototype: arg## fixed memory cannot erase typed write authority | 34 |
| own body | types: unmaterialized native function address | 33 |
| own body | inline assembly: opcode=LAR32rr; effect instruction requires its lowering: LAR32rr | 2 |
| own body | codegen: unimplemented opcode | 0 |
| own body | dependency not compiled | 0 |
| closure only | callee closure not complete | 58 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4353 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 823 complete KVM triplets replay the named evidence; 823 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 823 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261015T105555Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `02e3cac517d86ee1916eb15bd3e49ed28ec3bd90`; the metadata-only inventory reader is `b7b9b773d5067269460971e575788bc2819522fca4be86432434a9b6ffaf5118`. Actual image `5b663475275d4dbaa8e9b7322486dd06f4734ff7f71f5c8eda86317363a662c5`, BTF `b9c6ec28fef19b919937b3869cdb9d86a3138772d27eae7d9205da482795691a`, and native definition `43f8d0486fcd608f942692893b6ecc0713561aa9287b6d8993b1fe9d93725729` are recorded in `results/wk-busybox-open-scope-20261015T105555Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261015T105555Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261015T085237Z/result.json.gz`: compiled 823→823 (0 gained/0 lost, net +0); own_body_admitted 85→91 (10 gained/4 lost, net +6); closure_complete 36→33 (0 gained/3 lost, net -3). Recorded identities determine which compiler, image/BTF and native definition inputs changed; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.

[Every first stop](first-stop-functions.csv), [phase-advance classes](first-stop-classes.csv) and [transition totals](first-stop-counts.csv) compare all named roots, including instruction positions and failing subprogram attribution. Newly admitted: 10; advanced to a later check phase without admission: 47 (other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_=45, btf_prototype: Caller passes invalid args into func## ('<symbol>')=1, native-boundary: source ABI differs from matching-image FUNC_PROTO=1); earlier-phase/admission regressions: 14. Changed classes or instruction positions within a phase have unestablished direction because compiler/image inputs changed; a larger instruction number alone proves no progress. This diagnostic changes no admission flag.

[All original145 regression names, commit evidence and current stops](busybox-145.md) remain separate from the full-cohort net delta.

Final admitted typed source inputs are retained in `admitted-sources.zip`; [availability counts](runtime-source-inputs.csv) and `admitted-sources-01.csv` parts retain missing units explicitly. These derived runtime inputs survive generated-unit retirement and add no admission or execution.

[Independent completion audit](completion.md):823 exact receipts (560 reused/263 fresh),91 admitted sources andfour failed own sources retained with prior hashes. Allfour own losses are missing bindings to real compiled callees; the three closure-only losses retain own admission and source event obligations.
