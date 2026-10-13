# BusyBox FPU callers: original object binding

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Bind an allocated original global used only as a whole-object argument to a checked native prototype | 0; libbpf extern barrier cleared | 25 new / 20 scalar host controls; equal executable LLVM graph; paired real caller KVM loads |

Priority before selection: WK `084455Z` lists save/restore boundaries at **839 / 838 overlapping BusyBox closures**, each blocking 613 waiting native-set callers. Both originals are already registered in image `9cd3b57d8af9` (201 declared / 144 registered / 57 unavailable); nine direct callers gain ten native sites (25→35), with no new entries or native-entry differentials.
The generic binding changes two scoped units' references to the original `init_fpstate`; allocated extent, full source layout and native pointee must match. It permits no direct reads, stores, offsets or escape. Nine paired compiler checks retain one emitted body and eight assembly stops, with no loss. V: the actual `fpu_reset_from_exception_fixup` moves from open `-95` to verifier `-22`, **“R1 must be referenced or trusted”**; binding does not supply trusted-pointer or dynamic FPU-state ownership. No rejected caller executes, new KOperation or verifier change.
Raw `results/p-native-fpu-callers-20261013/` contains compressed selected IR, frozen compiler, commands, controls and two owned 240-second KVM guests (power-off/reclaimed); [key CSV](native-fpu-callers-20261013.csv). LLVM 18.1.3 and the existing matching L1 image are used. WK full admission/closure effect remains pending at its next run boundary.
