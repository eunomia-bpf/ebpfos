# Native-call witness repair

| Rule | Functions advanced / newly admitted | Differential test |
|---|---|---|
| Preserve checked native calls through O2 and MC CALL materialization | Advanced 3; restored 2 compiler regressions; lost 0 in the three-body replay. Admission pending WK. | One generic return/store family: 200,000 KVM guest userspace pairs, 0 differences. |

`dequeue_pushable_dl_task` lost one `rb_erase` call attachment when O2 merged
calls. `sched_dl_do_global` and `show_state_filter` gained unmarked
`preempt_schedule_thunk` calls from assembly lowering. Equal call-site string
attributes survive LLVM 18's merge; arbitrary instruction metadata does not.
NativeSet and the existing native-call producers now carry that witness.
Restoration requires the original marked declaration, matching native/BTF IDs
and supported direct-call ABI. Forwarder redirection clears both attachments.
The 32 retained frontier units get no declaration-only recovery.

[Replay](replay.csv), [instruction bytes](instructions.csv),
[controls](checks.csv), [legacy frontier](legacy-frontier.csv),
[identities](identities.csv). The focused replay uses WK's frozen `bba4e9f46`
source plus these changes, recorded pipeline and original three input hashes.
The 87/229/110 BPF instructions are byte-identical to code generated from WK's
actual final units. The generic family remains seven instructions. This rule
adds zero executable instructions; it is no timing or whole-call speed claim.
Original verifier admission, closure and activation remain WK/RT work.

Raw `results/p-native-call-witness-20261016/` contains compressed commands,
pass logs, emitted units, code, inventories, diagnostics and KVM serial/output.
The family runs as guest userspace, not as original scheduler bodies. A producer
control first lacked `EBPFOS_NATIVE_SET`; the corrected run checks all 103
existing producers. WK retired its completed build during replay; compiler
rebuilds use the same frozen source and borrowed kernel headers. No canonical
IR, BTF or image was copied. No new timing study or whole-image batch ran.

After `19a63dea9` was pushed, retired this step's raw output, temporary compiler tree and scratch directory: 1538 files / 126803968 allocated bytes; zero active readers. [Removal record](retirement.csv).
