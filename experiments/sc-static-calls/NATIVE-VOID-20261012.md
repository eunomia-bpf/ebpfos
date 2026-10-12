# Original void inline boundaries

Raw: `results/sc-native-void-20261012/` (compressed, retained).
[Key CSV](native-void-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Restore complete zero-argument void inline source frames; register original IRQ-disable body | `play_dead_common`, scoped; WK pending | 56 host checks; five original frames restored, three callers emit BPF |
| Bind the exact destination of existing atomic32/64 descriptors before load | Same admission, counted once | Identical original object admits with its source-derived row and rejects with an empty table; 36 existing and seven malformed-footprint controls pass |
| Keep stock destructive permission and native import filtering | 0 separately credited | Valid IRQ-disable caller admits; missing `CAP_SYS_BOOT` and ordinary imports reject |

The original source checksum, void prototype, full instruction graph, effects
and nonescaping intermediate values must match the retained native body.
Surrounding caller instructions remain compiled. Linux 7.1.8, LLVM 18.1.3,
four-vCPU/1-GB KVM; image `dc5a222794d4`, kernel `f48f3ed6b`, fifteen imports,
unchanged configuration and verifier limits. No BPF execution or new KOperation.

The first guest preserves three failures: missing write authority and unresolved
real spin-lock slowpaths. The corrected guest passes all five checks; the named
original verifies at 13 processed instructions. Idle VERW/MONITOR/STI/HLT,
the four delay regressions and APIC's eBPF target sets remain open.

WK handoff: `.build/sc-native-void-20261012/image` with its frozen native list,
matching libbpf and original inline template. The current image authority table
precedes inline atomic lowering; WK must measure integration of this exact
destination row. No full run or closure gain is claimed; queued images stay fixed.
