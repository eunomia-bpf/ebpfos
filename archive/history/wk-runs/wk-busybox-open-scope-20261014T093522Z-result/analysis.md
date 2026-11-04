# Scoped open BusyBox boundary

**77/1,012 (7.61%) admitted with closure**; 783 compiled and 92 own-body admitted. The 810-function target gap is 733. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv) and [overlapping callee blockers](blocking-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014T093522Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014T093522Z/kvm/`. Missing own-body admission by owner: V 499; SC 350; U 56; P 15. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 224 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 121 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 87 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 81 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 74 |
| own body | pointer_provenance: # invalid mem access 'mem_or_null' | 40 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 37 |
| own body | inline assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag | 4 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 6064 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 781 complete KVM triplets replay the named evidence; 781 retained receipts match their actual object-specific protocol.

The lowering/extraction compiler pin is `9f631f46a6f6ed666c7d7f65b5615b9da2635025`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`, BTF `bfa8c9a99cbd7713d50b799860a41dc050e7b41d57a94b84b112f2fabcce1d47`, and native definition `edd35731d645e2a81b00c9af669a631ebbeaf90d8c841df6c4ad2c381627e270` are recorded in `results/wk-busybox-open-scope-20261014T093522Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, build source units/load preparations. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014T093522Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014T065004Z/result.json.gz`: compiled 740→783 (43 gained/0 lost, net +43); own_body_admitted 92→92 (0 gained/0 lost, net +0); closure_complete 77→77 (0 gained/0 lost, net +0). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
