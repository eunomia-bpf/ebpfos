# BusyBox scalar extern metadata

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain source VAR metadata through the existing checked scalar-read interface when unused pointee graphs are incomplete | 0; xstate caller clears its VAR binding | Paired actual-caller KVM loads; LLVM instructions unchanged; no native-entry tests |

WK `184705Z`: `fpu__init_cpu_xstate` blocks **841 overlapping BusyBox closures**, P-owned losses **0**. The shared read-use check accepts only constant-offset scalar loads with matching enclosing field layouts; pointer reads, escapes, writes, atomic/dynamic/cross-field reads require the existing full-graph metadata path and receive no new import. **21 new / 33 existing host controls** pass; the same original source body and seven native imports compile in both arms. [Key CSV](native-extern-members-20261013.csv).
Same image `4c2f896b38d4`: caller VAR absent→75, image VAR 30394 unchanged. Paired source loads advance from `__tracepoint_write_msr` metadata to the real `do_trace_write_msr` dependency, still before verifier checking; no caller executes or newly admits. SC/V: compile the real trace callee/dispatch; canonical WK lists its trace counterpart on the same 841-path class. No new native registration, lifting, KOperation or verifier change.
Compressed raw `results/p-native-extern-members-20261013/` retains complete compiler baseline plus header changes, plugins, source input, controls, actual object/image readback and the owned 240-second KVM guest (power-off halted; host reclaimed). WK handoff: `.build/p-native-extern-members-20261013/source-unit/native.bc` before source linking; no separate whole-image batch.
