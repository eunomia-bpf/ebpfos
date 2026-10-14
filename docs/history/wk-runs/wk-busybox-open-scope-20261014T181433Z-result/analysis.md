# Scoped open BusyBox boundary

**78/1,012 (7.71%) admitted with closure**; 778 compiled and 93 own-body admitted. The 810-function target gap is 732. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014T181433Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014T181433Z/kvm/`. Missing own-body admission by owner: V 571; SC 294; U 40; P 14. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 167 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 122 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 117 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 69 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 65 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 63 |
| own body | pointer_provenance: # invalid mem access 'mem_or_null' | 42 |
| own body | inline assembly: typed CPU/context storage binding required | 4 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4657 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 776 complete KVM triplets replay the named evidence; 776 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 776 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261014T181433Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `43ee06c3ab9513579fdd7a91383aabed3c3e5aa8`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `fd75117ab8d10276aa3774371bbf6ec8428de7baa66cb36872ea2e9914d62a21`, BTF `de8a329e98fd0eeb2653715a0284b297196d1b8bb4d22ade1e71fc6c33f1528e`, and native definition `a8ff6ff361680449e927aaf3545f0ac4f5ab52f13a93b634d246e077c73d8acc` are recorded in `results/wk-busybox-open-scope-20261014T181433Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, build source units/load preparations. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014T181433Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014T163005Z/result.json.gz`: compiled 778→778 (0 gained/0 lost, net +0); own_body_admitted 93→93 (0 gained/0 lost, net +0); closure_complete 78→78 (0 gained/0 lost, net +0). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
