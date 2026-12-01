# Preserve compiled native callback fallbacks through dispatch

The native cut keeps a source body when BTF alone cannot grant a safe native
kfunc contract. An indirect target is named only in LLVM metadata until
workstream I's dispatch pass runs. An intervening `globaldce` removed BTF-present
denied targets, so dispatch reconstructed a `.ksyms` native call instead.

The C++ splitter now retains the copied bodies of denied native, missing-BTF,
wide-ABI and verified-provider targets until dispatch. The existing dispatch
pass releases that temporary retention after it makes direct calls. The
regression fixture runs `globaldce` before dispatch and observes a compiled
subprogram target.

On the matching 260 image, `special_mapping_fault` previously compiled but
the guest denied native `vdso_fault` (`calling kernel function ... is not
allowed`). With the retention rule, its BPF object contains a local
`vdso_fault` function and no undefined `vdso_fault` symbol. A fresh four-vCPU
KVM load moved the first failure to an absent BTF VAR for `phys_base`.
Compiled **1→1**, stock admitted **0→0**, composed **0→0** for this focused
root. The native call permission barrier cleared; the missing VAR prevents
an admission claim. Raw compiler, ELF and guest output:
`results/u-vdso-retain-20261005.tar.gz`. The 260 cohort has 991 roots; this
focused result does not change its measured 143 compiled / 22 admitted /
18 running count. A matching c775 full round is in progress.
