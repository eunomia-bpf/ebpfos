# U: per-CPU exchange-add

Raw: `results/u-percpu-xadd-20261011/` (compressed, retained). [Saved WK cluster](percpu-xadd-20261011-baseline.csv): 33 XADD32rm failures in the largest U CPU/context cluster. WK alone measures whole-image admission.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Single unlocked GS XADD32/64; original width, old value and flags; typed CPU selection and field authority | 0 canonical bodies yet; WK pending. All XADD sites lower in the three touched core bodies, which still stop at indexed GS MOV64mr stores | 1,024 pairs across four CPUs, zero differences in both old values and all 64 output bytes, against the same original IR in a separate Linux guest |

[Verifier messages](percpu-xadd-20261011-verdicts.csv): 80 load controls, 62 admitted / 18 rejected; missing/other-global authority, invalid template, bounds and unmarked raw entry reject. The original source global independently admits (128 verifier instructions); no maps or static-only argument shortcut. [Differential](percpu-xadd-20261011-differential.csv), [JIT instructions](percpu-xadd-20261011-machine.csv), [eight host decoder/address checks](percpu-xadd-20261011-host.csv), [three core compilation barriers](percpu-xadd-20261011-compile.csv), [binary identities](percpu-xadd-20261011-identities.csv).

The focused image is committed L1 5c4c21634 plus the descriptor and private ordinary Linux per-CPU family storage, excluded from the kernel gitlink. Canonical configuration/LLVM 18 remain unchanged. Kernel 3fde97bea is pushed; a fixture-free committed archive build is underway for WK. Annotations added **0** (total **1**); no read promotions or budget changes. Dynamic core lock-array bounds remain unproved; no source checks are inserted.

Retained failures: [initial registration matrix](percpu-xadd-20261011-registration-first.csv), [old-library matrix](percpu-xadd-20261011-preload-library.csv), [attempts](percpu-xadd-20261011-attempts.csv). Duplicate hooks exhausted registration (`xadd_register=-7`); one common registration with an ID-scoped context filter fixes it. A source address choice stalled the old per-block traversal; the existing source-call snapshot fixes it. The canonical prebuilt libbpf omitted new field-authority load options: source rejected at instruction 48, never executed. Matching kernel-source libbpf delivers them and the global passes. The host disassembly reporter initially matched `xadd` in file/symbol names; mnemonic matching rechecks saved guest output without another execution. These repairs retain failures and semantics.
