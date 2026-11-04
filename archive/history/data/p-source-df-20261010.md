# Extraction checks retain a source C direction-flag ABI

Recorded from `results/p-source-df-20261010/` during active P compiler work. The [source scope](p-source-df-20261010.source-scope.csv) identifies the parent revision, owned C++ overlays, canonical inputs read in place and diagnostic-only scope. The candidate retains a proved C direction-flag contract through unit extraction; non-C, custom calling convention, naked/register-ABI, missing-debug and explicitly set-state inputs remain distinct from normal C or restored clear state.

[Diagnostics](p-source-df-20261010.diagnostics.csv) preserve an initial control assertion requiring an exact printed declaration, then corrected extracted-source controls that accept LLVM's additional declaration attributes while checking fastcc. The initial failure is test text matching, not a measured DF-value failure. Selected real vsyscall/capability bodies still report lost DF knowledge across named source calls and unmapped assembly. No stock load, native/eBPF differential execution or gain is printed here. Current assessment: the [machine-flags lesson](../../lessons/machine-flags-and-atomicity.md) still requires source machine state, not just returned integers. The producer's full transformation, terminal compilation and stock assessment remain pending; raw is held.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
