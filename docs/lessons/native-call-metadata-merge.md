# LLVM call merging drops native-call metadata

LLVM 18 O2 merges two identical marked calls into one call but drops arbitrary
instruction metadata, including identical `!ebpfos.native.entry` attachments.
Equal call-site string attributes survive this merge. This is a compiler
transport fact, not a verifier contract.

WK's 20261016T000746Z scheduler cut exposed one unmarked `rb_erase` use and two
unmarked `preempt_schedule_thunk` uses. The latter originate in a separate
producer: lifting an MC-proved nullary CALL materializes a fresh LLVM call.
The marked declarations alone do not justify closing arbitrary ordinary uses.

Carry each already checked native import as a call-site string attribute;
restore its descriptive attachment only when the witness agrees with the
actual marked declaration and physical direct-call ABI. Clear both when a
call is redirected to a compiled forwarder. Leave absent, inconsistent or
unsupported imports open. The kernel still checks every real call and pointer
contract.

[Focused replay, family differential and instruction CSVs](../../experiments/p-asm-files/native-call-witness-20261016/analysis.md)
record three roots advancing with executable bytes unchanged, including the
two compiler regressions. The single generic return/store family matches in
200,000 KVM guest userspace pairs. This is not original scheduler admission or
in-place execution. Raw: `results/p-native-call-witness-20261016/`.
