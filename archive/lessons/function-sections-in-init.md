# Function sections must keep Linux's init classification

Clang's `-ffunction-sections` leaves functions explicitly placed in
`.init.text` grouped together. AOTLINK's compiler pass separates them into
`.init.text.<function>`. The kernel linker already places those sections in
the normal init range, but the first full build exposed two other readers
which recognized only the exact `.init.text` name: modpost's exception-table
allowlist and objtool's boot-only retpoline classification.

The first full prepared A2 export also found three compiled bodies sharing
`.ref.text`. Split that family with the same compiler rule, and retain the
family in the kernel linker script and modpost's text classification. This
preserves its existing permission to reference init data; moving those bodies
to ordinary text would change that meaning. Other grouped native sections
retain their original classification during replacement; grouping does not
decide a function's tier.

Both readers now accept the same section family. Adding the modpost pattern
also exhausted its fixed allowlist array, which Clang rejected with an
excess-initializers error; its capacity was increased. The original native
warnings and failed follow-up remain in `results/aotlink-a2/native-build.log`
and `results/aotlink-a2/identity-build.log`.

The change preserves init lifetime and normal checking. It does not establish
that JIT code booted. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the execution-evidence
rule, and [the AOT tools](../../tools/aot/README.md) describe the link step.

A3b repeats the lifetime problem for definitions optimized out of native
text and for compiler-created helpers. Read original C section metadata from
the actual census IR, rather than a newer source cohort. Give private
helpers the lifetime allowed by their actual direct-call graph; permanent
callers and escaped addresses retain permanent storage. Merely exporting a
helper beside a permanent root is not an executed reference. Ordinary
modpost must still validate the resulting image. The original mismatches
remain in `results/aotbisect-a3b/pass6/` through `pass8/`; `pass9/` reaches
KVM after generic section placement, with separate boot defects still open.

A3c also reaches file-assembly bodies which share an executable section.
The complete export fails because `link.py` treats a second `.noinstr.text`
body as an alias: `__pi_memset` starts at `+0x340`, while `memset_orig` starts
at `+0x360`. Grouped `.init.text` has the same extent problem. The
[A3c report](../../experiments/aot/a3c/analysis.md) keeps this open linker
class separate from the earlier booted control which omitted those bodies.

The full-configuration SECTION repair retains the LLVM definition's section
before extraction clears the BPF load section. A function attribute survives
cloning and ABI changes; non-allocated `.BPF.native_sections` records survive
the BPF backend, and the AOT collector restores the section before linking.
Compiler-created helpers inherit their actual source callers' families;
permanent callers and escaped addresses keep permanent storage. Source IR
outranks a native ELF placement, and a previous output placement is not source
metadata. The [SECTION experiment](../../experiments/aot/section/config.json)
retains the full-link recipe and focused KVM control.

Native file-assembly bodies also share ordinary executable sections. Section
identity alone does not describe one body's extent. AOT replacement separates
the selected instruction ranges and preserves the neighbouring native bodies.
Resolved assembler branches need relocation as well: changing only ELF
symbols leaves short branches pointing at displaced instructions. The focused
SECTION KVM controls exercise those branches and check the retained neighbour's
native tier. The full refreshed configuration links without a new modpost
mismatch; its remaining boot failure is recorded separately in the experiment.

The same full image exposed another section-related link error at execution.
Its old export guest had embedded numeric linker-label addresses in
`kernel_text_address`; init code in the final image then fell outside those
old bounds, so Linux skipped static-call updates. Retaining the source
`.ksyms` identity through the existing source-scalar-symbol loader and JIT
path emits ordinary ELF relocations. A focused SECTION KVM control moves the
init section again after export and compares the linked result with native
code. Matching a numeric immediate to a guest symbol is not a substitute for
retaining the original source relocation. Full-image boot remains open.

After relocating those bounds, the full image reached initramfs unpacking and
exposed a retained source-body mismatch. Native IR initialized a newly added
file-operations field; the older lowered IR did not, despite retaining the same
structure layout. Re-emitting old lowered input cannot recover a source
assignment. The existing source reader now reports the source-file checksum
stored in LLVM debug metadata, including for several inputs in one invocation.
A changed compiled-file checksum selects the whole changed-source-file class
for fresh extraction from configured native IR. Missing checksums stay unknown;
this refresh does not establish complete equivalence of unchanged headers or
source bodies. The SECTION KVM control executes regenerated initializers with
the assignments that were absent from the old source.

Fresh extraction of that source class also exposed an LLVM serialization
problem: textual `uselistorder` records name opaque-pointer assembly constants
without the function type needed to parse their constraints. These records
only preserve internal use-list ordering. The existing extractor now lets the
text parser reconstruct that order, while retaining the instructions and
actual metadata in the independent LLVM context. Context metadata and BPF
output controls pass; the changed-source initializer KVM control now goes
through this extractor too.

Build-only init code and generated members can also lack a resident native
BTF target. Rejecting their attach-target lookup in libbpf prevents the
kernel from deciding the tier. Source replacement programs now retain their
tracing type and instructions while a missing native target reaches
`BPF_PROG_LOAD`. Ordinary targets still resolve normally, and the verified
load still rejects a missing native context. The focused KVM log records
that real verifier decision. The existing privileged trusted tier can now emit
a build-only source member without a resident native entry, keeping its tracing
type and source instructions. Verified loads still require their native context;
the existing live-link path still requires a real target. Focused KVM controls
exercise trusted emission and reject live attachment without that target.

The source-class refresh must also preserve external source declarations.
An upstream LLVM subset extraction drops the source type descriptions of
cut definitions; the existing component extractor retains them. Typed native
declarations can themselves carry metadata referring to globals or other
declarations. Both shared extraction paths now remap those references into
the output module. The per-function extractor closes metadata dependencies
after ordinary dead-code cleanup, so a source-only reference cannot leave
a dangling value or lose its initializer. The focused unit control reproduces
the old parser failure and checks nested declaration/global dependencies;
the KVM control uses the canonical GPL source packaging before native calls.

A later whole-class export found source string relocations that the old native
producer had discarded. The current original-name producer retains these
symbols, including anonymous pools. Reusing an earlier native object beside
later native IR does not provide that property. Regenerate the native oracle,
export guest and optimized source IR together through the existing native
build, then refresh source inputs against that matching image. Keep real
unresolved symbols raised; the source refresh does not justify storage copies
or silently retaining the old body.

A qualified native LLVM symbol can retain an unqualified C debug name.
The BPF backend then emits a BTF extern under the C name while ELF refers to
the qualified symbol, so libbpf cannot match them. The existing census
packager now normalizes every native import description, even when its LLVM
name did not change. The shared native-import helper retains the actual
native target separately, including ordinary flavors and recorded literal
names. Focused unit and real KVM controls cover that mismatch. The retained
export guest also needs the already-landed trusted variadic incoming-frame
rule; prototype distillation alone does not describe a variadic body's named
incoming stack area.

The rung 1 focused source dispatcher then exposes a native machine jump table
whose only reader is the displaced body. Its code-address relocations become
stale after replacement. The existing ELF replacement module now retires
anonymous read-only tables whose address entries and allocated readers all
belong to displaced code. Named objects, explicit retention, surviving readers
and non-address payloads remain intact. Focused units and the actual source
dispatcher native/AOT KVM comparison pass on both output streams; the complete
configured image remains pending. The [private-table PoC](../../experiments/aot/a3d/rung1/native-jump-tables/analysis.md)
retains the original link failure and compiled execution control.
