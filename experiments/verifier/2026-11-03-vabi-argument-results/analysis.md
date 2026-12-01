# Argument-derived pointer results: checked borrowed provenance

## Question and mechanism

Can a global compiled function return an input-relative pointer without inventing a new pointer capability or lifetime? This T step adds a generic source-derived result obligation and verifies it independently. It follows the callback step in [the C report](../2026-11-03-vabi-callback-targets/analysis.md); it does not complete C or T.

The existing production code generator derives one automatic BTF declaration, `ret:arg:<formal>:<signed byte offset>`, when every source return has the same input origin and constant displacement. PHI/select joins must agree. Dynamic displacement, mixed origins, loaded pointers, local storage, cycles and unsupported ABI attributes produce no inferred obligation. This is contract derivation, not a tier filter: compilation and verification still decide the outcome. When the physical result is already a pointer but retained debug metadata uses the old scalar address view, only the source result type is restored from `ebpfos.source.value-abi`; current parameter metadata and executable instructions are preserved.

The verifier snapshots the typed input's identity and checks every callee exit against its exact origin, type flags, memory/BTF description, reference identity, stability and declared displacement. The state-pruning comparison retains this immutable witness so two same-typed inputs cannot merge into one origin. Calls transfer the caller's existing capability through R0, including native overflow-stack formals. Liveness propagates the same declared address relationship; the ordinary verifier must still prove it. Caller bounds, mutability, ownership and lifetime remain authoritative. Callback entries retain their existing separate protocol requirements.

The cold Native publication gate accepts only zero-offset identity results whose Native input and result designate the same qualified pointee layout. An interior/enclosing view requires a separate Native scope contract. This step adds no checks or wrapper to the ordinary execution path, no production function-specific annotation, no scalar-to-pointer grant, and no relaxed typed-store or lifetime rule.

## Setup

The paired replay attempts all 66 canonical roots originally classified `return_abi` on the passing Native49/AOT51 cohort. Selection comes from the recorded classified input, not from the functions this repair happened to describe. The frozen original source and Native49 type image are unchanged. Selected extraction, current census, production code generation, preparation and the shared KVM loader are used; no whole-image build or `tools.eval measure` ran.

[config.json](config.json) records the selected inputs, retained compiler pair, images, config and raw receipts. The current-main replay base is `3141033415d1d3d3c83f82564b35a98f869a1c4d`; kernel parent is `8207414f749aa4cf9f175aedc17ae03c624d1c5c`. Other workstreams advanced main during this experiment. This is a paired class replay on that shared current-main context, not a new complete rung or six-number measurement.

The source-resume recipe is the existing historical selected-extraction path at `b57832db7f0ec0c68e31843e0528c4bf5b42c2a9`, with the current shared runner and frozen lowering environment. Both production frontend binaries link the existing LLVM BPF backend. The pre-repair binary survived the container restart; its transient preprocessed source did not. Prepared objects, frontend binaries, kernel images, type images and all deciding load receipts are retained.

The tested shared kernel tree also contained preserved peer edits to `kernel/ebpfos/function_entry_slots.h` and `scripts/Makefile.btf`. They are excluded from this workstream's commit. This qualification matters for reproducing the exact tested build. The final source edit after successful execution only reformatted the cold publication block.

## Whole-class result

| Outcome | Before | After |
| --- | ---: | ---: |
| Canonical roots attempted | 66 | 66 |
| Verified | 1 | 3 |
| Trusted | 63 | 61 |
| Pipeline failures | 2 | 2 |
| Native | 0 | 0 |
| Scalar-only global return exit rejection | 52 | 42 |
| Native entry ABI publication failure | 1 | 9 |
| Source-extern refusal | 10 | 10 |

**Two newly verified roots: `get_filesystem` and `pci_real_dma_dev`. No verified root was lost.** All 66 roots were attempted in both arms; 64 have paired normal tier verdicts and two have paired pipeline failures. [class-results.csv](class-results.csv) contains every root and both raw and normalized deciding classes. [results.csv](results.csv) records the aggregate outcomes.

