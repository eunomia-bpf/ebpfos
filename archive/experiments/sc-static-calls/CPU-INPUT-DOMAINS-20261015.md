# Current-CPU input domains

| Rule / group | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| Preserve qualified source inputs under the exact current-CPU selector | 463 writer/reader bodies;8 stores repaired across3 functions | 0 established; WK pending | 28 host controls and full object suite pass; baseline fails; KVM differential not run |
| Immutable receiver check, rule withheld | Complete123 indirect roots /186 calls /181 loads | 0 | No proved immutable source receivers |

**Unresolved stores551→543; no classification losses.** Unknown writer bodies
213→212: `perf_adjust_freq_unthr_context` loses its last ordinary store refusal.
`folios_put_refs` and `free_unref_folios` retain other effects. Two pointer loads
recover their source types; all202 call-field sets and every source operand agree.
The original GS reads, calls, input bounds, declarations and code transports remain.
A draft's allocator-store regression is repaired: a real embedded child's size
cannot replace the known parent's extent. Remote CPU offsets remain unresolved.

[Full comparison, ranks and controls](CPU-INPUT-DOMAINS-20261015.csv).
WK's source priority remains81 writer-closure roots, reaching1,529 CORE /
14,765 image /841 BusyBox functions (overlapping). Leading ops/static entries
are `tracepoint_func.func` and `tp_func_kmalloc`; no target set or admission
is declared complete by this scoped source check.

LLVM18.1.3; frozen compiler `cdfde9479`; borrowed IR `13a742eafa9b`, descriptor
`97a92b81cc8b`. Raw source/failed controls/paired output compressed under
`results/sc-immutable-domains-20261015/evidence.tar.gz`; no canonical input copied.
WK remains807/1,012 compiled, own-body/closure pending; preceding completed91/78.
