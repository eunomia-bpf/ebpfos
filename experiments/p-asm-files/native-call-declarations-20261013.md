# BusyBox native call declarations

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Boolean source-object/register ABI regression | 0; canonical preparation restored | Boolean import + four graph/type refusals pass |
| Missing native `void()` declaration from MC relocation and image BTF | 0; two source-profile CALL sites bind | 15 caller-binding controls pass; no native-entry differential |

Priority before selection: WK `140427Z` lists `do_arch_prctl_64` and both preemption thunks at **841 overlapping BusyBox closures**; P-owned admission losses 0. The prior bulk boolean entry exposed an inline-frame width abort; matching C debug/BTF boolean encodings now permit LLVM `i1` without changing the exact graph checks. The actual canonical body prepares again, but differing frames, DF and CPU-storage requirements remain. The source-profile body clears both CALL sites and stops at GS `current_task`; neither body emits or admits.
The rule declares only missing registered `void()` targets with a unique image prototype and MC CALL relocation on the full-width RSP constraint surface. Existing code checks instructions, effects, DF and stack identity; no new lifting/KOperation/verifier rule or manufactured stack result. Concurrent `f90f92f86` captured the shared hook without its new header; this commit supplies the verified dependency and retains V's changes. [Key CSV](native-call-declarations-20261013.csv).
Compressed raw `results/p-native-call-declarations-20261013/` retains the initial failures, 20 final host controls, paired frozen compilers, source/canonical checks and publication-gap evidence. No guest or full batch was started. WK handoff stays `.build/p-native-core-boundaries-20261013/image`, SHA `278cb70f36ce` (207 declared / 150 registered / 57 unavailable); full-run effect pending.
