# WRMSR type-8 recovery

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Exact `EX_TYPE_WRMSR=8`; full AX/DX/error preserved; original shared warning/stack | WK pending; `wrmsrq` and `x86_gsbase_write_cpu_inactive` emit | 1,024/1,024 pairs; 512 invalid-index cases, 512 unchanged-value EFER writes; one warning/stack per guest |

Raw: `results/p-wrmsr-unchecked-20261012/` (root-level `.tar.gz` after publication); [key CSV](wrmsr-unchecked-20261012.csv). LLVM 18.1.3; separate four-vCPU/2-GiB KVM guests, Linux L1 `7.1.8` #5. The private `3fde97bea` source adds published window/type-9 changes and this type-8 rule/native oracle; exact compiler and kernel overlays are retained. Family admission: 103 processed instructions / 433 JIT bytes, unchanged limits. Five type-8 and six existing safe/default methods pass. Publication rebinding reproduces the guest object byte for byte. Raw retains the native-header build, retired extractor path and saved-assertion indentation failures; all corrected before publication. Only the two named source bodies were checked; WK measures its 62 first-failure candidates.

EFER writes use its successfully read unchanged value; read failure stops before writing, and native migration is pinned per case. Effective EDX:EAX, full parents/error, virtual CF/ZF and EFER readback match; both warnings report `0xabc00001feed0001`. Native/JIT fault frames differ; the compiled handler closure remains open. `_copy_from_user` still needs protected CALL recovery and a sound user-address consumer under the existing [P/V interface](../../docs/idioms/user-copies.md#shared-exception-interface-pv-2026-10-11). No whole-image batch ran.
