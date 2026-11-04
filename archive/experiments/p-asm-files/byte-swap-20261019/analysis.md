| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Infer native scalar ABI for total byte-swap intrinsics | Advanced1 caller across3 ABI errors;admitted0,new linked0,lost0 in scoped controls;3 new bindings | 73,728 native/BPF record pairs in KVM,0 differences;out-of-bounds output rejected |

Raw: `results/p-byte-swap-20261019/`. [Matched22-body family](exports.csv):13→16 exports;all original bodies remain LLVM-identical. The rule accepts direct scalar16/32/64-bit llvm.bswap only;undefined operands,unknown calls,bundles,memory,context andshift/overflow obligations retain normal refusals. [9 new controls](controls.csv),[46 legacy controls](legacy-controls.csv),[one-header delta](code-delta.csv),[registrations](registered-exports.csv).

Same-source adjust_scalar_min_max_vals clears the3 byte-swap aggregate-return errors. Another return error remains;dynamic-stack errors16→19 keep it uncompiled. Both prior controls admit andlink/reactivate/restore:10 byte checks,[shared receipts](live/readback.csv). [Caller outcomes](callers.csv),[all named outcomes](outcomes.csv),[family](family.csv). No original-root equivalence ornew headline link is inferred.

[Native adapter instructions](machine-code.csv) contain direct swaps andtwo result stores,without original-body calls;cost is unmeasured. [Identities](identities.csv),[setup failures](setup.csv),[tested code](tested-code.csv). Shared source/verify/named pipeline;no whole-image batch,new KOperation,kernel/verifier/budget change. Canonical inputs borrowed. PoCs2/4 remain unaccepted.

The frozen four-column report reader rejects the family CSV as an assertion row;the shared explicit byte-output mode reproduces all6 whole native-equal logs ([reader](reader.csv),[setup](setup.csv)). This is extraction only;no execution orsource transformation reran.

After 5fc1cd7155 evidence push,retired 18473 completed raw/build paths/745656320 allocated path bytes (not net freed);0 open readers andall34 retained hashes pass. Keep the small122-binding image,affected caller and2 control payloads for the next ABI step;two P roots remain below3GB.

Retirement removed the frozen runtime source named by next-run metadata. Repoint that metadata to the shared runtime source andrehash all34 retained files ([repair](metadata-repair.csv));original execution identities andverdicts stay historical,with no guest rerun.
