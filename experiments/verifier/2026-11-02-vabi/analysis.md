# Native opaque entry ABI and variadic successor replay

## Question and setup

Can a Native C entry keep a `void *` or incomplete-record address without
inventing a memory extent or refusing the function before checking its body?
The reference cohort is the passing Native49/AOT51 image: 2,042 verified C
definitions out of 21,236, with 2,638 recorded native-variadic and 1,753
BTF-prototype first rejections. These reference numbers are unchanged here.

The fixed selection is the lexicographic first 32 canonical roots whose
passing rejection is BTF-prototype with an unsized `UNKNOWN` pointee, plus a
separate fixed first 16 roots of the recorded native-variadic class. All
names come from VERIFY's retained passing-cohort association, before loading.
These are focused samples, not a replay of either complete class.

The shared production source extractor recompiles those exact retained
Native49 LLVM definitions with its existing compiler and the matching rung
configuration. The existing census packager, source-constant importer,
constant-pool preparation and VERIFY original-verdict exporter then supply
real KVM loads. Only original constant definitions are imported from a
constant-only LLVM extraction; no raw native function body is imported.
The same prepared BPF objects and plans serve both arms. Each guest has
2,048 MiB and compilation uses two workers on the shared Workspace.

The deciding opaque comparison uses a paired baseline made from the same
retained kernel build objects as the candidate, replacing only `btf.o` with
the saved pre-change source. Kbuild also regenerates timestamps, kallsyms,
BTF, boot/compression outputs and its host resolve-btfids libbpf. The rebuilt
object list is retained in the raw results. This avoids crediting unrelated
current-kernel repairs relative to Native49. The supplementary variadic
comparison uses the preceding current kernel and the candidate, so its
transition from the passing-cohort labels is version-transition evidence.

Exact inputs, plans, kernels and summaries are in [config.json](config.json).
Raw output is `results/vabi-2026-11-02/`; owned replay inputs are under
`/workspaces/vabi-inputs`. No `tools.eval measure` or whole-image AOT build
was run. The kernel validator was rebuilt incrementally from retained Kbuild
outputs; the frozen source definitions were compiled only for these samples.

## Generic repair

`btf_prepare_func_arg_info` now gives a Native-frame void/incomplete pointer
zero accessible bytes. Its address, nullable state and address-space flags
remain represented. A NULL check can establish non-NULL, but cannot create
an extent. All existing sized, trusted, readonly, user-address and byte-count
contracts retain their earlier checks. Ordinary non-Native argument handling
is unchanged. No typed-store rule, tier selection, source instruction or
ordinary call path is changed; no function-specific annotation is added.

The focused host test exercises the actual eligibility helper with real BTF
void, forward, integer and pointer records, including the non-Native case.
A KVM regression packages four actual C entries through the production
packager/backend/exporter. A void-address comparison and a forward-declared
`struct file` address comparison verify; a byte read and a byte write still
reject with `mem_size=0`, including after a NULL check. The entries are only
loaded/exported; no replacement is attached and no rejected body is executed.

## Results

| Fixed opaque sample, 32 roots | Paired before | After |
| --- | ---: | ---: |
| BTF-prototype first rejection | 32 | 0 |
| Verified | 0 | 0 |
| Trusted | 32 | 32 |
| Native or missing | 0 | 0 |

The next rejections are native-call-contract **24**, pointer-provenance **6**,
loop-bound **1**, and memory-bounds **1**. [results.csv](results.csv) records
every original identity, actual errno, tier and successor cause. Root counts
are kept separate from exported compiler-created helpers. Removing the
entry-ABI rejection gives **no verified-share gain** in this sample.

| Focused KVM controls, 4 entries | Before | After |
| --- | ---: | ---: |
| Verified address-only entries | 0 | 2 |
| Trusted read/write negative controls | 2 | 2 |
| Other trusted address-only entries | 2 | 0 |
| Native or failed exports | 0 | 0 |

All six focused host tests pass. The final paired KVM test passes both
kernels and all eight loads; the full 32-root paired export also completes.
The test adds no host test item: it extends the existing predicate test and
adds one guest test. Raw successful receipts are `unit.log`,
`opaque-kvm-paired.log`, `controls-paired/`, `paired-before/` and `final-after/`.

## Variadic boundary and limits

All 16 supplementary variadic roots remain trusted in both current-kernel
arms, with no native transfer or missing load. Their actual terminal causes
are native-call-contract **11**, pointer-provenance **3**, and native-sequence
**2**. This change gives no causal variadic gain. The existing current-kernel
Native ABI path already passes the old tracing-only variadic refusal for
these roots; missing provider effects remain VERIFY's workstream, and pointer or
native-sequence failures remain with their owners. VABI does not weaken or
implement those other classes.

The shared parser labels two of these current logs `native_variadic_abi`
because it selects an earlier optional tracing-model warning. Both logs then
literally terminate with `native sequence requires the privileged trusted
kernel tier; x86 bytes are not verified`. The functions are `___ratelimit`
and `__UNIQUE_ID_ati_force_enable_hpet_382`. The CSV retains the shared
parser's class separately from the actual terminal class. No shared parser,
VERIFY table, or full-cohort count is changed, and no correction is
extrapolated to the other 2,622 recorded variadic roots.

Initial preparation attempts stopped on unresolved private string imports;
those are pipeline failures, not verifier or native verdicts. An overbroad
provider preparation was stopped and replaced with the constant-only input.
The first control plan duplicated a publication target; another control used
a mismatched incomplete prototype. The final control uses each actual native
prototype and separate plans. All failed attempts remain in raw history;
none supplies admission credit. The final sample has no preparation stop.

The next useful work is the genuine provider memory/effect and pointer
contracts exposed above, plus broader VABI ABI/contract cases beyond these
fixed prefixes. No gain for all 2,638 or all 1,753 functions, and no replacement
of the NUMS six image numbers, is claimed.
