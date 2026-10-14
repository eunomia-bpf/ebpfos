# Scoped open BusyBox boundary

**79/1,012 (7.81%) admitted with closure**; 778 compiled and 94 own-body admitted. The 810-function target gap is 731. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014T144219Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014T144219Z/kvm/`. Missing own-body admission by owner: V 567; SC 285; U 52; P 14. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 158 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 122 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 102 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 77 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 66 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 63 |
| own body | pointer_provenance: # invalid mem access 'mem_or_null' | 43 |
| own body | inline assembly: typed CPU/context storage binding required | 4 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4653 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 776 complete KVM triplets replay the named evidence; 776 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 776 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261014T144219Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `7adc5a5f101b057c96e7ac2f137b70fa454279ee`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`, BTF `3685344d118b69e3f7d322fb32b11f8aac8c5f373292519fd1823f8bd56b3a7d`, and native definition `9bb9f981c25e0b1286dfa180f1a5f733980ce19c7814b34abaf3aa6544bc2f00` are recorded in `results/wk-busybox-open-scope-20261014T144219Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, build source units/load preparations. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014T144219Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014T125904Z/result.json.gz`: compiled 756→778 (22 gained/0 lost, net +22); own_body_admitted 93→94 (1 gained/0 lost, net +1); closure_complete 78→79 (1 gained/0 lost, net +1). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
