# A later scalar NULL check does not protect an earlier bulk operation

The [94-name matched check](../../experiments/v-verifier/ENTRY-BULK-NULL-20261019/analysis.md) found that the NULL pass visited scalar memory operations and GEPs but skipped LLVM memory intrinsics. A leading memset or memcpy could therefore access a nullable pointer before a later scalar check. Fifteen functions pass that first NULL stop after fixing the ordering;three complete loads and native entries newly pass,with no admission losses.

The C++ pass now treats both transfer operands and the memset destination as memory uses. For unknown lengths,it separates the zero-length no-access path before checking pointers. A literal zero length must accept NULL or undefined addresses;guarding every memory intrinsic unconditionally would change that behavior. Existing source proofs avoid redundant guards,and the ordinary verifier still checks all bounds,types,stores and resources. Fourteen compiler controls include zero,NULL,undefined length,overlap,inline and atomic forms,and unchanged repeat application.

Admission and linking do not establish execution. The three new entries have zero observed calls;the successful public BPF workload witnesses a separate core verifier entry. The containing WK compiler delta and the new entries' differential remain open.
