# Scoped open BusyBox boundary

**18/1,012 (1.78%) admitted with closure**; 783 compiled and 154 own-body admitted. The 810-function target gap is 792. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261015T215234Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261015T215234Z/kvm/`. Missing own-body admission by owner: V 576; U 151; SC 97; P 34. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | ownership: # must be referenced or trusted | 136 |
| own body | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 112 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 96 |
| own body | btf_prototype: arg## fixed memory cannot erase typed write authority | 57 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 45 |
| own body | other: pointer store: destination is not writable | 35 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 34 |
| own body | inline assembly: inline asm | 0 |
| own body | codegen: unimplemented opcode | 0 |
| own body | dependency not compiled | 0 |
| closure only | callee closure not complete | 129 |
| closure only | loaded global bodies not admitted | 7 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4383 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 780 complete KVM triplets replay the named evidence; 780 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 780 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261015T215234Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `ec4d8399685b6b398afcbb268d22d3687a730c04`; the metadata-only inventory reader is `b7b9b773d5067269460971e575788bc2819522fca4be86432434a9b6ffaf5118`. Actual image `fd393fbf0154c01d2fba5e8945fc1ae13d10e62cbd9a71c13856d7a1a93af8b3`, BTF `be93e0afc0e44188cd283281eb69d2e46d657869e074c0f1a653e47eb5c3ba6e`, and native definition `fa0f3fc8a6a151ec552ca74ff5079a635c79690f98ca40c3c75cc0ade8d53eca` are recorded in `results/wk-busybox-open-scope-20261015T215234Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261015T215234Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261015T200434Z/result.json.gz`: compiled 760→783 (24 gained/1 lost, net +23); own_body_admitted 109→154 (46 gained/1 lost, net +45); closure_complete 18→18 (1 gained/1 lost, net +0). Recorded identities determine which compiler, image/BTF and native definition inputs changed; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.

[Every first stop](first-stop-functions.csv), [phase-advance classes](first-stop-classes.csv) and [transition totals](first-stop-counts.csv) compare all named roots, including instruction positions and failing subprogram attribution. Newly admitted: 46; advanced to a later check phase without admission: 132 (btf_prototype: Caller passes invalid args into func## ('<symbol>')=86, btf_prototype: arg## fixed memory cannot erase typed write authority=22, types: LLVM ERROR: unresolved indirect call target set before BPF code generation=21, kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage=1, component_link: component unit ABI mismatch: <symbol>=1, unresolved_symbol: unresolved extern or call binding=1); earlier-phase/admission regressions: 8. Changed classes or instruction positions within a phase have unestablished direction because compiler/image inputs changed; a larger instruction number alone proves no progress. This diagnostic changes no admission flag.

[Scheduler subset gains/losses](scheduler-admission-kinds.csv): trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 12 gained/0 lost. Membership comes from the source module manifest; functions outside kernel/sched are excluded even if their names resemble wrappers. Closure changes remain separate, and admission adds no real-entry credit.

[All original145 regression names, commit evidence and current stops](busybox-145.md) remain separate from the full-cohort net delta.

[Regression typed-input manifest](regression-typed-inputs.csv) retains 7/8 actual current inputs, with 1 explicitly missing, before generated-unit retirement. The compressed `regression-typed-inputs.zip` is diagnostic/non-admitted; its typed-input stage follows the frozen producer, and no pre-lowering hash or previous source substitutes for missing current bytes. [Counts](regression-typed-input-counts.csv).

Final admitted typed source inputs are retained in `admitted-sources.zip`; [availability counts](runtime-source-inputs.csv) and `admitted-sources-01.csv` parts retain missing units explicitly. These derived runtime inputs survive generated-unit retirement and add no admission or execution.

[Terminal-source write declarations](terminal-authority-counts.csv) supplement the original prepared-source declarations before loading. The existing field tool analyzes each real terminal unit through P9; only its original root name contributes supplemental rows. Unit-local helper names receive no merged authority.
