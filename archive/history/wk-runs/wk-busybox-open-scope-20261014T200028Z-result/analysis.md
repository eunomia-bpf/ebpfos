# Scoped open BusyBox boundary

**78/1,012 (7.71%) admitted with closure**; 704 compiled and 93 own-body admitted. The 810-function target gap is 732. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv), [overlapping callee blockers](blocking-callees.csv) and [uncompiled callees](uncompiled-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014T200028Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014T200028Z/kvm/`. Missing own-body admission by owner: V 499; SC 224; P 158; U 38. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection. The uncompiled ranking preserves the body cause/owner separately from any source-edge obligation; compiled-but-unchecked bodies and unavailable bindings remain in the broader blocker table.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | types: unmaterialized native function address | 119 |
| own body | other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 118 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 105 |
| own body | unresolved_symbol: unresolved extern or call binding | 88 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 70 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 65 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 63 |
| own body | inline assembly: opcode=LAR32rr; effect instruction requires its lowering: LAR32rr | 2 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 4515 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 702 complete KVM triplets replay the named evidence; 702 retained receipts match their actual object-specific protocol.

[Physical object readback](object-audit.csv) recomputes all 702 loaded ELF hashes, authority protocols and receipt keys from the retained objects and field table before retirement. It reads `results/wk-busybox-open-scope-20261014T200028Z/physical-object-audit.json.gz` and adds no compilation, KVM call or admission credit.

The lowering/extraction compiler pin is `140dbc3c1c87defca84ca6d5ec7dbf4557c69599`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `51a53f1c334484694d3c59ff8f24170b809e752e19b718553118b8e5eee2c9c4`, BTF `8390e5cc1ae13748a1efbacd2101cb7a25c032498142858214c36beebbeb2c89`, and native definition `8aba6b8d58fb9659b469e7e1116e6dd18367170b49fcd61bdd652f603cc16103` are recorded in `results/wk-busybox-open-scope-20261014T200028Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, the complete scoped build tree. Compiler tools and snapshots are rebuildable from the committed pin; observer logs are compressed under `build-logs/`. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014T200028Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available. It then queues this matching image, preparation list, per-function boundary and real eBPF support for the sole whole-image watcher's completed full-run boundary. `whole-image-refresh-request.json.gz` records that request; the active full run's inputs remain fixed.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014T181433Z/result.json.gz`: compiled 778→704 (0 gained/74 lost, net -74); own_body_admitted 93→93 (0 gained/0 lost, net +0); closure_complete 78→78 (0 gained/0 lost, net +0). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