Of the ten cleared exit rejections, two verify and eight reach `-EPROTOTYPE` (-91) at the Native entry ABI gate. Those eight are real target-barrier progress, not eight admissions. The pre-existing entry failure remains, making nine total. Raw generic diagnostics label these -91 outcomes `no_diagnostic`; the report normalizes the deciding entry error to `native_entry_abi` without hiding the original class.

The 42 remaining exit rejections include other pointer return shapes and Boolean result handling. Ten source-extern refusals remain. The two pipeline roots, `dynptr_type_str` and `pnp_resource_type_name`, first report that the source BTF native extern requires the trusted tier, then fail trusted loading with -ENOENT. They remain explicit pipeline failures and receive no verified credit.

An earlier verifier-only replay already reduced exits 52 -> 42 but kept verified 1 -> 1, exposing ten entry failures after successful body verification. The final safe identity-only publication rule admits two; eight remain scoped refusals. Raw earlier and final paired receipts are retained separately. No broader interior-result publication is credited.

## Validation

The existing focused host item passed (1 item, 6.26 seconds). It checks inference, joins, negative origins/offsets, restored source result metadata, idempotence and unchanged executable IR. It extends the existing item rather than adding a host unit test.

The new registered argument-result KVM check passed against both retained images (24 actual loads: 12 per arm). Five controls were refused before and accepted and executed correctly after: borrowed suffix, forwarding, prefix, nullable identity and a native overflow-stack argument. Seven negative controls remained refused in both arms: wrong input, wrong displacement, local stack escape, invalid NULL relationship, out-of-bounds stack access, read-only write and conditional wrong origin. These explicit fixture contracts are proof controls, not canonical per-function annotations. Nonzero arithmetic controls state their nonnull input domain; the production derivation does not manufacture that domain.

The final focused run reports `1 passed, 1 deselected` in 32.35 seconds. The original read-only-result test is unchanged; its network-dependent control is not covered by this minimal CONFIG_NET-disabled image, so this report makes no full read-only-suite claim. Kernel build passed, source layout checks passed during export, and final checkpatch reports zero errors and warnings. Full `make test` was not run.

## Limits and next step

C's previously landed class replay remains verified 7 -> 7 / 310 and callx 96 -> 96; it was not rerun or newly credited in this T experiment. Registration, mutable callback protocols, effects and lifetime remain open. The move to T followed an unchanged C target count, not a zero-gain-only rule. Progress here is both 52 -> 42 target refusals and 1 -> 3 verified; both must be retained when these mechanisms compose on main.

T's remaining returned views and storage must compose with pointer/enclosing-scope owners and the Native effect owner. This patch does not take general Native effects, allocation ownership, storage binding or mutable callback dispatch. It establishes neither the conditional 21% freeze estimate nor a new M2 whole-image share.

## Resource cleanup

All owned builds, tests and replay jobs finished. A container restart at 22:21:54 UTC interrupted earlier attempts; Kubernetes recorded Error/exit 1, not a confirmed OOM reason. Existing Workspace recovery completed without a new service, resource change, reboot or credential mutation. Interrupted runs are not credited. Memory was checked before the heavy work, and kernel jobs were serialized.

Removed completed owned scratch `/var/tmp/vabi-return` after checking process references and prepared-input dependencies. This reclaimed 804708352 allocated bytes; an earlier completed owned scratch removal in this turn reclaimed 32768 bytes. **Total manually reclaimed this turn: 804741120 bytes.** Restart-lost files and earlier-turn cleanup are excluded. Reusable VABI inputs total 8.2 GiB, below 15 GiB; deciding receipts and named inputs remain. No other workstream's scratch was removed.

Published kernel implementation: `24aa2544afaef02ed26423131d099904ef644b19`, pushed before the parent gitlink.
