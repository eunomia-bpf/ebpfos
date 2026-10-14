# Native value-register ABI, 2026-10-14

| Rule / group | Newly admitted | Differential test |
|---|---:|---|
| Export actual scalar-only record registers; complete 105-root / 55-callee ABI census, 11 selected entries / 21 affected roots | **0**; 15 newly compile | 4,096 six-word pairs, zero differences, separate native KVM |
| Preserve native `.ksyms` prototypes through address/packet/debug ABI passes; same group | **0**; two observed prototype rewrites removed | Same family; native imports unchanged / ordinary same-shape globals still pack |

**Still stops:** 11 missing externs, two trusted-pointer requirements, one scalar access, one existing KOperation binding; six roots retain compiler/ABI stops. No closure or containing-WK gain is claimed. The four V pointer regressions still need valid typed inputs; no trust is manufactured.

[Key CSV](NATIVE-VALUE-REGISTERS-20261014.csv). Raw: `results/v-native-value-records-20261014/`; final scoped receipts in `scope-preserved/kvm/2.tar.gz`, differential in `differential-preserved/`, frozen sources/commands in `checks.tar.gz`. Native registration: **1,549 IDs, return 0**. LLVM 18.1.3; 534 original native definitions unchanged across eight modules; 21 export controls / 8,192 host pairs and the existing packet/link suite pass. Pointer-bearing records, incomplete/misplaced fragments, special ABI shapes and conflicting contracts are refused. Verifier rules, budgets and per-CPU lowering are unchanged; no new KOperation or compiled body registered as native.

WK handoff: `.build/v-native-value-records-20261014/image` and its `native-list/linux/ebpfos_native_set.def`; image SHA256 `372bc2fd38c79075582c60c4b8271b597643d18c77dc272a230a713dd3736b4f`. Derived module outputs are retained for that image. Actual callers keep their original bodies and native dependencies; missing eBPF support/bindings remain unmeasured by this root-scoped check.

Setup/protocol failures stay in the archive: parser/include/fragments, quoted-list duplicates and missing authority. Registration transferred its result, then the host reclaimed its halted guest at 60 seconds. Parent image `a532bcc16c0e27161cf7cb1403d33c2433ae215c4501f0ebb602d1c15040dc69` and separate native `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3` run the generic ABI differential, not Linux-entry execution. WK acceptance is pending.
