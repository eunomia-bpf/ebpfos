# Scoped open BusyBox boundary

**77/1,012 (7.61%) admitted with closure**; 740 compiled and 92 own-body admitted. The 810-function target gap is 733. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv) and [overlapping callee blockers](blocking-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014T065004Z/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014T065004Z/kvm/`. Missing own-body admission by owner: V 525; SC 324; U 56; P 15. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 205 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 130 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 114 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 98 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 71 |
| own body | pointer_provenance: # invalid mem access 'mem_or_null' | 40 |
| own body | ownership: # must be referenced or trusted | 31 |
| own body | inline assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag | 4 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 6160 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 740 complete KVM triplets replay the named evidence; 740 retained receipts match their actual object-specific protocol.

The lowering/extraction compiler pin is `e88632190d0d0abf938c19e14786871c1eba9e2e`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `e70313e3d79ceb6da1d7460ab0dfe75384cd402a9cd51eb1f32caaafdbe36184`, BTF `adb5023d8d386a2ee47d3526048342fabd184d8125ef12000d52bb792e4be53b`, and native definition `0bc679fcac361b947e97b29f69d1f8e7fd50ca12b3b39f04cf0dc0a3011954a9` are recorded in `results/wk-busybox-open-scope-20261014T065004Z/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, build source units/load preparations. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014T065004Z/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available.

[Same-root comparison](cohort-delta.csv) and [every changed flag](cohort-changes.csv) to `results/wk-busybox-open-scope-20261014/result.json.gz`: compiled 757→740 (3 gained/20 lost, net -17); own_body_admitted 91→92 (4 gained/3 lost, net +1); closure_complete 76→77 (4 gained/3 lost, net +1). Compiler, image/BTF and native definition differ; no isolated rule attribution. Comparison reads retained verdicts without new compiler or KVM calls.
