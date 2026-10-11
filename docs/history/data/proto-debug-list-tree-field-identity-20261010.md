# Debug source types: interrupted writer-identity diagnostic

Raw: `results/proto-debug-list-tree-field-identity-20261010/`.

A read-only C++ LLVM 18/libbpf diagnostic selects list/tree store sites from the [published native writer experiment](proto-list-tree-writer-phases-20261010.md). Canonical IR/BTF are read in place. It follows constant address offsets to dominating source debug values in active inline frames and compares source record/member identity, size, offset, width and pointer depth against original BTF. No compiler transformation, BPF code generation, verifier load or KVM execution is performed.

The [attempt extract](proto-debug-list-tree-field-identity-20261010.attempts.csv) preserves two different interruptions. The first host analyzer was explicitly stopped after lazy metadata loading continued for several minutes; its process return is -15. The second driver/analyzer session disappears without an exit record or `analyze.gz`; its cause and process status are unknown. Neither is a source or verifier rejection, and process loss alone supplies no OOM attribution. A subsequent source snapshot intends eager metadata with lazy bodies, but a source fix is not a completed run.

The [partial sites](proto-debug-list-tree-field-identity-20261010.partial-sites.csv), [source claims](proto-debug-list-tree-field-identity-20261010.partial-claims.csv) and [partial coverage](proto-debug-list-tree-field-identity-20261010.partial-coverage.csv) retain observed rows separately by attempt. They show cases where LLVM's equal-layout record spelling differs from a source debug identity, including hlist pointer-to-pointer fields and a source `hlist_bl_node` outside the original target records. Other rows remain unavailable, conflicting or outside the intended source scope. These are candidates from interrupted output, not complete coverage of the selected set. Truncated rows, where present, remain explicit rather than being filled in.

Source field recovery alone establishes neither pointer validity, write authority, source construction/publication phase nor whole-image writer completeness. The [existing field-identity lesson](../../lessons/llvm-gep-layout-is-not-source-field-identity.md) records the recurring LLVM record-sharing trap. The current conclusion is limited to recoverable partial host observations. Final diagnostic coverage and the producer's completed assessment are pending, so this raw remains under a documented review hold.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
