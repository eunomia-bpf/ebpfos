# WK typed-store image preparation is a protected host-build record

Indexed from `results/wk-typed-store-image-094d11884/` without inspecting its payload. The pushed [WK preparation report](../../wk-runs/wk-typed-store-image-094d11884.md) and [published host extract](wk-typed-store-image-094d11884.published-host-preparation.csv) preserve the committed generic kernel pin, build/configuration/queue state and actual host recipe. The build uses a committed kernel archive to exclude the shared checkout's private test-fixture changes without overwriting them. Canonical IR/BTF/images remain referenced in place; the report identifies the copied configuration separately.

At the published report's observation window the image is building and no controller request is installed. LLVM 18 and the existing global-function pahole/Kbuild recipe are host preparation. A ready build would still be distinct from a real KVM admission or execution result. The intended controller change follows the current stock arm's named-verdict publication and fresh compilation against new image-local BTF; numeric descriptor bindings cannot be reused across images.

Current assessment: this establishes no L1 verdict, closure, compiled kernel execution, boot or BusyBox result. The [measurement-cohort lesson](../../lessons/measurement-identity-drift.md) remains relevant to any later paired comparison. DA copied only the producer's small committed CSV, never raw WK data or canonical assets. Active WK payload is excluded from inspection and deletion; later build/controller outcomes belong in its producer report.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
