# BusyBox CR4 dependency bulk

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Bulk BTF registration of original `cr4_update_irqsoff` | 0; source caller clears this dependency | No native-entry tests; registration boot and paired source-caller KVM loads |

WK `184705Z`: `fpu__init_cpu_xstate` blocks **841 overlapping BusyBox closures**; P-owned admission losses **0**. All **214 declarations** processed: **157 registered / 57 unavailable**, with every unavailable entry in the [key CSV](native-cr4-update-20261013.csv). Linux bodies and verifier checks remain unchanged. The same source input gains one checked import (6→7); source and canonical checks compile in both arms.
On image `4c2f896b38d4`, registration succeeds; the paired source load advances from ordinary `cr4_update_irqsoff` to missing caller BTF for `__tracepoint_write_msr` (image VAR 30394 exists, caller VAR absent). The canonical control retains its ordinary `__do_trace_write_msr` dependency; canonical after-arm admission was not measured. No Linux caller executes. V: next source stop is an extern binding, not a CR4 scalar access.
Compressed raw `results/p-native-cr4-update-20261013/` retains bulk failures, fixed-input checks, actual BTF readback, corrected setup diagnostic and two owned 240-second KVM guests (power-off/reclaimed). WK handoff: `.build/p-native-cr4-update-20261013/image` and `.build/p-native-cr4-update-20261013/source-units/xstate.native.bc` before source linking. One native relink; no new KOperation or separate whole-image eBPF batch.
