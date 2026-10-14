# Scoped open BusyBox boundary

**76/1,012 (7.51%) admitted with closure**; 757 compiled and 91 own-body admitted. The 810-function target gap is 734. This is a KVM load/admission measurement; no entry, replacement workload or BusyBox execution was performed. The active whole-image boundary remains unchanged.

[Every root](functions.csv), [counts](counts.csv), [cause ranking](causes.csv), [cause/owner breakdown](owners.csv) and [overlapping callee blockers](blocking-callees.csv) are extracted from `results/wk-busybox-open-scope-20261014/result.json.gz`, `per-function.jsonl.gz`, `functions.tsv.gz` and `audit.json.gz`. Raw KVM triplets are compressed under `results/wk-busybox-open-scope-20261014/kvm/`. Missing own-body admission by owner: V 502; SC 349; U 55; P 15. Own-body failures and admitted bodies with incomplete closures are counted separately; absence of a named check is not a verifier rejection.

| Scope | Normalized cause | Functions |
|---|---|---:|
| own body | unresolved_symbol: unresolved extern or call binding | 222 |
| own body | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 117 |
| own body | native-boundary: source ABI differs from matching-image FUNC_PROTO | 105 |
| own body | btf_prototype: native argument pointee must be scalar or a scalar-only struct | 85 |
| own body | pointer_provenance: # invalid mem access 'scalar' | 56 |
| own body | pointer_provenance: # invalid mem access 'mem_or_null' | 55 |
| own body | ownership: # must be referenced or trusted | 29 |
| own body | inline assembly: opcode=CALL64pcrel32; C call requires side effects and a proved clear direction flag | 4 |
| own body | dependency not compiled | 0 |
| own body | codegen: unimplemented opcode | 0 |
| closure only | loaded global bodies not admitted | 14 |
| closure only | callee closure not complete | 1 |

Zero rows show required categories with no observed own-body failure; they add no failures to the complete cause CSV.

[Terminal diagnostic readback](terminal-diagnostics.csv) corrects all 86 former `no_diagnostic` roots: 85 actual native-call refusals require a scalar pointee or scalar-only struct, and `memdup_user` requires a non-NULL buffer for a nonzero byte count. All remain V-owned rejections. The full diagnostic, callee, evidence load/subprogram and instruction are retained; 22 logs also report `max struct nesting depth exceeded`. The 85 pointer-layout failures form one normalized cause, with record names kept only in the breakdown. These are existing call-contract refusals, not missing native registrations or permission to relax the contract. Most frequent observed callee: `kmem_cache_alloc_noprof`, seven roots; counts overlap neither admission gains nor complete path repairs.

Raw `terminal-diagnostics/` retains the failing parser controls, previous extracts, corrected observer and readback. All 757 KVM triplets and 8,061 row flags replay with unchanged compiled/own-body/closure counts **757/91/76**; all 86 evidence load/subprogram/instruction identities agree. The first observer detects that the generic full-run refresher relabeled 6,272 metadata-only dependencies `not_compiled`; the scoped refresher now excludes those unattempted dependencies and keeps them `not_checked`. Ninety host controls pass, including continued verification after a nonterminal diagnostic and cause grouping independent of record spelling. No new compiler or KVM call was made. The named cohort-loss and overlapping blocker CSVs use the corrected causes too.

Each original trace root retained its body while calls into the provided native definition became kfunc imports; previously admitted support bodies stayed eBPF. Callees loaded as real compiled global bodies. Named successes in failed loads count for their own body, while any unchecked loaded body or open source edge blocks closure. 6272 metadata-only dependencies beyond failed bodies have no compile attempt or placeholder object. The 757 complete KVM triplets replay the named evidence; 757 retained receipts match their actual object-specific protocol.

The lowering/extraction compiler pin is `bd50987d7b379309b147975c57983934649b2d8e`; the metadata-only inventory reader is `a420922edb8ef51fb16e119aac6ddc3e6dc2235773cadbfbf5a8f5d403354344`. Actual image `2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`, BTF `1e8a7570b1a3bf076219af2a83fd1b9064bc1851d6f5dda3b20380b81ebd2279`, and native definition `f1d3eeea7e9790e0737ffa8552aaa502a8c87108c8ea75ab8925fc1aac47f314` are recorded in `results/wk-busybox-open-scope-20261014/identity.json.gz`, along with individual compiler hashes. P9 caches reuse content-identical stages and verdicts. Guest configuration delta is `{}`; four CPUs, 4,096 MiB and verifier budgets are unchanged. Canonical IR/BTF/images were not copied. This scoped boundary and compiler differ from the last whole-image cohort; no single-rule causal delta is claimed.

After this analysis and all five CSV extracts are pushed, the result publisher retires generated raw objects/units and, when supplied, build source units/load preparations. Compressed per-function tables, KVM triplets, compiler diagnostics and shared P9 blobs remain. `results/wk-busybox-open-scope-20261014/intermediate-retirement.json.gz` records completed retirement; a queued publication retains all intermediates until exact pushed evidence is available.

[Comparison to completed whole-image `221458Z`](cohort-delta.csv) and [every changed root/gradient](cohort-changes.csv): compiled 848→757 (2 gains/93 losses, net −91); own-body 67→91 (29 gains/5 losses, net +24); closure 62→76 (16 gains/2 losses, net +14). Five own-body and two closure losses are retained explicitly. The source trace is unchanged, but compiler pin, image/BTF and native boundary differ; this comparison does not attribute gains or losses to one boundary or compiler rule. Raw `cohort-delta-readback.json.gz` derives these names from the retained full/scoped verdicts without new compilation or KVM.
