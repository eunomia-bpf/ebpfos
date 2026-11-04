# Nominal local aggregates and layout-update obligations

Canonical `20261006-2d3e88d9f` original LLVM18.1.3 IR and saved raw BTF. Read-only analysis; no source admission or switch executed.

**3,663/10,399 debug aggregate variables match a unique complete BTF record; 6,736 remain unresolved.** Matches occur in 2,156 functions and 659 root layouts. 196,469 pointer variables are excluded; a pointer declaration alone does not embed the referent.

Joining the prior access and by-value containment census adds 2,444 direct function/layout pairs. Propagating through containing layouts adds 3,909 potential type-update pairs across 1,907 functions beyond the earlier containment-expanded users. These sets cannot certify a drain or live-object inventory.

## Matching and limits

C++ reads debug declare/value/assignment locations (including inlined variables) inside each containing LLVM function. It matches complete source record tag/name/size, all declared member names/offsets, nested type geometry and integer encoding against BTF; multiple complete matches stay ambiguous. Qualifiers and typedefs are stripped for layout comparison. Pointer members require nominal referent agreement but do not add referent-layout users. Array variables contribute their by-value record element; the element count is not a live-object census. Enum, bitfield, function-pointer and multidimensional-array members are outside this subset. Anonymous root tags, missing/incomplete declarations and unsupported geometry remain unresolved. No folded LLVM record spelling is used.

Debug value records can describe fragments in registers, undef locations or optimized-out values. A match is a potential compilation/quiescence obligation, not proof of an actual stack allocation, escape, live reference, extent, ownership or liveness. Missing debug locations, erased layout constants, assembly and unrecognized source types remain gaps. An unchanged layout must not be selected merely because these conservative lists contain it. Neither previous nor additional users may be excluded without resolving the real change.

## Largest additional potential update sets

| Changed BTF declaration | Direct local functions | Additional functions after containment |
| --- | ---: | ---: |
| struct trace_event_buffer (55065) | 208 | 208 |
| struct pgprot (48657) | 121 | 91 |
| struct timespec64 (54817) | 107 | 83 |
| struct __va_list_tag (28489) | 85 | 82 |
| struct fd (40425) | 76 | 76 |
| struct  (10952) | 0 | 48 |
| union  (10953) | 0 | 48 |
| struct msr (46528) | 2 | 48 |
| struct msr_info (46540) | 46 | 47 |
| struct kernel_siginfo (44662) | 47 | 46 |
| struct  (1049) | 0 | 45 |
| struct  (1050) | 0 | 45 |
| struct  (1051) | 0 | 45 |
| struct  (1052) | 0 | 45 |
| struct  (1053) | 0 | 45 |
| struct  (1054) | 0 | 45 |
| struct  (1055) | 0 | 45 |
| struct  (1056) | 0 | 45 |
| union  (1057) | 0 | 45 |
| struct  (1058) | 0 | 45 |

The original `results/m2-local-layouts-20261007.tar.gz` contained all per-function variables, complete matches/unresolved declarations and joined obligations; raw was removed after [its analysis and key CSV](../../archive/history/data/m2-local-layouts-20261007.tar.gz.md) were pushed. Prior access/containment:`results/m2-code-copy-census-20261007.tar.gz`. Stock source admissions and complete subsystem/switch counts remain those in [STATUS.md](STATUS.md).
