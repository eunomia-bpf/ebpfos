# Scalar extern binding — scoped readback

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Actual allocated VARs and complete scalar `.ksyms` reads | 0; 3 original callers clear extern opening | 20 host safety controls; 3 matched KVM load pairs; no execution |
| ELF-backed global BTF generation | 0; registration passes, 234 previous VAR names retained | Same image/config and prototypes; no native-entry differential |

WK handoff: `.build/p-native-global-reads-fixed-20261013/image`, SHA `f8f116a8505e`; 200 declared / 143 registered / 57 unavailable, unchanged. No new KOperation, verifier rule or budget.
Actual stops: `x86_perf_event_update` retry loop (U); `text_poke_early` nullable buffer arithmetic and `__static_call_update_early` unsized argument (V). Instruction graphs unchanged. Current BusyBox blocking count **unestablished**: the earlier 838 was reverse source-graph reach. This cohort stops; take only WK-ranked BusyBox extern/native-boundary work next.
Raw: `results/p-native-global-reads-20261013/`; [key data and 578 allocation refusals](native-global-reads-20261013.csv). Native image metadata comes from original ELF/DWARF; invalid/ambiguous allocations remain unavailable. The first malformed-BTF image, stale-ID loads, corrected image and final compiler source/objects are retained compressed. Four owned 240-second KVM guests powered off and were reclaimed. Whole-image admission remains WK's run.
