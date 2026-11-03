# Typed callback targets across BTF namespaces

## Question and generic repair

Can an already bound Native function address keep its callable identity at every typed callback use, without granting a data extent or a provider-effect guarantee?

The compiler previously replaced Native function address operands with scalar const-void symbol relocations. NativeSet already records the actual function and prototype from source and matching-image BTF. The shared address importer now retains a typed FUNC relocation for pointer uses carrying that binding. Explicit integer-address operands keep the scalar relocation. A translated original entry gets a separate Native declaration; compiler-private BPF definitions and direct call operands retain their existing treatment. Parameter names, annotations and lexical scopes survive the declaration copy.

The verifier previously compared callback prototype IDs by identity. That works within one BTF namespace, but cannot compare a resident Native FUNC with a matching compiled callback interface. Native/global callback arguments and callback fields now use the existing shared callable-layout and argument-requirement decoders. A resolved target cannot erase stronger argument requirements; nullable inputs and qualifiers remain checked. Callback fields require callable values rather than data-pointer casts.

All existing destination authority, read-only, address-space, ownership, reference and RCU checks remain. No function-specific rule or annotation was added. Nothing is inserted on an ordinary call path. No function changes to Native, and no prototype is marked as a complete Native-effect provider. Bare-prototype callx visits retain the existing unproved flag and publication restriction.

## Setup

The fixed selection contains every original canonical root with either the unsized FUNC_PROTO argument rejection (212), or the non-NULL trusted callx-target rejection (98): 310 roots, selected before the repair. This is the whole direct callback-rejection cohort, not every latent callback dependency in the reachability plan and not a whole-image coverage run.

Both compiler arms use the same frozen linked IR, source type image, lowerer, backend, Native object and providers. Census binaries came from the same captured preprocessed translation unit, varying the shared address-import function. Binaries remain retained; rebuildable preprocessing outputs were retired. The code is in the shared production importer, not a separate compiler.

Matched minimal kernels use the original Clang full-LTO configuration. The source/image layout check passes. The only changed semantic compilation input is verifier.o; link, BTF, kallsyms and timestamp outputs also regenerate. Earlier configuration-mismatched attempts offered no loads and receive no outcome credit. The ordinary exporter tries normal verification first and records the deciding tier. Generated helpers add no canonical count.

## Whole-cohort result

| Outcome | Before | After |
| --- | ---: | ---: |
| Verified | 7 | 7 |
| Trusted | 303 | 301 |
| Pipeline failure | 0 | 2 |
| Native | 0 | 0 |

**Newly verified: 0/310. Lost verified: 0.** All 310 roots were attempted in each arm; 308 have paired normal tier verdicts. The earlier compiler-only replay on the retained kernel was also 7 -> 7, with three preexisting binding failures in both arms. These results do not demonstrate a milestone M2 increase.

The two pipeline outcomes are acpi_ev_install_space_handler and acpi_install_notify_handler. Their BPF objects are byte-for-byte identical between compiler arms. The candidate LTO kernel no longer has the recorded private name _acpi_module_name.18940; its generated suffix moves to .18945. Normal verification rejects the source-BTF extern in both arms, and trusted fallback then fails on the stale private name in the candidate. This is a replay binding limitation, reported rather than hidden or repaired with a name exception. The original callback report already identified this private-symbol family.

Largest remaining outcomes are 116 Native-call contracts, 96 callback metadata/target failures, 45 pointer-provenance failures and 34 source-extern failures; the full per-root before/after table is class-results.csv. Four prototype failures, three bounds failures and single context, register-initialization and argument-width failures remain. Clearing callback type identity does not establish dynamic target, registration, provider-effect or lifetime protocols.

## Focused validation

Nineteen host import/address controls pass, including Native declarations, original definitions, aliases, mixed pointer/integer references, absent/zero bindings, parameter annotations and definition-only debug flags. They run through the existing registered AOT packaging test.

The paired real KVM test passes 36 loads: 16 deciding controls plus malformed-object continuation in each arm. Matching resident Native addresses at a compiled callback argument and a typed callback field change from trusted to verified: focused deciding controls 5 -> 7/16. Wrong prototype and const mismatch, data-pointer casts, nullable-to-nonnull transfer and code-byte reads remain rejected; literal NULL and explicit integer addresses retain their behavior. Stack callback controls pass. The existing source/BTF field tool derives destination permission independently of the stored-value check. These are fixture results, not canonical gains. Kernel checkpatch reports zero errors and warnings.

## Limits, next mechanism and cleanup

This step preserves typed targets and modeled argument/publication checks; it does not close erased void-pointer registrations, mutable global callback target sets, unmodeled module lifetime or indirect provider effects. The conditional 21% reachability scope is not delivered by this result. No claim of baseline-wide preservation is made beyond the fixed cohort and focused controls.

V and this C step produced no new canonical admission. Following the coordinator's gain rule, the next repair switches to T: returned-value ABI and provenance, while the open C protocols remain explicit dependencies. Native-call contracts and pointer provenance remain with their owners.

Reclaimed **802086912 allocated bytes** since switching to C: 3526656 from superseded variadic trial outputs, 14331904 from consumed preprocessing, and 784228352 from the completed kernel build and superseded trial image. Live file users were checked. Frozen IR, source/native inputs, both final kernels and BTF images, prepared objects/frames/pools, compiler binaries, receipts and summaries remain. This excludes the earlier variadic cleanup already recorded in that experiment.

A stale SSH wait obscured a completed build. The local Windows Tailscale client then reported offline/logged-out after a control-plane TLS failure. Access resumed through the existing Cloudflare lab/G10 route into the same Workspace container; no Pi, host power action or Workspace restart was used. Ephemeral test tools were restored within that Workspace using its existing environment.
