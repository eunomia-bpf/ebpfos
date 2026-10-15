# Scoped open BusyBox boundary

**82/1,012 (8.10%) admitted with closure**; 807 compiled and 94 own-body admitted. The 810-function target gap is 728. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261015T003254Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261015T003254Z/kvm/`. Missing own-body admission by owner: V 543; P 187; SC 153; U 35. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 139 |
| own body | btf_prototype: arg## fixed memory cannot erase typed write authority | 128 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 123 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 98 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 43 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 41 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 40 |
| own body | inline assembly: opcode=LAR32rr; effect instruction requires its lowering: LAR32rr | 2 |
| own body | codegen: unimplemented opcode | 0 |
| own body | dependency not compiled | 0 |
| closure only | loaded global bodies not admitted | 10 |
| closure only | callee closure not complete | 2 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4320 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 800 complete KVM triplets replay the named evidence; 800 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 800 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261015T003254Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `25490598d10fd972d9a9837232ebbd0da1e76bca`; the metadata-only inventory reader is `accd52ab3b7bcd18db163ebce3f335c21393ca88a98df1766077a5ff2aed85f1`. Actual image `c74a822dde6512173ccf0908a5109b1998287871f5b1df73550a9c0f347c8778`, BTF `97a92b81cc8b531419019c18fc86966fb5810d4ce8f6de49f78b9c3250732d8c`, and native definition `bfb03cc2a8f829f0a862932bc4011621e62afb584c5adb675717250a66090073` are recorded in `results/wk-busybox-open-scope-20261015T003254Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261015T003254Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014T221552Z/result.json.gz`: compiled 704→807 (103 gained/0 lost, net +103); own_body_admitted 91→94 (18 gained/15 lost, net +3); closure_complete 78→82 (15 gained/11 lost, net +4). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
