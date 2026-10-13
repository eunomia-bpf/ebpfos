# BusyBox native caller status conversion

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Recognize left shifts that discard upper status bits before signed widening | 0; two original checked user stores now bind | 53 paired host caller-binding controls; no new instruction lifting or native-entry differential |

Priority before selection: WK `084455Z` ranked `do_arch_prctl_64` at 838 BusyBox closures; newly completed `140427Z` ranks it at **841**, with no P-owned admission losses. The generic rule accepts only fixed left shifts discarding all bits above bit 31, with no signed/unsigned overflow flags. Wide observations, status-as-shift-count and undefined shifts remain refused. The unchanged source status/data/stack transport and original native prototypes stay checked.
Five affected source callers receive paired compiler checks; the actual canonical `do_arch_prctl_64` is checked separately. Its marked native calls rise **6→8** (source-preserved cohort 39→41). None emits: CPU storage and the original preemption thunk's call ABI remain; no caller or native body executes, no guest or whole-image batch starts. V/SC: both preemption thunks block 841 closures and are the next native-boundary handoff, with their original `void(void)` declarations.
Compressed raw `results/p-native-segment-callers-20261013/`; [key CSV](native-status-shifts-20261013.csv). Frozen WK tools retired mid-check: 24 matching binaries are recovered, the assembly plugin rebuilt from WK's recorded `cc99036a` source with its complete include tree, and the same pair used in both arms. Current native image `9cd3b57d8af9` is unchanged; WK full effect remains pending.
