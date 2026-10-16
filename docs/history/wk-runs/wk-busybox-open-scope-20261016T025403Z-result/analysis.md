# Scoped open BusyBox boundary

**18/1,012 (1.78%) admitted with closure**; 538 compiled and 100 own-body admitted. The 810-function target gap is 792. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261016T025403Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261016T025403Z/kvm/`. Missing own-body admission by owner: WK 367; V 274; U 130; P/U/V/SC (callees) 127; P 10; SC 4. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | native-reconcile: LLVM ERROR: native inline frames require EBPFOS_NATIVE_INLINE_IR | 367 |
| own body | dependency not compiled | 127 |
| own body | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 91 |
| own body | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 36 |
| own body | ownership: # must be referenced or trusted | 30 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 27 |
| own body | btf_prototype: arg## fixed memory cannot erase typed write authority | 25 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 25 |
| own body | inline assembly: typed CPU/context storage binding required | 1 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | callee closure not complete | 77 |
| closure only | loaded global bodies not admitted | 5 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4579 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 533 complete KVM triplets replay the named evidence; 533 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 533 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261016T025403Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `c7ed97a6ee45d8d7286433757e7c00feeac2cd6f`; the metadata-only inventory reader is `b7b9b773d5067269460971e575788bc2819522fca4be86432434a9b6ffaf5118`. Actual image `7619d6a242d96d7714c7bff569360591f9687fe688aec89c3f639da0813d6c7e`, BTF `89bcf8846eac5a1489b03b50e4a7ceebc9a9f924464cb06f87a571ef5d98698f`, and native definition `b7955035d84ea335f8b24a6298adce4795af3178925b613824bddad6465c86e5` are recorded in `results/wk-busybox-open-scope-20261016T025403Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261016T025403Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261015T235314Z/result.json.gz`: compiled 876→538 (7 gained/345 lost, net -338); own_body_admitted 137→100 (1 gained/38 lost, net -37); closure_complete 18→18 (1 gained/1 lost, net +0). Recorded identities determine which compiler, image/BTF and native definition inputs changed; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.

[Every first stop](first-stop-functions.csv), [phase-advance classes](first-stop-classes.csv) and [transition totals](first-stop-counts.csv) compare all named roots, including instruction positions and failing subprogram attribution. Newly admitted: 1; advanced to a later check phase without admission: 7 (kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage=6, btf_prototype: arg## fixed memory cannot erase typed write authority=1); earlier-phase/admission regressions: 441. Changed classes or instruction positions within a phase have unestablished direction because compiler/image inputs changed; a larger instruction number alone proves no progress. This diagnostic changes no admission flag.

[Scheduler subset gains/losses](scheduler-admission-kinds.csv): trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 0 gained/3 lost. Membership comes from the source module manifest; functions outside kernel/sched are excluded even if their names resemble wrappers. Closure changes remain separate, and admission adds no real-entry credit.

[All original145 regression names, commit evidence and current stops](busybox-145.md) remain separate from the full-cohort net delta.

[Regression typed-input manifest](regression-typed-inputs.csv) retains 96/441 actual current inputs, with 345 explicitly missing, before generated-unit retirement. The compressed `regression-typed-inputs.zip` is diagnostic/non-admitted; its typed-input stage follows the frozen producer, and no pre-lowering hash or previous source substitutes for missing current bytes. [Counts](regression-typed-input-counts.csv).

Final admitted typed source inputs are retained in `admitted-sources.zip`; [availability counts](runtime-source-inputs.csv) and `admitted-sources-01.csv` parts retain missing units explicitly. These derived runtime inputs survive generated-unit retirement and add no admission or execution.

[Terminal-source write declarations](terminal-authority-counts.csv) supplement the original prepared-source declarations before loading. The existing field tool analyzes each real terminal unit through P9; only its original root name contributes supplemental rows. Unit-local helper names receive no merged authority.
