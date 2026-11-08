# BusyBox CPU-feature alternative branch (2026-10-02)

The machine-import pass recognizes Linux's `ALTERNATIVE_TERNARY` `asm goto`
shape: the always-present alternative chooses the false branch unless the
requested boot CPU feature patches in the true branch. It replaces that
exact form with the existing generic `bpf_ebpfos_effect_cpu_feature` import
and an ordinary conditional BPF branch. The feature number and bit mask are
checked against the inline-assembly operands. The transformed IR passed
LLVM verification. No kernel or verifier rule changed.

BusyBox ran in a real four-vCPU KVM guest on image SHA-256
`f3046fcfc38167841a939e5e364b1ce406613f1b28b43bad5e185768536d2b25`.
Its trace has 109,126 entries, zero loss, and 992 unique exact joins to the
image's Clang/LLVM 18.1.3 linked IR. Paired compiler and four-vCPU guest
loader runs used that image, the same KOperation table and IDs, and pinned
other compiler passes at `8245772a147826a6ea65259885265cb74aed248b`.

| Run | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Previous machine pass | 101 | 16 |
| Alternative branch added | 102 | 16 |
| Change | +1 | 0 |

`__get_pfnblock_flags_mask` is the sole new BPF object; no objects or
admissions were lost. Its preflight stop cleared, but stock loading reaches
`BPF map '12269__u.bss' is referenced but wasn't created` for `mem_section`.
This is a separate global-data binding failure. No composed execution is
claimed. Synthetic-entry admission is not execution, and arena compat
isolation is not verification.

Raw trace, exact joins, form table, coverage, BPF objects, and guest logs:
`results/u-busybox-branch-20261002/{trace,control,candidate}/`.
