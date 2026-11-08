# Core callback prototype comparison, completed archive

Raw: `results/sc-core-prototype-20261010.tar.gz`. [The source-effects report](../../archive/experiments/sc-static-calls/effect-prerequisites.md) analyzes this host-only experiment. It reads saved ranked WK field/target pairs and canonical BTF in place, without scanning linked IR or touching active WK raw. Clang/LLVM 18.1.3 builds the comparison reader. The candidate removes completed type pairs from the active recursion set but continues to reject recursive cycles.

The [named comparison CSV](sc-core-prototype-20261010.tar.gz.comparisons.csv) gives record BTF ID, zero-based field index, expected prototype, target, actual prototype and both match verdicts, as defined by archived `probe.cpp`. Baseline and candidate give identical results, including their rejected pairs. The saved checks say no product change, KVM run or whole-image run. This supplies no measured source recovery, verifier gain or authority to invoke a callback.

The archive also retains a CRLF CSV attempt and Git whitespace failures. [The published LF experiment CSV](../../archive/experiments/sc-static-calls/core-prototype-check-20261010.csv) retains its parsed comparisons; the reporting-format repair does not change prototype semantics. Its explicit `record` heading and the archived headerless selection format resolve the earlier extraction hold. The [original extract](sc-core-prototype-20261010.tar.gz.001.csv) keeps these failed reporting checks and other saved facts. This archive adds that evidence to the [earlier directory snapshot](sc-core-prototype-20261010.md); removal of the original directory by its owner is recorded without a DA freed-space claim.

The observations still describe this saved input, not today's compiler or a general recursive-type proof. This review ran no compiler or guest and copied no image, IR or BTF. Current storage, age and raw availability are in the [inventory](INDEX.md).

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
