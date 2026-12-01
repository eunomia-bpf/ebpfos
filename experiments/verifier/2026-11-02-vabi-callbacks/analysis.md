# Typed Native C callback arguments

## Question and fixed cohort

Can Native C callback parameters retain their callable prototype instead of
being refused because a function prototype has no data size?

The reference remains the passing Native49/AOT51 image, with **2,042 verified
C definitions of 21,236**, including 1,753 BTF-prototype and 2,638 variadic
first rejections. This experiment does not remeasure that image or change
those six-number records. The preceding opaque-pointer and 16-root variadic
replay is recorded in [the previous VABI report](../2026-11-02-vabi/analysis.md).

The selection includes **all 212 canonical roots** whose retained passing
classification is `btf_prototype` and whose cause contains
`reference type('FUNC_PROTO ') size`. This predicate, applied to VERIFY's
passing-cohort association, is fixed before candidate loading. The first 32
roots established the repair; the remaining 180 extend the same comparison.
All 212 source definitions compile and prepare successfully.

The production source extractor and retained compiler recompile only these
frozen Native49 LLVM definitions. Census packaging, original source-constant
providers, constant-pool preparation and VERIFY's original-verdict exporter
produce real KVM loads. The constant provider contains globals only, with no
native function bodies. Both kernel arms receive identical prepared BPF
objects, frame plans and pools, using the automatic verified-then-trusted
loader path. Original loads own the verdict; diagnostic retries supply only
rejection evidence. Canonical roots are counted separately from generated
helpers and aliases.

The baseline and candidate are incremental builds from the same retained
Kbuild outputs. The candidate rebuilds `btf.o` and `verifier.o` plus generated
link/BTF/timestamp/boot artifacts. Saved baseline sources, both kernel images,
full selection and exact plans are named in [config.json](config.json).
Compilation uses two workers; each load guest uses 2,048 MiB. No whole-image
AOT build or `tools.eval measure` runs.

## Generic repair

Kernel commit `411bfe1cf0b151506fdd7e27148220b4816f457d` preserves a Native
`FUNC_PROTO` parameter as a typed callable register, including its original
BTF namespace, full prototype, nullability and address-space flags. It grants
no data extent or provider effects. Native calls and compiled globals share
one existing callback-type check, including arguments passed on the Native
stack. Data pointers, incompatible prototypes, forbidden nullable values,
unsafe address spaces and invalid lifetime states still fail. A callable
cannot become readable data by a cast or NULL check.

The rule applies to every qualifying parameter. It adds no function-specific
annotation, runtime instruction, helper call, native-tier transfer, typed-store
exception or provider contract. Native-call memory/effect contracts remain
VERIFY's work.

## Matched results and successor failures

All 212 roots were offered to both kernels. **209** have normal load verdicts
on both arms; **3** encounter the same native static-symbol binding failure
before verification on both arms.

| Outcome | Before | After |
| --- | ---: | ---: |
| Matched roots with BTF-prototype first rejection | 209 | 4 |
| Of those, unsized callback-prototype rejection | 209 | 0 |
| Verified canonical roots | 0 | 7 |
| Trusted canonical roots | 209 | 202 |
| Native roots | 0 | 0 |
| Pipeline failures outside matched verdicts | 3 | 3 |

Seven canonical roots now verify: `tasklet_init`, `tasklet_setup`,
`klist_init`, `devres_node_init`, `dl_server_init`, `ring_buffer_set_clock`,
and `pci_set_host_bridge_release`. Each has an actual verified export manifest
entry and a matched trusted baseline load. These are scoped replay gains,
not a new whole-image verified-share result.

The 202 remaining trusted roots fail next on:

| Successor rejection | Roots |
| --- | ---: |
| Native-call contract | 121 |
| Pointer provenance | 56 |
| BTF metadata | 11 |
| Other BTF prototype/ABI shape | 4 |
| Memory bounds | 3 |
| No terminating diagnostic | 3 |
| Loop bound | 1 |
| Native argument width | 1 |
| Register initialization | 1 |
| Program context | 1 |

The four remaining BTF-prototype cases are three unsupported union arguments
(`vring_create_virtqueue_split`, `__vring_new_virtqueue_split`,
`__vring_new_virtqueue_packed`) and a structured-pointee restriction in
`acpi_walk_resource_buffer`. They are not unsized callback rejections. Of the
three missing terminal diagnostics, one log ends at a memory store; the CSV
retains the parser's `no_diagnostic_store` distinction without inferring a
store-policy cause. [results.csv](results.csv) preserves all 212 original
identities, paired tiers, errnos, diagnostic levels, causes and raw receipts.

The blocked roots are `acpi_ns_attach_data`, `acpi_install_notify_handler`,
and `acpi_ev_install_space_handler`. Their private `_acpi_module_name` symbols
have LLVM suffixes `.19494`, `.18996`, and `.18940` which do not resolve in the
replay native image. Their actual load error is -3 before a verifier verdict.
They remain `pipeline_bug` in the raw receipts and `pipeline_failure` in the
cause column. No constant object is cloned or relabelled to hide an address
identity problem. A failed entry aborts the exporter batch; recovery plans
resume every as-yet-unattempted root until all 212 have receipts on both arms.
No blocked root supplies trusted/native/verified credit.

## Focused validation

The six host unit tests pass. They exercise the actual opaque/callable BTF
eligibility predicates, including a non-Native negative case.

The paired callback KVM test passes **16 loads**: eight per kernel. Candidate
controls verify a matching nullable callback, literal NULL at a nullable
interface, and a matching seventh argument on the Native stack; all eight
baseline controls remain trusted. Five candidate negatives still reject:
data-pointer casts in registers and on the stack, incompatible full prototype,
nullable-to-nonnull transfer, and byte reads from a callable after a NULL check.
The seventh-argument fixture keeps all six scalar prefixes live so that the
backend emits the actual stack ABI. An initial fixture with dead prefixes
hit an unrelated scalar-input refusal; its failed receipt is retained.

The opaque regression test also passes four candidate loads: the two
address-only cases verify, and byte read/write controls still reject against
zero accessible bytes. Tests only load/export the controls; no replacement is
attached and no rejected body executes. Receipts are `unit.log`,
`controls-live-prefix.log`, `opaque-regression.log` and the corresponding raw
KVM output directories under `results/vabi-callbacks-2026-11-02/`.

Next VABI work is the remaining generic prototype/ABI-shape cases and wider
variadic-class replay. The exposed native-call, pointer and other successor
classes stay with their owning workstreams; the three static-symbol binding failures
remain explicit input blockers. Rebuildable outputs are removed after the
paired evidence is retained.
