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

Image relinking must validate a surviving witness against the **old** image before rewriting native records, then replace its numeric IDs with the new checked IDs. Merely rewriting instruction metadata leaves the string stale; retaining an invalid old string can accidentally match future IDs. Compiler-created imports must use the same marker API. The [transport completion/CSVs](../../experiments/p-asm-files/native-call-transport-20261016/analysis.md) reproduces four failing transport cases and two importer cases, then passes all18 controls and54 existing linker controls. Eighteen actual iterator bindings move to the new image with byte-identical ELF and no new admission credit.

The [October 19 checked-alias repair](../../experiments/u-imports/checked-alias-contracts-20261019/analysis.md) finds the same logical-import distinction in object-contract forwarding: source aliases and declarations may have different metadata nodes and source names while the checked native function/prototype key agrees. Reusing `checkedNativeCall` at both discovery sites recovers both U-labelled IPI-forwarder regressions in matched KVM, with unchanged original bodies and write tables. Wrong keys and inconsistent metadata still refuse in 28 host controls per arm; explicit untrusted source contracts stay unchanged. The separate read-only CPU-mask differential matches 2,048 complete records and does not execute those IPI bodies.

The [whole V alias subgroup/CSVs](../../experiments/v-verifier/ENTRY-OBJECT-ALIASES-20261019/analysis.md) applies that landed rule to all26 direct-argument alias forwarders in953 saved scalar-only-pointee failures. Four advance and `simple_inode_init_ts` recovers complete admission on its identical cached input. Re-import makes the declaration name its generated provider while the call keeps the original source spelling;node equality is not import identity. All26 writer tables retain. Two stronger nullable object interfaces add one NULL guard each through the existing checker. The recovered inode still has an entry ABI refusal;130 VT control calls and384 matching readbacks do not execute it. Keep body admission,entry ABI and actual executions separate.
