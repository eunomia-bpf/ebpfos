# Scoped open BusyBox boundary

**78/1,012 (7.71%) admitted with closure**; 756 compiled and 93 own-body admitted. The 810-function target gap is 732. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014T112157Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014T112157Z/kvm/`. Missing own-body admission by owner: V 572; SC 274; U 58; P 15. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 148 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 121 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 98 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 81 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 77 |
| own body | pointer_provenance: # invalid mem access 'mem_or_null' | 48 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 42 |
| own body | inline assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag | 4 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4688 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 754 complete KVM triplets replay the named evidence; 754 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 754 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261014T112157Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `53fbc6b67172ac8e21c537fae2f75a5472bf964f`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `a73b8f5c94b9819d3da3e0698602fac1a2858e66584306434685fed5c43e40c6`, BTF `031d35a338a9bc5b39c02c1b595fb042e531a0b1cd477d63cf04f7550c21a878`, and native definition `bde6d8417b4d2c096eecf60623cf7a6ce1ea363553c7ff27116c3f6cd9bf5f46` are recorded in `results/wk-busybox-open-scope-20261014T112157Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, build source units/load preparations. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014T112157Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014T093522Z/result.json.gz`: compiled 783→756 (0 gained/27 lost, net -27); own_body_admitted 92→93 (1 gained/0 lost, net +1); closure_complete 77→78 (1 gained/0 lost, net +1). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
