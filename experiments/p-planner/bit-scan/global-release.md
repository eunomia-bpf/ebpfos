# Bit-scan release: targeted whole-LTO round (2026-10-02)

`global_preflight.py` compared the round-16 table with the same table plus
`ir_bsr32`/`ir_bsr64` on M2's saved 50,585-function Clang 18.1.3 LTO
inventory. It released 57 direct-call closures: 56 in vmlinux and brd's
`init_module`. `released-functions.tsv` records their exact IDs and former
blocking functions in `results/p-bsr-portable-20261002/preflight-release/`.

The committed P pass at `54ada1f` then compiled those 57 saved source
closures with the pinned round-16 KOperation table and guest BTF IDs:

| Link unit | Selected | BPF ELF | KVM verifier pass | Other result |
| --- | ---: | ---: | ---: | --- |
| vmlinux | 56 | 52 | 18 | 34 guest rejections, 4 codegen failures |
| brd | 1 | 1 | 0 | unresolved external BTF before verifier |
| Total | 57 | 53 | 18 | No takeover |

The four vmlinux codegen stops were two BPF call ABI, one return ABI, and
one unsupported `memcpy`. The 34 vmlinux guest failures were 29 invalid
accesses, three unknown opcodes, one other verifier rejection, and one
`func_info` layout rejection. Raw coverage, objects, compiler logs and KVM
guest logs: `results/p-bsr-portable-20261002/released-vmlinux-codegen/` and
`results/p-bsr-portable-20261002/released-brd-codegen/`.

A paired old-table compiler run on the 18 admitted vmlinux functions failed
all 18 at the x86 `bsrl`/`bsrq` asm. The old table also failed brd
`init_module` at `bsrl`, while the new table emitted its BPF ELF. These
paired results establish a codegen and verifier-admission gain for the tested
cohort; the other 38 vmlinux releases were not paired against old-table
codegen. Raw paired runs:
`results/p-bsr-portable-20261002/old-verified-vmlinux-codegen/` and
`results/p-bsr-portable-20261002/old-brd-codegen/`.

The real KVM guest used the pinned round-16 image (SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`),
but the saved LTO IR comes from an older build. The entry is synthetic and
may skip the BSR path. The 18 verifier passes are therefore cross-image
diagnostic admission, not source execution, differential testing, or live
object takeover. Arena compat isolation is not verification.
