# User-address contracts

Raw: `results/v-user-address-contract-20261012/`; [key CSV](USER-ADDRESS-CONTRACTS-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Emit source user-address contracts independently of buffer/count inference | Original gains pending WK; generic `user_value` changes from unsized caller failure to independently admitted | 2,048 separate-native KVM observations, zero differences; 1,817 distinct observations |

Six actual WK configuration, time-conversion and buffered-I/O bodies gain the missing address tag with unchanged instructions. This addresses part of WK's 126 unsized-argument failures; other buffer bounds and dependencies remain. Twenty-three description cases, 29 register-role cases and fourteen existing user-storage cases pass. Closed storage keeps its word ABI; mixed domains, unknown annotations and retained nonnull promises are excluded. Linux's no-delete-null-pointer-checks flag drops the tested C nonnull attribute, so that negative checks an explicit retained LLVM promise.

The same-image old rule rejects the representative. The candidate admits both globals at 1,659 processed instructions; direct dereference and kernel-context-pointer substitution reject without BPF execution. Native Linux runs separately. Final compiler output is byte-identical to the executed bitcode. No kernel change, new KOperation or whole-image run; original admission gains remain WK's measurement.
