# Scoped open BusyBox boundary

**18/1,012 (1.78%) admitted with closure**; 876 compiled and 137 own-body admitted. The 810-function target gap is 792. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261015T235314Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261015T235314Z/kvm/`. Missing own-body admission by owner: V 708; U 140; P 23; SC 4. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | ownership: # must be referenced or trusted | 121 |
| own body | kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 113 |
| own body | btf_prototype: Caller passes invalid args into func## ('<symbol>') | 76 |
| own body | btf_prototype: arg## fixed memory cannot erase typed write authority | 70 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 51 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 49 |
| own body | other: # type=untrusted_ptr_or_null_ expected=ptr_, trusted_ptr_, rcu_ptr_ | 35 |
| own body | inline assembly: typed CPU/context storage binding required | 1 |
| own body | codegen: unimplemented opcode | 0 |
| own body | dependency not compiled | 0 |
| closure only | callee closure not complete | 111 |
| closure only | loaded global bodies not admitted | 8 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4222 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 871 complete KVM triplets replay the named evidence; 871 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 871 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261015T235314Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `99893581b651cf0406a58f963dc1647843e386e5`; the metadata-only inventory reader is `b7b9b773d5067269460971e575788bc2819522fca4be86432434a9b6ffaf5118`. Actual image `b2893972db36dc4b745cdcc32abcbaa793c48a6770f3a4061d5883b8db19eeba`, BTF `ed05559246d73a54388fc91daef460656a9325456ad6fd5fe7af2aaca2b7d64a`, and native definition `5101e686c9b1af508b6fbbcdd766800a5a0d649ffc7b2d894fc17b0680153de0` are recorded in `results/wk-busybox-open-scope-20261015T235314Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261015T235314Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261015T215234Z/result.json.gz`: compiled 783→876 (93 gained/0 lost, net +93); own_body_admitted 154→137 (2 gained/19 lost, net -17); closure_complete 18→18 (0 gained/0 lost, net +0). Recorded identities determine which compiler, image/BTF and native definition inputs changed; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.

[Every first stop](first-stop-functions.csv), [phase-advance classes](first-stop-classes.csv) and [transition totals](first-stop-counts.csv) compare all named roots, including instruction positions and failing subprogram attribution. Newly admitted: 2; advanced to a later check phase without admission: 104 (types: LLVM ERROR: unresolved indirect call target set before BPF code generation=89, unresolved_symbol: unresolved extern or call binding=7, btf_prototype: Caller passes invalid args into func## ('<symbol>')=5, codegen: unsupported argument ABI=1, native-boundary: source ABI differs from matching-image FUNC_PROTO=1, btf_prototype: arg## fixed memory cannot erase typed write authority=1); earlier-phase/admission regressions: 81. Changed classes or instruction positions within a phase have unestablished direction because compiler/image inputs changed; a larger instruction number alone proves no progress. This diagnostic changes no admission flag.

[Scheduler subset gains/losses](scheduler-admission-kinds.csv): trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 0 gained/11 lost. Membership comes from the source module manifest; functions outside kernel/sched are excluded even if their names resemble wrappers. Closure changes remain separate, and admission adds no real-entry credit.

[All original145 regression names, commit evidence and current stops](busybox-145.md) remain separate from the full-cohort net delta.

[Regression typed-input manifest](regression-typed-inputs.csv) retains 81/81 actual current inputs, with 0 explicitly missing, before generated-unit retirement. The compressed `regression-typed-inputs.zip` is diagnostic/non-admitted; its typed-input stage follows the frozen producer, and no pre-lowering hash or previous source substitutes for missing current bytes. [Counts](regression-typed-input-counts.csv).

Final admitted typed source inputs are retained in `admitted-sources.zip`; [availability counts](runtime-source-inputs.csv) and `admitted-sources-01.csv` parts retain missing units explicitly. These derived runtime inputs survive generated-unit retirement and add no admission or execution.

[Terminal-source write declarations](terminal-authority-counts.csv) supplement the original prepared-source declarations before loading. The existing field tool analyzes each real terminal unit through P9; only its original root name contributes supplemental rows. Unit-local helper names receive no merged authority.

[Completion/cache and regression-owner handoff](completion.md) independently joins871 fresh receipts,81 retained regressions and38 actual old/current typed interfaces; no verdict or entry credit changes.
