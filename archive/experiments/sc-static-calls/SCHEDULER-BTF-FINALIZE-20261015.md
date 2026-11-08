# Finalize native BTF before resolving call identities

| Rule / group | Advanced / admitted / lost | Differential test |
|---|---|---|
| Ordinary libbpf deduplication after generated descriptions, before ID resolution | **9 type-pair stops cleared**, 0 type-pair losses; source admission unmeasured | All 1,952 request pairs: 13 compatible matches, 1,939 incompatible refusals; 79 metadata controls |
| Complete 159-function scheduler class | 149 functions retain lowering: 152 calls + 52 addresses; 0 LLVM-validity losses | Every source-site status unchanged; existing 8-function global-storage suite passes, adding 0 trust tags |

The nine repaired pairs involve four prototype families used at 15 sites in 14
scheduler functions. Native BTF 59,718→59,614 types (including VOID): 104 duplicate
encodings removed. The kernel comparator, nominal-ID policy, pointer contracts,
flags and budgets are unchanged. Differently named records, changed layouts,
qualifiers, tags and contract names still refuse. Fourteen address uses/nine
source-export refusals remain a separate unresolved group.

C++ `prepare_global_vars` now finalizes BTF on the existing product image path
**before** `resolve_btfids`; P must regenerate its image and bindings. Resolve IDs
against the finalized metadata. This check uses generated metadata from native
ELF 681c9eb89b3d; that ELF/boot image remains unchanged. No new KVM execution or
WK admission/closure result is claimed. Setup failures and a wrong-stage late
preparer diagnostic are retained and excluded from gains.

[Counts](SCHEDULER-BTF-FINALIZE-20261015-counts.csv), [all pairs](SCHEDULER-BTF-FINALIZE-20261015-pairs.csv),
[affected sites](SCHEDULER-BTF-FINALIZE-20261015-sites.csv), [all 159 functions](SCHEDULER-BTF-FINALIZE-20261015-functions.csv),
[diagnostics](SCHEDULER-BTF-FINALIZE-20261015-diagnostics.csv).
Raw: `results/sc-dispatch-btf-dedup-20261015/` (compressed commands, exact
kernel comparator, frozen compiler/controls and generated native BTF).
Canonical IR/BTF/images borrowed, never copied; no full/module batch.
