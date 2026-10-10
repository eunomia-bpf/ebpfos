# A real caller reaches the jump limit after live-result ABI repair

Recorded from `results/v-live-result-callers-20261010.tar.gz`, compressed by its producer. Frozen normal WK stages retain real `fill_from_stack` and `arg_join_imprecise` bodies and callees, changing only the already-pushed live integer-result BTF plugin. LLVM 18.1.3/BPF v3 and C++ libbpf run a scoped before/after stock KVM load on canonical Linux 7.1.8 #10 with four vCPUs and unchanged limits. [Commands](v-live-result-callers-20261010.tar.gz.commands.csv) preserve actual stage/load orchestration.

[Executable sections](v-live-result-callers-20261010.tar.gz.sections.csv) are byte-identical across variants. [Stock outcomes](v-live-result-callers-20261010.tar.gz.stock.csv) retain the baseline aggregate-return/prototype rejection and repaired variant's later rejection at the unchanged jump limit. Processed work differs, neither independently admits, and the caller never executes. This is a failure transition; identical bytecode does not imply identical verifier behavior when BTF changes.

Current assessment: the [producer report](../../../experiments/v-verifier/LIVE-RESULT-CALLERS-20261010.md) retains the remaining caller barrier and pending containing WK delta. Earlier actual-callee differential execution remains separate evidence and was not rerun. This run adds no compiler rule, loop repair, pointer/write permission or complete caller execution claim.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
