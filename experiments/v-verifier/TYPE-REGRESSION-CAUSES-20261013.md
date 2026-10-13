# Type regression causes

Readback uses WK `20261012T212637Z`'s saved verdicts and nine saved compiler
inputs; no original body was reloaded. [Key data](TYPE-REGRESSION-CAUSES-20261013.csv)
and compressed raw `results/v-type-regression-causes-20261013/` retain the evidence.

| Rule / required producer | Functions newly admitted | Differential test |
| --- | --- | --- |
| Checked container arguments, already pushed | Pending containing WK | Existing 2,048 separate-native pairs, zero differences |
| Real nominal input for `context_equiv`, `shmem_match` | 0; WK's byte-map caller fails the non-null BTF contract before body validation | Program-local allocation control rejects; 256 native cases, zero BPF executions/pairs |
| Native `__get_user_{1,2,4,8}` register interfaces | 0; nine native-set callers retain unbound two-result assembly declarations | Saved LLVM 18.1.3 codegen failures; no new execution |
| Typed pointer producers in `find_mergeable_anon_vma`, `__device_links_queue_sync_state` | 0; returned/loaded addresses remain scalar | Saved WK verdicts; U's pointer phases remain required |

The allocation control guards NULL and successfully obtains a program-BTF
`rb_node` from `bpf_obj_new_impl`; the compiled global call then rejects at
instruction 12 because it requires the kernel-BTF `rb_node`. Equal name and
layout do not establish that nominal identity. This is a negative KVM control,
not a completed differential. The separate native Linux guest completes all
256 cases. No verifier changes or production candidate follow.

The nine syscall/exec/native callers listed in the CSV need the native assembly
boundary and its actual value/fault ABI (P/SC); integer aggregate-result packing
cannot implement an absent callee. `__x64_sys_sysinfo` likewise forwards a user
destination to the old REP interface; P's pending `raw_copy_to_user` boundary
owns that cause. Buffer forwarding and identity-table rules remain pushed and
await WK. No new KOperation, full-image batch, canonical input copy, or admission
claim was made.
