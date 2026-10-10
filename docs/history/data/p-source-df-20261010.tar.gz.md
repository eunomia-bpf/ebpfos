# Source C direction-flag facts survive extracted fastcc declarations

Recorded from `results/p-source-df-20261010.tar.gz`. The committed [assembly analysis](../../../experiments/p-asm-files/BATCH.md) and its source-direction CSV analyze this run. [Named source-function observations](p-source-df-20261010.tar.gz.source-functions.csv) preserve queried Linux inputs and prepared-unit barriers. Canonical IR/BTF remain referenced in place. LLVM 18.1.3, matched before/after source readers and frozen WK 162136 backend stages recover clear-direction state at affected assembly sites by preserving the original C ABI before debug scopes disappear. The extracted LLVM fastcc spelling alone does not grant that source contract.

The original bodies still stop at assembly requirements for linked register-ABI targets or CPU storage. Their scoped IDs change after extraction, so the named source observations retain identities rather than equating old/new numeric IDs. No original body reaches a stock load or execution, and this archive contains no whole-image run or attributed WK admission gain.

[Family summary](p-source-df-20261010.tar.gz.family-summary.csv) separately preserves actual CALL/LEA/RET representative scalar argument/result and proved stack-forwarding matches in native/BPF KVM. Canonical Linux 7.1.8 #10 supplies stock admission and separate native execution; BPF execution uses the retained L1 070ca0e24 image. The admission log processes 73 instructions at the unchanged one-million limit. Those representative outcomes exercise the CALL family, not the original user-access functions.

[Attempts](p-source-df-20261010.tar.gz.attempts.csv) retain the initial host assertion expecting an old fastcc declaration, initial metadata-lift refusal expectation that became an unexpected success, corrected frozen source controls and final direction controls. These are host preparation/control results, separate from guest admission and paired execution.

Current assessment: source C entry contracts can survive extraction without turning unknown or set DF into clear DF or supplying memory permission. The source functions remain blocked, and the leading later user-copy hub still requires its own user-access execution context. [Machine flags](../../lessons/machine-flags-and-atomicity.md) already records this source-ABI recurrence. No full-run benefit, general direction safety, native/eBPF coexistence permission or BusyBox progress follows.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
