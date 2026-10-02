# Full BusyBox execution-set comparison with dead-data pruning

The complete 977-name selection from the matching-image BusyBox trace was
rerun twice: once with the ordinary whole-kernel driver and once with its
optional `--prune-dead-data` pass. Both used the clean pinned `08c459978`
image (SHA-256 `d8757ca022232c9e5fa2f0525fcf2be35291531dc27bb9d1273d77ba448bb67c`),
Clang/LLVM 18.1.3, committed F/P/U/arena revision `1729acef`, the round-16
P table, bound imports, matching KOperation BTF IDs and BTF line
normalization. All 76 emitted objects in each arm were loaded on the stock
verifier in a real four-vCPU KVM guest. Both guest loops reached
`F_GUEST_END`.

| Measure, 977 selected names | No pruning | Pruning |
| --- | ---: | ---: |
| BPF objects emitted | 76 | 76 |
| Stock verifier admissions | 11 | 11 |
| Traced exact-name joins | 976 | 976 |
| Traced BPF objects / admissions | 75 / 10 | 75 / 10 |
| Traced x86 preflight stops | 859 | 859 |
| First missing-BTF failures | 14 | 8 |
| First verifier pointer-type failures | 5 | 10 |
| First verifier invalid-access failures | 46 | 47 |

Exactly six rows changed first failure: `pid_vnr`, `in_group_p`,
`mutex_trylock`, `memalloc_apply_gfp_scope`, `unmapped_area_topdown` and
`inode_init_owner`. Each moved from a copied `init_stack` BTF dependency to
a normal verifier failure. The other 971 rows had identical codegen, guest
load, verification, first-failure and KOperation-class outcomes. The
unpruned control also exactly reproduced the earlier 977-name round-16
results despite its newer committed pass revision.

The eight remaining first missing-BTF cases comprise four live native
ops-table address uses, two `jiffies` reads, one `phys_base` read and one
assembly-backed call. The optional pass does not alter the published
50,585-function global baseline. It adds no verifier admission here.
Arena compat isolation is not verification; synthetic-entry admission is
not live component execution.

Raw inventories, per-function rows and complete guest logs:
`results/m2-busybox-prune-full-20261002/`; the six changed rows are in
`changed.tsv` there.
