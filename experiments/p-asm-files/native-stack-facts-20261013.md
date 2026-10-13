# BusyBox returning-call stack facts

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain proved returning-stack facts on replacement call sites; reuse the existing CFG/SSA transport proof | 0; source `do_arch_prctl_64` newly compiles | One generic KVM call-transport differential: 8,192 cases / 0 errors; 15 host exclusions/controls |

WK `140427Z` ranks this caller at **841 overlapping BusyBox closures**; P-owned admission losses **0** before selection. Matching compiler arms preserve 20 effect calls and four stores; only four redundant RSP reads and one merged restore disappear. Stack observations, unknown calls and nonordinary ABI sites stay excluded. No new native entry, hardware lifting, KOperation or verifier rule; the same **210 / 153 / 57** image is used.
The actual caller and its original FS/GS-reader bodies emit together; its KVM load reaches the source global, then rejects at 29 processed instructions: **“R7 invalid mem access 'mem_or_null'”** at the original task-field store. V/U: incoming task nullability remains; no source NULL assumption is inserted and no Linux entry executes. The bounded family differential compares exact return values, call count/trace and untouched escape storage; it is not a Linux-entry execution proof.
Compressed raw `results/p-native-stack-facts-20261013/` retains both compiler arms, scoped original bodies, failed setup, controls and one owned 240-second KVM guest (power-off/reclaimed); [key CSV](native-stack-facts-20261013.csv). WK handoff: same image `.build/p-native-cpu-getters-20261013/image`, source unit `.build/p-native-stack-facts-20261013/source-unit/native.bc` before source linking, and the committed compiler rule. Full-run effect remains WK work.
