# Narrowed alignment offsets

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Keep narrowed alignment bits as numeric GEP indices when the base is independently supplied; preserve original read graphs before changing callee interfaces | No new Linux admission established; WK delta pending. `memchr_inv` passes its former prototype failure, then reaches the unchanged instruction limit | Final compiler: 4,096 separate native/eBPF KVM pairs, zero differences over six output words; 17 returns; five named globals safe, 189 processed instructions |

The rule reuses the existing scalar argument tail and checked readers. It
preserves casts, arithmetic, reads and logical source types. Null and
reconstructed GEP bases remain excluded from the numeric-index classification;
source writes, atomic reads and unknown forwarding remain excluded. Source
read graphs are checked before callee lowering introduces caller-local packet
stores. The host suite checks these exclusions, extraction, changed bodies,
module order, source linking types and idempotence.

Canonical stock Linux `2d3e88d9f` rejects the baseline `memchr_inv` prototype
(-22); the changed body reaches 1,000,001 processed instructions (-28).
These real Linux entries are load-only. The generic control constructs its
byte array through compiled exports, returns aligned read views and observes
relative offsets through a numeric export. Native Linux boots separately on
the canonical image; eBPF execution uses image #108 (`48cdc9785170`), with
stock verifier limits unchanged. LLVM is 18.1.3.

WK `035509` now reports 2,840 admitted bodies (+27 across all workstreams), without
attribution to this uncommitted rule. It also confirms the new
`inat_get_avx_attribute` bounds regression; that repair takes priority next.
The other three earlier V losses stop before their bodies at budgets;
`map_lsapic_id` is admitted. No whole-image compiler or loader batch was run here.

Raw: `results/v-numeric-displacement-20261010/`, retained as
[v-numeric-displacement-20261010.tar.gz](../../results/v-numeric-displacement-20261010.tar.gz).
[Key CSV](NARROWED-OFFSETS-20261010.csv) includes failed development checks,
the earlier rejected observer, the caller code-generation diagnostic, exact
compiler hashes and the current WK rows. Canonical inputs were read in place.
