# Native-sequence opcode proofs, 2026-11-13

Current result, 2026-11-14: KOperation semantics and descriptors are restored
from Git as new commits. Kernel `735ea92c6c` retains full-width coercion's identity,
the disabled fact-driven rewrites for compiled definitions, and the pre-`e499668eb2`
work budgets (32,000,000 processed instructions; 65,536 jump sequence). Parent
`074cd40d37` restores the compiler and binding paths; `d28bdd698c` explicitly
enables the operation objects in the existing AOT configuration. The exporter
moves a killed verification worker's object directly to its trusted load rather
than retrying verification.

The completed recovery question is whether the restored descriptor lookup can
handle the whole failed-export cohort without the observed guest oops. The setup
is the sole isolation Native base in `/workspaces/store/trees/edit-loop-native`;
job 833 records kernel `23fc2d8d2d` and the actual Native image in its `image.json`.
The fix extends the existing cross-hook descriptor lookup to compiled kernel
components: a SYSCALL-registered operation such as prefetch must remain available
when the original definition is submitted through a tracing attachment type.
Ordinary BPF hook lookup rules remain intact.

| Recovery observation | Actual result | Raw evidence under the tree |
| --- | --- | --- |
| Enabled-state fixed controls, job 825 | 38 outcomes matched; the later full export failed | `raw/verified-source-controls-20261114T071813Z/receipt.json` |
| Full export before descriptor repair, job 825 | 16 current guest oopses, all `bpf_prog_kop_requirements+0xf3`; no new AOT image | `raw/steps-kops-restoration-enabled-aot-20261114/`, `raw/verification-kvm/batch-*/failed-load-*` filtered from 07:11 UTC |
| Fixed controls after repair, job 833 | Passed, 277 seconds including the incremental Native update | `raw/steps-kops-descriptor-recovery-20261114/verified-source-controls.log` |
| Automatic union of failed export entries, job 833 | 4,998 processed: 2,403 verified; 1,727 rejected; 868 incomplete; no failed-load guest-oops directory in this replay | `raw/kops-export-recovery-descriptor-recovery-20261114/verification/entries.csv`, `cohort.json`, `image.json` |

The replay completed in 946 seconds. Its verified count describes this selected
cohort only. Incomplete labels remain incomplete, including 720 rows with no
terminating diagnostic and zero load errno; this does not establish an image's
verified count. Historical failed-load directories predate job 825 and are not
additional oops shapes of that run. The restored-family soundness obligation is
still open: matching Native and JIT outputs alone does not compare verifier
ranges or tnum with the processor's values.

The current operator contract separates labels from image bytes. CORE and PERF
own image linking and boot; KOPS now runs verify-only and processor-fixture checks
without an image build or tree lock. No restored AOT boot is claimed here.
`kops/soundness.py` reads successful normal-verifier traces and concrete fixture
returns; its initial scope is return-state range and tnum membership, while
intermediate register, memory and full-family coverage remain pending.

### Component-load input investigation, 2026-11-15

The question was whether the forwarded descriptor failure also explains
component packages with empty `.text` or empty `operations.tsv`. Source
inspection answers two parts: libbpf deliberately ignores empty `.text`, and
`operations.tsv` records callback tables rather than instruction descriptors.
Neither observation identifies a kernel load refusal. Trusted preparation
skips the abstract interpreter, so zero processed instructions does not locate
an error before backend fixups.

The setup is will's one isolation tree after Source job 614 completed and
before job 625 updates its Native base to main's `0c66f6c822` pin. The existing
bpftool read both retained type graphs in parallel. The compiled `loop_add`
unit contains operation calls with the three IDs below; no code was changed
or executed by this inspection.

| Type ID | Detached `inputs/native.btf` | `inputs/native.vmlinux` |
| --- | --- | --- |
| 71176 | STRUCT `irq_data` | FUNC `bpf_ebpfos_kop_current_task` |
| 71220 | FUNC `irq_domain_set_hwirq_and_chip` | FUNC `bpf_ebpfos_kop_locked_or8` |
| 71268 | FUNC `irq_kobj_release` | FUNC `bpf_ebpfos_kop_percpu_area_read32` |

The detached graph dates from November 13 21:33 and the Native ELF from
November 14 17:45. Unit lowering selects the ELF, while census packaging
prefers the detached graph. The Native-only build returns before refreshing
that separate BTF make target. The compact host observations are retained in
[package-btf-inputs.json](package-btf-inputs.json), with full raw output at
`raw/kops-package-btf-inputs-20261115/observations.json` in the shared tree.

The conclusion is an observed packaging-input mismatch. The proposed minimal
correction, sent as an exact owner handoff to VERIFIED, selects the canonical
Native ELF first and retains standalone fixture fallbacks. This is not a
KOperation semantics change, a guest reproduction of phobos's load error, or
a new verified count. The actual missing-descriptor branch remains unresolved;
fixed controls are queued as job 625 before any subsequent kernel publication.

Job 625 completed on `0c66f6c822`: the sole Native base updated successfully
in 420 seconds, followed by the real KVM source controls in 154 seconds.
All 38 outcomes matched their expectations (18 verified, 20 rejected).
The receipt is `raw/verified-source-controls-20261115T004100Z/receipt.json`;
step logs are `raw/steps-kops-will-pinned-base-20261115/`. This confirms the
fixed control sample on the current verifier base, not a whole-image verdict
or a new AOT boot.

The existing `test_rebound_operation_exports_and_executes` now has the scoped
`kops-binding-controls` tree target. It captures the guest's own BTF, rebinds
a retained operation call with the production emitter, and checks its real
export and execution against the Native fixture. Its prerequisites refresh
the detached BTF through the existing make edge. It introduces no new test,
loader, admission rule, or image build.

Job 626 completed the existing binding control on `0c66f6c822` in 63 seconds
(the single pytest case took 40.51 seconds). The test captured BTF from the
actual Native guest, replaced the fixture's deliberately unrelated operation
ID with that target's ID through `prepare_image_inputs`, and loaded/exported
`bound_count` through the trusted component path. `export.rc`, `native.rc`
and `jit.rc` were all zero; the JIT printed
`rebound count and ordinary scalar agree`. The raw artifacts are under
`raw/kops-bindings-will-target-binding-20261115/compiler-operation-bindings/`.
This is one existing binding/execute control, not a normal-verifier admission
or a whole-family soundness result.

The forwarded phobos descriptor failure already has a more specific resolution
in CORE commit `9102238496` (November 14 20:41): its package used identity
Native-to-Native bindings against a running AOT image with different BTF IDs.
CORE records the descriptor-present-but-`kop`-absent branch and a real
post-rebinding publication (`linked 1`, `restored 1`, return code zero).
That is separate from will's detached-BTF mismatch above. The hook fallback
does not repair an ID that names a different function in the target graph.
Keeping the refusal and fixing target binding is therefore supported by
CORE's existing execution evidence as well as this independent control.

### Retained native-marker refusal class, job 627

The question is which definitions from the retained export's native-marker
refusal class now pass the restored rules on will's pinned verifier base.
The existing `verified-manifest-class` command selected the exact observed
`program of this type cannot use helper bpf_unspec#0` diagnostic and performed
normal verify-only loads on `0c66f6c822`. It reused the existing prepared
objects, without a compiler change, trusted retry, image build or publication.

| Observation | Result |
| --- | --- |
| Definitions selected from the retained manifest | 361 |
| Entries present in its preparation and actually attempted | 252 |
| Normally verified entries | 10 |
| Verification-rejected entries | 239 |
| Load infrastructure errors | 2 |
| Incomplete result | 1 |
| Same native-marker diagnostic after this replay | 208 |
| Job duration | 233 seconds |

[native-marker-20261115.csv](native-marker-20261115.csv) contains every attempted
entry's status, errno and diagnostic; [native-marker-20261115.json](native-marker-20261115.json)
retains the generated selection and actual verifier-image records. Raw logs
remain under `raw/verified-manifest-class-kops-native-marker-20261115T005040Z/`.
The ten admissions are a focused gain over this retained manifest's trusted
labels. The other 109 selected definitions were absent from its prepared plan
and receive no verdict. This is neither the complete Source-614 corpus nor
phobos's image-matched cohort, so it does not change the official image count.

The remaining common diagnostic calls for inspecting its actual native ELF
records through the existing `kops-native-records` decoder. A verifier
rejection remains a trusted-label candidate; infrastructure and incomplete
results remain separate. No semantic rule follows from the helper number
alone, and no per-function patch is justified.

Job 628 decoded the actual retained records in parallel in 1.2 seconds.
All 219 matching printed offsets addressed complete native records, and no
referenced object was newer than the census. These offset observations do not
prove an unchanged loaded stream; the generated per-definition file retains
the native-marker occurrence count separately. The full diagnostic input is
[definitions-native-marker-20261115.csv](definitions-native-marker-20261115.csv).
Raw decoder outputs remain in `raw/kops-native-records-will-native-marker-20261115/`.

The largest exact record group has 12 `RDTSC; NOOP; NOOP; NOOP` streams with
alternative-instruction metadata. The existing architectural transfer accepts
single RDTSC/RDTSCP instructions but does not compose their padded/fenced
alternative forms. The generic timestamp transfer now describes one timestamp
instruction with NOPs or fences and full-stream replacement arms; it merges
the register-write sets of all arms. A possibly preserved CX, including one
declared clobbered by the source, remains a full-width unknown scalar. All
outputs use unknown 64-bit facts here: this deliberately makes no 32-bit claim
about the inactive RDTSC arm's preserved CX. Original bytes, alternatives and
ordering still belong to the existing JIT and CPU; no instruction is rewritten
from verifier facts and no ordinary-code or runtime check is added.

Two shared Native/BPF fixture forms exercise an always-active fenced RDTSC
replacement and an inactive RDTSCP replacement. They return the high-half
property of the AX/DX outputs, rather than comparing timestamp values from
different calls. This deterministic property permits the existing processor
comparison without pretending two clock reads should be equal.

The queued proof completed on kernel `3c5d10e7f`:

| Check | Actual result |
| --- | --- |
| Job 629, sole Native update and fixed source sample | Native 436 seconds; all 38 expected labels matched in 46 seconds |
| Job 630, normal-load processor claims | 64 verified fixture forms, 48 rejected; 131,072 successful processor comparisons; zero Native differences or invocation failures |
| Logged return-state membership | 19 constrained forms and 38,912 returns contained; 45 unconstrained forms receive no precision credit; zero excluded actual values |
| New timestamp forms | Both normally verified; 2,048 comparisons per form, all returning zero as Native did |
| Job 631, complete observed timestamp-record subset | 11 of 12 normally verified, up from zero in job 627 |
| Remaining subset refusal | `check_tsc_warp`: sequence of 65,537 jumps exceeds the existing budget |

[timestamp-subset-20261115.csv](timestamp-subset-20261115.csv) retains every
subset verdict; [timestamp-claims-20261115.csv](timestamp-claims-20261115.csv)
retains every fixture's return-claim outcome. The latter checks observed R0
exit-state unions, with intermediate register and memory obligations still
open. In particular, the deterministic timestamp high-half test does not
constitute a direct processor capture of every intermediate timestamp or CX
value. The full-width unknown transfer is deliberately conservative.

Raw evidence is under `raw/steps-kops-will-timestamp-base-20261115/`,
`raw/kops-fidelity-will-timestamp-20261115/`,
`raw/kops-will-timestamp-soundness-20261115/` and
`raw/kops-timestamp-subset-will-timestamp-20261115/`. The fixed sample receipt
is `raw/verified-source-controls-20261115T011424Z/receipt.json`.
No AOT image or workload boot was run. The eleven gains apply only to this
retained subset and are not added to any image-wide measurement.

### Cross-fragment symbol identity and safe MSR recovery

The next questions come from job 628's actual records: why resident GS reads
are refused when their relocation and BTF field are already supported, and
how Linux's safe MSR instruction/error streams affect register facts.

The GS example's first record relocates `movq %gs:0,%rdi` through
`__percpu_area`; a separate record in the same program carries one goto and
exception metadata. The shared external-symbol identity query called the
effect matcher's ELF reader, which refused that other record before looking
for shadowing definitions. It consequently refused an otherwise resolvable
GS field. Identity-only inspection now reads every record's ELF definitions
regardless of its unsupported effects or goto labels. Actual symbol-shadow
refusals remain: no instruction semantics are granted to those other records.
The new shared fixture uses MOV32's zero upper half to make an unrelated asm
goto unreachable to the ordinary verifier, while leaving its record present
for identity lookup. Existing GS and thunk shadow controls remain applicable.

The MSR records carry RDMSR/WRMSR followed by a 32-bit self-XOR and a safe
exception-table entry. `ex_handler_msr` in the pinned kernel clears AX/DX for
a faulting read, writes full-width `-EIO` to the encoded error register, and
resumes after the XOR; the successful stream clears that register to zero.
One generic transfer covers both opcodes and every modeled error register.
It retains full-width unknown data outputs, and gives the error register the
union of zero and full-width `-EIO`, with matching signed/unsigned bounds and
tnum. It makes no 32-bit zero-extension assertion about the exceptional error.
The shared Native/BPF read/write fixtures alternate EFER and a reserved MSR;
a successful write uses exactly the EFER value just read on that CPU.

These changes affect only KOperation transfers and fixture coverage. Original
bytes, exception dispatch and the ordinary verifier remain in their existing
paths. The one observed-record subset target now takes an opcode family and
output name, preserving its timestamp alias and reusing the same loader.
The batch completed on kernel `139a27ea0`:

| Check | Actual result |
| --- | --- |
| Job 632, fixed sample | All 38 expected labels matched; Native update 452 seconds, sample 43 seconds |
| Existing GS, thunk and MSR recovery controls | All 36 expected labels matched; actual shadow/recovery refusals retained |
| Job 633, normal-load processor claims | 67 verified fixture forms, 48 rejected; 137,216 Native-equal successful comparisons, zero invocation failures |
| Logged return-state membership | 22 constrained forms and 45,056 returns contained; 45 unconstrained forms receive no precision credit; zero excluded actual values |
| New safe-MSR forms | Each observed both zero and `18446744073709551611` (full-width `-EIO`), all within its logged facts |
| New identity/goto form | Normally verified; 2,048 Native-equal zero high-half returns |
| Job 634, complete observed MOV64rm subset | 0 verified, 17 rejected; no admission gain |
| Job 635, complete observed MSR subset | 22 verified, 1 rejected, 2 incomplete; 22 gains over job 627 |

The GS replay moves thirteen first failures to later native records and one
to an ordinary nullable-pointer refusal; three retain their marker refusal.
This supports the identity fix's local effect while leaving whole-definition
admission open. The remaining MSR rejection is a scalar memory access;
`msr_set_bit` and `msr_clear_bit` remain incomplete and receive no admission
credit. These are retained-object subsets, not a refreshed whole image.

Generated rows are retained in
[identity-gs-subset-20261115.csv](identity-gs-subset-20261115.csv),
[msr-safe-subset-20261115.csv](msr-safe-subset-20261115.csv) and
[identity-msr-claims-20261115.csv](identity-msr-claims-20261115.csv).
Raw directories are `raw/steps-kops-will-identity-msr-base-20261115/`,
`raw/kops-fidelity-will-identity-msr-20261115/`,
`raw/kops-will-identity-msr-soundness-20261115/`,
`raw/kops-identity-gs-subset-will-identity-msr-20261115/` and
`raw/kops-msr-safe-subset-will-identity-msr-20261115/`. Processor membership
still covers observed R0 exits rather than every intermediate register or
memory state. No AOT image or workload boot was performed.

Historical retirement checkpoint, superseded by the restoration above: the
operator had replaced the KOperation approach with the unmodified external kprog tool. All old-model admission gains below are withdrawn
as current coverage claims; every historical table and raw result remains.
At that checkpoint the published isolation baseline was **10,308 of 29,422**,
pending joint confirmation. **Verified by kprog at that checkpoint: unmeasured.** Compiler-generated replacement
proof bodies are outside the current task.

The one cleanup removes KOperation semantics, descriptors and proof regions,
retaining NativeSequence bytes, ELF/literal records and trusted execution.
Kernel `0f1b259f2c` implements that removal, makes `coerce_reg_to_size` return
before any mutation for size >= 8, and skips optional fact-driven instruction
rewrites for compiled kernel definitions. Ordinary C-call exception annotations,
native argument/result ABIs and native symbol-address bindings remain.

| Focused evidence on the sole isolation Native build | Result | Raw evidence under the tree |
| --- | --- | --- |
| Job 803, request 1794634810891786123, rebuilt kernel 0f1b259f2c | Native build and real KVM instruction-preservation control passed; ordinary input 40 bytes became 16, native-frame input retained all 40 bytes | `raw/steps-kops-retirement-native-controls-20261114/` |
| Job 804, existing fixed control sample | All 38 outcomes matched their existing expectations | `raw/verified-source-controls-20261114T054556Z/receipt.json` |
| Job 813, AOT preparation cleanup | Existing private-byte constant-pool fixture passed real export/JIT/link and Native comparison; fixed 38 controls passed again | `raw/steps-kops-retire-bindings-controls-v5-20261114/` |
| Jobs 805/814, pinned source installation; 812, external linker build | Unmodified tool source installed read-only; its native linker built successfully outside the source prefix | `raw/kprog-tool-sources-20261114/`, `raw/steps-kprog-linker-20261114/` |

The AOT Python cleanup removes target KOperation ID binding and its old test
producer. The existing constant-pool module owns pool-namespace re-emission;
preparation retains interrupted outputs. Export memory and load width now expose
the existing exporter options through the shared make tree. C++ descriptor
emission/lifters remain part of the unfinished cleanup. The old AOT artifact has
not yet been replaced, so these Native controls do not claim a protected AOT boot.

kprog is pinned at
[`1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722`](https://github.com/eunomia-bpf/bpf-benchmark/tree/1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722/kprog),
installed under `/workspaces/store/tools/kprog-1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722`.
HTTPS archives select that commit's immediate source trees; root files and the
simulator's included public `kinsn/module/include/native_lab_input.h` come from
the same pinned revision. Upstream historical result archives are not tool
dependencies and were not fetched. No kernel source, kernel build, image or base
was imported. Its linker builds in the isolation tree's existing build directory.

What is borrowed is the complete tool, unchanged, rather than ported instruction
handlers. The old x86 model and the intermediate compiler-proof-body proposal
are left behind by the maintainer's replacement task. Integration must retain
kprog's actual diagnostics: its
[trusted generation adapter](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722/kprog/x86/trusted_specializer.py)
takes native ELF and entry/context metadata; its
[raw entry](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722/kprog/x86/x86_sim_local_bpf.h)
initializes RDI from the BPF context and obtains entry stack/unspecified values
through an included private input encoding. Its
[service](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722/kprog/selftests/submit.py)
also uses a native-submit endpoint. Those are interface observations, not a
measured refusal class or an established mapping for arbitrary Linux C entries.
No kernel endpoint or input-ISA support has been added for kprog, and tool
installation/linker compilation does not establish verifier acceptance.

The remaining tables answer the historical question on their named artifacts.

Question: can ordinary component loads use opcode semantics for native inline
assembly, and do the leading source families then become verified?

Setup: the sole isolation tree is `/workspaces/store/trees/edit-loop-native`.
Job 646 built Native kernel `16ad7509b3` and passed the existing 26-case
sample. This image includes KOPS trap, register-preserving, GS-load,
RIP-relative-address and scalar-update semantics, plus VERIFIED's AOT ownership
repair. Jobs 650 and 652 used that image. The source checkout had subsequently
advanced to `90628abb31`; that later commit was not the image these jobs loaded.
The Native KOperation binding tool's output compared byte-identical with the
retained preparation's binding table. No second image, base or source tree was
created. Each source guest had 2,048 MiB; original source-number batches held
ranges of 512 IDs, with four parallel guests.

The existing MC partitions determine complete opcode families automatically.
The completed TRAP cohort contains 1,320 prepared entries, compared with the
earlier published 1,323 source candidates. The current inventory/preparation
join determines the executed cohort; the three earlier candidates are not
silently counted as executed. The comparison uses the complete November 12
22:40:11 census, kernel `c7ed17bc56`.

| Real KVM normal-load control | Expected verified / rejected | Observed | Result |
|---|---:|---:|---|
| UD2, bug metadata, multiple traps, preserved scalar/pointer state | 6 / 4 | 6 / 4 | Pass |
| GS reads, four widths, native symbol roots and unsupported addresses | 6 / 4 | 6 / 4 | Pass |
| CLI, STI, PAUSE, fences, STAC/CLAC and composed UD2/NOP | 8 / 2 | 8 / 2 | Pass |
| RIP-relative scalar addresses and complete local bug records | 6 / 4 | 6 / 4 | Pass |
| Scalar memory updates before the bounded-memory correction | 6 / 4 | 0 / 10 | Fail |

The first four groups each took four seconds. They retain the actual native
markers and exercise both accepted and refused ordinary loads. Neither traps
nor privileged instructions were executed. These are verifier/JIT load results,
not a differential execution proof or a proof of Linux exception handlers.
Raw controls are `raw/kops-{controls,percpu-controls,preserving-controls,lea-controls,rmw-controls}-20261113-proof/`.

| Complete TRAP source subset | Entries |
|---|---:|
| Baseline verified | 0 |
| Final verified | 0 |
| Final rejected | 688 |
| Final incomplete | 476 |
| Final load infrastructure failure | 156 |
| Verified gains / losses | 0 / 0 |

The subset completed in 196 seconds. Opcode admission exposed subsequent
failures; it did not create a verified-source gain in this cohort. In particular,
451 entries have no terminating verifier diagnostic. One concrete retained
example returns `-524` after a verifier summary, and its guest kernel log reports
`bpf_jit: native sequence unresolved symbol .str.33045`. This identifies a
generic private-constant relocation problem on the native JIT path, not an
opcode-proof refusal. It does not establish the cause of all 451 entries.
The remaining explicit refusals include scalar accesses, nullable-pointer
arithmetic and the jump-complexity budget. Infrastructure failures remain
separate from both admission and rejection.

The MOV64rm/MOV32rm source family also completed, in 291 seconds. Its union
includes definitions that use both widths, not just the earlier sole-opcode
candidates. All 262 successful entries still carry actual native markers.

| GS source subset | Entries |
|---|---:|
| Prepared entries | 822 |
| Baseline verified | 0 |
| Final verified | 262 |
| Final rejected | 487 |
| Final incomplete | 18 |
| Final load infrastructure failure | 55 |
| Verified gains / losses | 262 / 0 |

The remaining explicit refusals include 133 native markers outside the
implemented absolute-GS form, scalar/nullable-pointer use, and unresolved
private constants. These are final load statuses; partial verifier success is
not added to the 262. Per-definition results are in [percpu-subset.csv](percpu-subset.csv).

The private-constant binding problem and raw evidence were sent to VERIFIED,
the compiler/packaging owner, for a generic repair using the existing native
storage or constant-pool binding. Retaining the actual string and bug-table
relocation is required; substituting a guessed symbol or dropping metadata
would not establish the original sequence's behavior.

The completed state-preserving union (including TRAP) contains 1,353 entries
and took 198 seconds: 17 verified, 703 rejected, 476 incomplete and 157 load
infrastructure failures. Its baseline had zero verified entries, giving 17
gains and zero losses. This cohort overlaps the TRAP cohort and must not be
summed with it. [preserving-subset.csv](preserving-subset.csv) retains every row.

The scalar-update fixture revealed that an entry's bounded scalar memory
argument is `PTR_TO_MEM`, while the initial rule covered `PTR_TO_BTF_ID`.
Kernel `90628abb31` extends the existing ordinary typed read/write rules to
that bounded memory, retains the stack/allocation exclusions, and supplies an
unknown value of the written width rather than treating the marker immediate
as a stored value. Its build, fixed sample and focused proof are job 653; this
job completed successfully on `90628abb31`: Native build 239 seconds, all 26
fixed controls 29 seconds, all ten RMW controls four seconds, then the source
RMW union 18 seconds. The corrected controls give six accepted and four refused
loads, as expected.

| Additional complete source cohort | Entries | Verified gains | Rejected | Incomplete | Infrastructure | Losses |
|---|---:|---:|---:|---:|---:|---:|
| LEA, Native 16ad7509b3 | 206 | 29 | 62 | 26 | 89 | 0 |
| Scalar updates, Native 90628abb31 | 334 | 46 | 261 | 0 | 27 | 0 |

The LEA cohort took 57 seconds. Both cohorts had zero baseline verified
entries. [lea-subset.csv](lea-subset.csv) and [rmw-subset.csv](rmw-subset.csv)
retain each final verdict. None of these source-subset gains is added to the
official complete-corpus result.

The typed GS address-operand extension passed the fixed sample and the original
absolute-GS controls on Native `5ddc1f434e`. The first indirect fixture attempt
used a forward-declared extern variable, which libbpf rejected before loading.
Using the compiler's existing opaque empty-record template interface repaired
that fixture; all ten expected indirect-address verdicts then passed in five
seconds, including a shared address/output register, a preserved address reused
by a second read, and refusal of scalar, ordinary-memory, FS and indexed inputs.
The address capability still comes from resident per-CPU BTF storage.

Native `6722da5d98` then passed the fixed sample, the earlier read/update
controls, ten per-CPU update controls and twelve alternative controls. The
alternative proof admits every feature arm only when the original and
replacement bytes preserve register/stack state. It resolves local rel32
records, respects instruction boundaries, and admits identical or disjoint
patch intervals. Invalid bounds, a middle-of-instruction site, partial overlap,
an external patch site, a direct-call transformation flag and HLT are refused.
All twenty-two new update/alternative verdicts matched expectations in four
seconds per group. Native bytes and Linux's feature patching remain unchanged.

| Reused source cohort | Earlier verified | New verified | Additional gains | Losses | Seconds |
|---|---:|---:|---:|---:|---:|
| GS reads, 822 entries, Native 5ddc1f434e | 262 | 316 | 54 | 0 | 287 |
| Scalar updates, 334 entries, Native 6722da5d98 | 46 | 59 | 13 | 0 | 21 |

The GS result retains 409 rejected, 42 incomplete and 55 infrastructure entries;
the update result retains 246 rejected, three incomplete and 26 infrastructure
entries. [percpu-indirect-subset.csv](percpu-indirect-subset.csv) and
[rmw-percpu-subset.csv](rmw-percpu-subset.csv) retain every final comparison.
The original full-census baseline had zero verified entries in both cohorts.
These new cumulative cohort results replace their earlier 262 and 46 figures
when discussing that cohort; they must not be added to those earlier figures.

The initial alternatives source intersection restricted every other source
opcode to the already-implemented set and selected only one entry. The affected
incident cohort is now selected automatically from every definition carrying
CLAC, STAC or LFENCE, including mixed source forms. That 265-entry cohort
completed in 61 seconds: three verified, 226 rejected, 22 incomplete and 14
infrastructure failures, with three gains and zero losses against the complete
baseline. [alternatives-subset.csv](alternatives-subset.csv) retains each row.
Its mixed source forms can overlap other incident cohorts; these numbers are
not additive and do not isolate the alternative rule from all earlier opcode
rules in the same tested kernel.

Native `8ea8aef8fd` passed the fixed sample and the existing trap controls, six
literal controls in five seconds and ten architectural-register controls in
four seconds. Read-only PROGBITS data under `.rodata`/`.rodata.*` can accompany
the proof; writable data, other allocation kinds and executable literal data
stay outside it. This supplies the kernel side of the proposed compiler literal
binding repair; it does not recover the already-externalized source strings.

The fixed-register RDMSR, WRMSR, CPUID, RDTSC and RDTSCP rules consume actual
input registers, preserve unaffected registers and expose hardware outputs only
as zero-extended 32-bit scalars. The output-width rule follows the instruction
definitions in the [Intel instruction-set reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf).
The load-only fixture retains C frontend debug/type information, then explicitly
binds the hardware registers in its saved LLVM IR before the real BPF backend
emits the native bytes. Incorrect bindings, unsupported instruction streams and
dereferencing a hardware scalar are refused. CPU configuration, feature and
exception-context obligations remain the original Linux source's; these tests
do not execute MSR accesses or establish those system-wide obligations.

The architecture incident cohort completed in 58 seconds: 290 entries, 21
verified, 251 rejected, 12 incomplete and six infrastructure failures, giving
21 gains and zero losses from its zero-verified baseline.
[arch-subset.csv](arch-subset.csv) preserves the verdicts. Calls printed as
`unknown#456` or `unknown#488` in several remaining failures are native record
offsets, not demonstrated legacy helper IDs: the retained IR still carries
RDMSR/WRMSR with exception tables. Those returning fault paths require a separate
proof. The earlier compiler-owner diagnostic conjecture was corrected with this
evidence before requesting a producer change.

Limits: source/context options B and D remain assumptions. The returning UD2
continuation preserves the interrupted register/stack state; fatal traps are
conservatively given fallthrough. IF/AC and ordering effects remain in the
original native instructions. GS pointer capabilities come from resident BTF
storage, and only complete local bug records gain the corresponding address
type. Other LEA results are scalar. Shared compiler changes and retained-input
rebinding also separate this source run from the older full census, so these
results are not a pure compiler-delta measurement.

Conclusion: all fifty opcode controls now meet their expected normal-load verdicts.
The GS cohort gains 262 verified entries with zero losses. The largest source
cohort has zero final verified gain and exposes a native private-string binding
repair. Finish the other family subsets and that generic
repair before the single full confirmation. The official whole-tree result
remains 10,308 / 29,422.
Kernel `63eedfb304` models the local unchecked MSR fault continuation as the
same register transfer: Linux's unchecked read handler zeros AX/DX on fault,
which is included in the unknown 32-bit scalar outputs; its unchecked write
handler preserves saved general registers. The original exception metadata and
native instruction remain. Exact type 9/8 records must resolve the instruction
at local offset zero and continuation at offset two; safe handlers that assign
an error register and other recovery streams remain outside this proof.
This is generic per opcode and recovery type, with no ordinary-code change.

Job 660 passed the Native build in 240 seconds, the fixed 26-case sample in 30
seconds and all ten existing architectural controls in four seconds. The same
290-entry incident cohort completed in 60 seconds: **91 verified**, 172 rejected,
21 incomplete and six infrastructure failures. Relative to its previous 21
verified entries this gives **70 additional admissions and zero losses**.
[arch-msr-subset.csv](arch-msr-subset.csv) retains every current verdict against
the original complete baseline. This replaces the cohort's previous total;
it is not an additional full-corpus count. Dedicated recovery metadata boundary
controls are added alongside the mechanism and run separately in KVM.

The dedicated MSR metadata controls (job 662, actual Native `63eedfb304`)
passed all eight expected verdicts in five seconds: the unchecked read/write
forms load; wrong handler type, midpoint recovery/source, non-MSR instruction,
extra handler flags and external recovery stay refused. The checkout shown by
the wrapper had already advanced; that is not the image loaded by this job.

Native `87c7b6884f` passed the fixed sample and ten flags controls: six accepted
and four refused loads in four seconds. Balanced PUSHF/POP returns an unknown
64-bit scalar, and balanced PUSH/POPF consumes flags while preserving BPF
registers. The private native stack slot disappears before control returns;
no BPF stack cell or address capability is produced. IRQ-save's following CLI
retains its original CPU-context effect. Unbalanced streams, operand-size
changes and dereferencing the scalar result remain outside the proof.

Job 663's incident flags cohort completed in 105 seconds: **24 verified**,
189 rejected, 90 incomplete and 53 infrastructure failures out of 356 entries.
The complete baseline rejected all 356, giving **24 gains and zero losses**.
[flags-subset.csv](flags-subset.csv) retains each verdict. This incident cohort
can overlap other source families; totals are not additive. The same built
kernel contains the pending scalar arithmetic/bit-update and port rules;
their own focused verdicts are reported only after their separate jobs finish.

The maintainer's November 13 audit replaces the earlier marker-ceiling forecast
with an observed conversion: 539 verified functions among 3,580 distinct cohort
functions, about 15%, before this literal repair. Its 380 first diagnostics naming
`.str.` identify private binding failures; its 640 unfinished diagnostics are not
all assigned that cause. Ordinary pointer/nullability failures remain independent
work. Neither this diagnostic population nor the tables below replaces the
complete configuration's 10,308 / 29,422 result.

The private literal repair is `2d361e5370` (including `5d88611f7e`). An immutable
unnamed-address i8 array keeps its original initializer through the existing
constant-copy importer, including weak-ODR definitions. An earlier opaque
`.ksyms` declaration no longer prevents that literal import. Structured live
objects retain their existing kernel binding. Native assembly expressions bind
the actual LLVM global to a record-local symbol, one readonly section per object,
retaining the original relocation addend. Repeated references within a record
reuse that symbol; distinct objects with equal bytes remain distinct. The ELF's
nonallocated `.bpf.native.literals` table records source symbol/section, native
symbol/section and size. There is no byte search, guessed kallsyms name, new map,
runtime helper or inserted call-path check.

Job 668 passed the fixed sample but its extended host control exposed an earlier
import-round skip of every `.ksyms` declaration. Commit `2d361e5370` repairs that
skip using the original object's literal permission. Job 669 then built that
actual commit, passed all 26 fixed controls in 30 seconds, the existing extended
host import control in 14 seconds, five native literal bindings in five seconds,
six previous literal controls in four seconds and ten port controls in five
seconds. The request's REV was mistyped; the retained wrapper log explicitly
identifies the actual built commit `2d361e5370`. The source initializer, repeated
reference, two equal-but-distinct objects, nonzero addend and zero-initialized
array are all covered. These are real normal-load/JIT controls, not trap execution.
The kernel `b45c634aaf` was pushed before its parent gitlink; compiler publication
followed the successful fixed sample.

Job 670 reparsed only the four measured families from retained current Source
units, refreshed their canonical prepared objects and used separate derived load
plans. It ran no whole-Source lowering or full normal census. All comparisons
below retain the final load verdict, with incomplete runs separate from refusal.

| Cohort | Current entries | Previous verified | Verified now | Additional gains | Losses | Rejected | Incomplete | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TRAP | 1,317 | 0 | 489 | 489 | 0 | 788 | 40 | 148 |
| State-preserving union | 1,350 | 17 | 506 | 489 | 0 | 804 | 40 | 146 |
| LEA | 206 | 29 | 79 | 50 | 0 | 123 | 4 | 107 |
| Per-CPU MOV64rm/MOV32rm | 822 | 316 | 340 | 24 | 0 | 439 | 43 | 282 |

These overlapping cohorts are never summed. Their prior images differ, so these
are cumulative cohort improvements rather than an isolated compiler-only causal
estimate. Each new cohort has zero `.str.` first diagnostics; missing terminating
diagnostics remain 11, 11, two and 34 respectively. No load infrastructure failures
were recorded in this run. [trap-literal-subset.csv](trap-literal-subset.csv),
[preserving-literal-subset.csv](preserving-literal-subset.csv),
[lea-literal-subset.csv](lea-literal-subset.csv) and
[percpu-literal-subset.csv](percpu-literal-subset.csv) preserve every comparison.
Three previously rejected TRAP/state-preserving identities are absent from the
current Source census. They were not loaded or counted as new admissions;
[literal-cohort-membership.csv](literal-cohort-membership.csv) records the omitted
identities. No previously verified member disappeared.

Borrowed from kprog, read-only through its raw public files:

- [README.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/README.md)
  supplies the object-identity approach: connect readonly objects through explicit
  symbols, extents and relocations, including distinct equal-byte objects. Here
  the proof-side identity is the retained LLVM global and the native allocation
  belongs to the existing ELF record. Its separate proof-map/DATASEC layout is
  left out because this pipeline already owns native record storage.
- [NativeLinkLiteral.lean](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/tv/NativeLinkLiteral.lean)
  separates the immutable initialized image premise, alias arithmetic and the
  resulting read. That separation guides the initializer/addend/readonly controls.
  Its theorem does not itself prove our C++ importer or physical ELF transport;
  those need the actual compiler and kernel observations above.
- [x86_sim_local_bpf.h](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/x86_sim_local_bpf.h)
  and [simulator-spec.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/simulator-spec.md)
  distinguish register widths, memory provenance, flags and observation boundaries.
  Those are useful per-opcode obligations. The simulator implementation stays
  outside this workspace: our approved route extends the existing kernel
  verifier's KOperation semantics and keeps the original native bytes.
- [fidelity/generate.py](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/fidelity/generate.py),
  [driver.c](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/fidelity/driver.c)
  and [reference_check.py](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/fidelity/reference_check.py)
  motivate paired CPU observations over boundary and deterministic random states.
  Our existing native-sequence harness now has 128 boundary and 896 random
  inputs per source form, retains mismatches, and reports executed verified and
  trusted programs separately. It adds a real indexed private-literal read and
  uses the normally verified program when available. Its observations cover the
  result, input memory, callee-saved registers and interrupt state; they are not
  kprog's complete architectural-state or canonical-reference comparison.
- [docs/design.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/docs/design.md)
  makes fault behavior part of faithful operation semantics. Our unchecked MSR
  continuation explicitly accounts for the handler's zero/preserve behavior;
  source CPU-context assumptions remain declared. Its full memory-fault model
  is not claimed by these load-only MSR controls.
- [kinsn/README.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kinsn/README.md)
  and [lean/README.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kinsn/lean/README.md)
  support proving a fixed verifier body and native emit against the same operation
  once. That matches the existing KOperation direction; their kernel tree,
  simulator, proofs and reported form counts were not copied, built or rerun here.

The hardware extension completed on the sole Native `b45c634aaf`. The first
attempts exposed two harness dependencies: a legacy private libbpf path and a
missing string-concatenation operator before guest unload commands. The runner
now takes the existing shared bpftool library explicitly and retains all failed
attempt logs. Its original raw-tracepoint entry checked a tracing context rather
than this fixture's actual C object, so only three forms used normal admission.
The source fixture now declares its real 40-byte input structure and uses the
existing tracing/replace native-function ABI for fidelity runs. The module calls
that native entry directly and compares the complete 64-bit return, with matching
typed program lookup. Normal refusals are preserved before a trusted retry.
No verifier rule or product call-path check changed for this harness repair.

Job 679, actual code `01f573aecd`, passed the fixed 26-case sample and the CPU
comparison: **47 source forms**, two feature states and 1,024 inputs per state,
**96,256 comparisons with zero mismatches**. Four forms execute normally verified
programs: scalar atomic XADD, MFENCE, CPUID and RDMSR; that is 8,192 verified-path
comparisons. The remaining 43 forms use the declared trusted tier, including the
indexed private-literal read; their 88,064 comparisons test code generation and
native object transport rather than a KOperation admission proof. The input mix
is 128 boundary values and 896 deterministic random values per form/state. Raw
full observations remain under `raw/kops-fidelity-20261113-fidelity-abi-lookup/`;
[fidelity.csv](fidelity.csv) retains compact per-form summaries for each completed
attempt. This supports those tested forms, observation boundaries and caller
premises; kprog's full-state refinement and Lean results are not claimed here.

The completed arithmetic and exchange batches use Native `b45c634aaf` and the
same complete November 12 baseline. Job 665 passed eighteen arithmetic controls
(twelve verified, six rejected) and the earlier ten update controls. Job 667
passed ten exchange controls (six verified, four rejected), eight condition
controls (six verified, two rejected), and the fixed 26-case sample. These wider
families differ from the earlier 334-entry update cohort; their totals are
reported separately.

| Completed source cohort | Entries | Verified | Rejected | Incomplete | Infrastructure | Gains / losses | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Arithmetic and bit updates, job 665 | 582 | 107 | 468 | 7 | 0 | 107 / 0 | 40 |
| Exchanges, job 667 | 75 | 11 | 64 | 0 | 0 | 11 / 0 | 27 |
| Port operations, job 685, Native 81b1d94c58 | 131 | 36 | 92 | 3 | 0 | 36 / 0 | 33 |

[arithmetic-subset.csv](arithmetic-subset.csv),
[exchange-subset.csv](exchange-subset.csv) and [port-subset.csv](port-subset.csv)
retain each comparison. The port cohort uses retained preparation; it was not
reprepared by this job. Its normal-load controls had already passed in job 669
after correcting a negative fixture's accidentally valid register allocation.
These cohorts overlap other source families and their gains are never summed.

Job 685 extends the existing CPU comparison to BSF-family scans, reverse scans,
leading-zero scans and register-indexed read-only memory BT. On Native
`81b1d94c58`, **51 source forms**, two feature states and 1,024 inputs per state
give **104,448 comparisons with zero mismatches**. The four new forms all execute
normally verified programs: 8,192 new-form comparisons. Together with the four
previously admitted forms, that is 16,384 verified-path comparisons in this run;
the other 88,064 comparisons retain the declared trusted tier. Raw evidence is
`raw/kops-fidelity-20261113-bits-cpu/`. This is the existing bounded CPU experiment,
not a complete architectural-state proof.

The first bit-range controls also exposed a native dependency-tracking bug:
32-bit results in R2 reached ordinary-helper precision backtracking, which assumes
R0 and reported `backtracking call unexpected regs 4`. The native-only repair
uses the verifier's existing all-scalars-precise fallback instead of inventing
independence between an opcode result and its inputs. Two read-only memory
fixtures additionally needed an explicit non-null branch. Job 684's raw failed
controls remain preserved; the corrected suite is tested before publication.

The corrected bit and thunk proofs completed in job 688. The initial Native
step built `bbefef00e3`; the fixed-sample target itself depends on Native and
rebuilt the sole image after the committed control-register extension. Thus
the fixed sample, subsequent controls, both cohorts and CPU comparison actually
use **`5e357c9eee`**, not the wrapper's initial kernel line. The extra build is
retained in `steps-kops-thunk-identity-20261113/verified-source-controls.log`.
Future batches keep kernel edits stable across all Native-dependent targets.

| New native semantics | Transfer and limit |
|---|---|
| BSF / BSR, TZCNT / LZCNT, 32 and 64 bits | Scalar inputs; bounded result for nonzero inputs or feature-defined zero behavior. Undefined zero results require an initialized scalar destination and remain unbounded. |
| Register BT and read-only memory BT | Register indices wrap within the operand; memory indices must fit the proven scalar word. Memory is read without a write transfer. SETcc plus MOVZX yields a Boolean scalar. |
| Register-preserving CALL thunk | Match the resident balanced save/call/restore/RET body and a no-argument void C callee. Preserve GPRs, retain Native option C/D obligations and original machine bytes. |

All sixteen corrected bit controls passed in five seconds: twelve verified,
four rejected. All eight thunk controls passed in four seconds: two verified,
six rejected. They cover an ordinary C call, target offset, extra instruction,
global definition shadowing, a false output declaration and scalar-as-pointer
use. The shadowing control caught a real proof/native mismatch in job 686:
temporary preserving proof regions hid a record-owned definition from the
first identity matcher. The corrected matcher examines the retained native
records, including hidden proof regions, and agrees with the existing JIT's
record-definition precedence over kallsyms. It uses no target-name allowlist.

| Job 688 source cohort | Prepared entries | Verified | Rejected | Incomplete | Infrastructure | Gains / losses | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Complete bit-operation family | 26 | 3 | 23 | 0 | 0 | 3 / 0 | 14 |
| CALL incident family | 2,494 | 107 | 2,346 | 41 | 0 | 107 / 0 | 240 |

The CALL ranking selects 2,501 original definitions; seven are absent from
current preparation and are not counted as executed or gained. Both cohorts
were reprepared through the existing shared Source/import pipeline, including
the private literal repair. The CALL cohort includes mixed opcode templates;
its gain is cumulative on the tested image rather than an isolated causal
estimate for the thunk matcher. The bit cohort's remaining failures are ordinary
pointer/scalar or offset refusals; the largest CALL diagnostics are likewise
ordinary scalar accesses and nullable per-CPU pointer arithmetic. These are
separate from final native-marker refusals.
[bits-subset.csv](bits-subset.csv) and [thunk-subset.csv](thunk-subset.csv) retain
every comparison. Cohort counts overlap and are never added to the complete
corpus count.

The same job passed **53 source forms**, two feature states and 1,024 inputs per
state: **108,544 CPU comparisons, zero mismatches**. Both new thunk forms execute
normally verified programs, including preserved values across the actual call.
Ten forms now use the verified tier, giving 20,480 comparisons; the other 43
forms give 88,064 trusted-tier comparisons. Raw evidence is
`raw/kops-fidelity-20261113-thunk-identity/`. Observation and source-context
limits remain those of the earlier CPU experiment.

Job 690 confirms the control-register/cache family on the same Native
`5e357c9eee`. Reads of CR0/CR2/CR3/CR4/CR8 produce unknown 64-bit scalars, with
no pointer capability. Writes consume the actual 64-bit GPR operand and retain
the source's CPU/translation-context premise under option D. WBINVD preserves
GPR/stack state and logical memory contents by writing back before cache
invalidation; INVD is not included. Original native bytes execute unchanged.
No ordinary-code check was added.

The fixed 26-case sample passed in thirty seconds. Ten load/JIT controls passed
in four seconds (seven verified, three rejected), covering the five readable
control registers, a write, WBINVD, scalar-as-pointer refusal, extra bytes and
an unsupported control register. Privileged CPU-state changes were not executed
by these controls. The incident source cohort contains **39 entries: 13 verified,
26 rejected, zero incomplete and zero infrastructure failures**, in thirteen
seconds. That is thirteen gains and zero losses against the complete baseline,
reported independently of the overlapping cohorts above.
[cpu-subset.csv](cpu-subset.csv) retains each row. Remaining native refusals
include mixed instruction sequences outside this completed family.

The official complete-corpus result remains **10,308 / 29,422**. This batch
performed only focused family verification. Narrow IN8/IN16 partial-register
semantics, descriptor-table operations, user-access calls and remaining mixed
templates continue before the single complete confirmation with VERIFIED.

Job 694 completed narrow IN8/IN16 immediate/DX input semantics on Native
`160298cb99`. Its first Native step built `0eaa12fce1`; the fixed-sample target's
Native prerequisite then incorporated the committed initialization repair.
Only that final image supplies the following execution evidence. The fixed
26-case sample passed, the ten earlier port controls retained six verified and
four rejected outcomes, and eight new controls passed in five seconds: four
verified, four rejected. These are normal load/JIT controls; no device I/O was
executed.

Narrow IN physically preserves untouched RAX bits. The result remains an
unknown full-width scalar, with only its low byte/word described as newly
initialized. The existing width metadata is descriptive under the current
verifier relaxations. Consequently, this native-only transfer additionally
requires either a previously fully initialized scalar RAX or an immediately
following actual AND-immediate on R0 that discards every untouched bit. It
does not invent zero extension or restore an ordinary-code check. Port inputs
consume the actual AL/AX/EAX and DX widths. Wider reads before normalization,
an incorrect port-register binding and scalar-as-pointer use are refused by
the focused controls.

The affected incident cohort completed in eighteen seconds: **70 entries,
16 verified, 53 rejected, one incomplete, zero infrastructure failures**.
That is sixteen gains and zero losses against the complete baseline.
[port-partial-subset.csv](port-partial-subset.csv) retains every comparison.
This cohort overlaps the wider port cohort and is reported independently.
The tested kernel was pushed before parent pointer `974b59685c`; the official
complete-corpus count remains 10,308 / 29,422.

Job 699 completes the descriptor and absolute-GS update batch on Native
`c5a9eba44c`, including VERIFIED's committed plain-kernel-load repair
`4248f7fced`. The first descriptor build failed before KVM because the new code
used a fixed-offset field absent from the current verifier; its existing
`var_off` representation supplies the offset. The first negative const-pointer
fixture was also valid: a C const-qualified parameter alone did not establish
a read-only allocation. The corrected fixture uses an actual read-only data
map and the existing map write-permission rule.

Long-mode LGDT/LIDT read ten bytes; SGDT/SIDT write ten bytes, retaining every
GPR. The proof reuses typed byte accesses and the existing stack-range/raw-helper
write machinery for packed stack objects. It retains original machine bytes,
pointer provenance, exact extents and option D for table/context discipline.
It does not claim to prove arbitrary descriptor contents or CPU-context setup.
The four opcode forms come directly from Linux's
`arch/x86/include/asm/desc.h`; the packed `desc_ptr` supplies the memory layout.

Absolute GS updates now use the same resident per-CPU displacement resolver as
GS loads. The resolver was factored rather than copied. A temporary abstract
GPR view of the per-CPU BTF aggregate is restored before continuation; it adds
no runtime GPR operation or address capability to a scalar input. Relocation
identity follows the existing JIT precedence, including record-owned global
definitions hidden by preserving proof regions. Existing arithmetic, exchange,
bit-test and condition transfers then apply to the resident field. LOCK bytes
and their SMP metadata remain intact. Ordinary code checks are unchanged.

| Job 699 normal-load controls | Expected verified / rejected | Observed | Seconds |
|---|---:|---:|---:|
| Descriptor reads/stores, packed stack, bounds and permissions | 8 / 6 | 8 / 6 | 5 |
| Absolute GS updates, exchanges, conditions and unsupported roots | 10 / 6 | 10 / 6 | 4 |
| Existing GS-load regression | 6 / 4 | 6 / 4 | 4 |

The fixed 26-case sample passed in thirty-two seconds. All control outcomes
above include normal verifier/JIT loading.

| Job 699 source cohort | Prepared | Verified | Rejected | Incomplete | Infrastructure | Gains / losses | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Descriptor incident family | 21 | 7 | 14 | 0 | 0 | 7 / 0 | 14 |
| INC/DEC incident family | 3,704 | 226 | 3,452 | 26 | 0 | 226 / 0 | 289 |

The INC/DEC inventory selects 3,715 definitions; eleven are absent from current
preparation and are not counted as executed. This incident cohort includes
mixed templates, unlike the earlier complete arithmetic cohort. Its gains are
cumulative on the tested image, overlap other families, and are never added to
them or the official full count. [descriptor-subset.csv](descriptor-subset.csv)
and [absolute-gs-subset.csv](absolute-gs-subset.csv) retain the comparisons.

The CPU comparison passed **59 forms, 120,832 comparisons, zero mismatches**.
All four new descriptor forms use normally verified programs, including
save/reload of the exact current descriptor while the existing harness pins
migration. Fourteen forms use the verified tier (28,672 comparisons); forty-five
use the trusted tier (92,160 comparisons). The two new balanced per-CPU
bookkeeping forms are among the trusted results. Their normal-load logs expose
a register-liveness bug: an operation preserving R0 was still treated as an
ordinary helper defining every caller-saved register. The native-only liveness
repair and explicit live-RAX regressions are checked separately before claiming
verified-path CPU execution for those two forms. Full raw observations remain
under `raw/kops-fidelity-20261113-descriptor-readonly/`.

The [kprog simulator specification](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/simulator-spec.md)
motivates retaining exact memory extents and requiring provenance facts to
follow actual values and the ABI. Here those obligations use Linux's existing
typed memory rules and resident per-CPU identity. Its workload instruction
subset is not used as a privileged-descriptor proof, and no simulator or new
runtime guard is introduced. Investigation of the original runtime-pointer
MOV partition found 222 prepared CALL-cohort objects with zero corresponding
native runtime records: the existing runtime-constant/capture lowering already
handles them. A proposed missing-runtime-patch diagnosis was therefore a false
positive for this pipeline, and no parallel patching implementation was added.

Job 703 validates Native `ea190d02c4`'s register-liveness repair. Native markers
now use their recorded GPR read/write masks rather than ordinary helpers'
caller-saved definitions. The ordinary-call branch is unchanged. Two fixed-RAX
controls reproduce a GS load/XADD result followed by a preserving GS update;
all eighteen absolute-GS controls pass (twelve verified, six rejected), as does
the fixed 26-case sample. The same 59-form CPU comparison again has 120,832
comparisons and zero mismatches. Both balanced absolute-GS forms now execute
normally verified programs. Sixteen forms use the verified tier (32,768
comparisons), and forty-three use the trusted tier (88,064 comparisons).
Raw evidence is `raw/kops-fidelity-20261113-native-live/`.

The verifier-only source comparison reuses job 699's exact prepared objects,
frame plans and constant pools, without re-extraction or recompilation. Its
baseline is that same 3,704-entry cohort's 226 verified entries. This comparison
completed in 214 seconds: **377 verified, 3,290 rejected, 37 incomplete and zero
infrastructure failures**. It adds **151 verified entries with zero losses**.
The 377 is the new cumulative result for this cohort, not an additional gain.
[native-liveness-subset.csv](native-liveness-subset.csv) retains every paired
verdict. The separate descriptor cohort remains 7 / 21, and neither result is
added to the complete-corpus number, which remains 10,308 / 29,422.

Job 706 completed the canonical Linux private-stack zero-add barrier and HLT
return-continuation family on Native `bf15e597d7`. The zero add leaves the
private stack word's bits unchanged, including any undefined bits, and creates
no initialization or scalar fact. LOCK ordering and original bytes remain.
HLT's returning interrupt frame preserves GPRs; whether and when it returns
continues to depend on source context/progress options D/E. No ordinary-code
check or runtime guard is added.

The fixed 26-case sample passed in thirty-one seconds. Eight focused controls
passed in five seconds (four verified, four rejected), covering the canonical
barrier, composition with MFENCE, an alternative replacement, STI/HLT, and
unsupported nonzero updates, other stack offsets, scalar addresses and invalid
patch boundaries.

| Job 706 source cohort | Entries | Verified | Rejected | Incomplete | Infrastructure | Gains / losses | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| ADD32mi8 incident family | 271 | 29 | 240 | 2 | 0 | 29 / 0 | 119 |
| HLT incident family | 8 | 0 | 8 | 0 | 0 | 0 / 0 | 9 |

The barrier ranking selects 272 definitions; one is absent from preparation
and is not counted as executed. These incident groups include mixed templates;
HLT opcode admission did not complete verification of any source entry in its
eight-entry group. [stack-barrier-subset.csv](stack-barrier-subset.csv) and
[halt-subset.csv](halt-subset.csv) retain each final verdict. Their counts are
reported independently of overlapping cohorts.

The existing CPU comparison passed **61 source forms, 124,928 comparisons,
zero mismatches**, in thirty-three seconds. Both new forms use normally verified
programs: eighteen forms give 36,864 verified-path comparisons, while forty-three
give 88,064 trusted-path comparisons. The HLT observation uses the harness's
actual process context with interrupts enabled; it does not establish progress
with interrupts disabled or prove arbitrary interrupt handlers. Raw evidence
is `raw/kops-fidelity-20261113-stack-barrier/`. The complete-corpus published
count remains 10,308 / 29,422; no full confirmation was run for this batch.


Job 709 completed native MOV stores on Native `66aa05e4a1`. The existing
memory-operation decoder now covers register and immediate stores at widths
8, 16, 32 and 64. It supplies the actual input state or sign-extended C7
immediate to the ordinary typed store path and skips the old-value read.
Stack initialization and pointer spills use that same path. Absolute GS's
proof-only root view preserves an overlapping R0 input and restores all GPRs.
MOV defines no condition flags and accepts neither LOCK nor a SETcc suffix.
No ordinary-code check or runtime instruction is added. Current ordinary
pointer-store and source-contract relaxations still apply; this is not an
additional ownership proof.

The fixed 26-case sample passed in thirty seconds. Twenty focused controls
passed in four seconds (fourteen verified, six rejected), including all eight
width/source forms, pointer-valued stores, GS stores, a live R0 input and
stack scalar/pointer initialization. Negative cases retain scalar addresses,
readonly storage, out-of-range accesses, FS, a wrong per-CPU symbol and an
extra instruction. These controls load programs; their CPU bookkeeping writes
are not executed.

The MOV-store incident cohort selects and prepares 231 entries. In sixty-nine
seconds it completes with **30 verified, 195 rejected, six incomplete, zero
infrastructure failures**, giving **30 gains and zero losses** against its
retained full-census baseline, where all 231 were rejected. This comparison
includes the intervening compiler/verifier changes and mixed templates; it
does not isolate thirty gains to this opcode change alone.
[store-subset.csv](store-subset.csv) retains all paired verdicts.

The hardware comparison passes **69 forms, 141,312 comparisons, zero
mismatches**, in thirty-three seconds. All eight new store forms execute the
normally verified program. Twenty-six verified forms give 53,248 comparisons;
forty-three trusted forms give 88,064. Partial stores compare the surrounding
input bytes as well as the full returned word. Borrowed from kprog's
[x86_sim_local_bpf.h](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/x86_sim_local_bpf.h)
and [simulator-spec.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/simulator-spec.md)
are exact memory workstreams and provenance from actual stored values. Its simulator
and generated Lean contracts stay outside this implementation; these bounded
processor observations do not prove refinement. Raw evidence is
`raw/kops-{store-controls,store-subset,fidelity}-20261113-store/`.
The published full count remains 10,308 / 29,422, pending the single joint
confirmation after the family batch.


Jobs 711/712 extend the existing memory-load decoder to ordinary typed
addresses and GS byte/halfword MOV, including zero-extending forms. A narrow
MOV preserves upper register workstreams: the proof forgets the ordinary load's
false zero-extension and requires either an initialized old scalar or an
immediate actual AND/shift which discards those workstreams. Width metadata alone
supplies no initialization fact. Plain native loads do not borrow the JIT's
probe-load fault fixup or context-layout conversion. Absolute GS reads now
reuse the existing native CALL/store symbol-identity resolver so a different
record's global symbol cannot impersonate resident per-CPU storage. Original
bytes remain; no ordinary-code rule or runtime guard is added.

Job 711 passed the fixed sample but exposed a fixture expectation error:
the ordinary privileged stack policy permits an uninitialized scalar read.
The observed unknown scalar is legitimate under that policy. The expectation
was corrected rather than adding a new stack check. Job 712, Native
`827c88c978`, passes the fixed 26-case sample in twenty-nine seconds, the
expanded 25 controls in four seconds (sixteen verified, nine rejected), the
old ten GS controls in three seconds and twenty MOV-store controls in three
seconds. Positive cases include stack scalar/pointer reads, partial results,
initialized upper lanes, same-register address/result and readonly memory;
negatives include uninitialized upper lanes, bounds, scalar addresses, FS,
wrong roots, additional instructions and global-symbol shadowing.

The load incident cohort selects 4,672 definitions; seven are absent from
preparation. Its **4,665 executed entries finish with 665 verified, 3,865
rejected, 135 incomplete and zero infrastructure failures**, in 661 seconds
including preparation. Against the retained full-census baseline (4,646
rejected and nineteen incomplete), this is **665 gains and zero losses**.
It includes intervening generic compiler/verifier changes and mixed templates;
these gains are not attributed solely to the new memory-load rule.
[load-subset.csv](load-subset.csv) preserves every verdict. This cohort overlaps
the GS and update cohorts and is never summed with them.

The existing CPU comparison passes **75 forms, 153,600 comparisons, zero
mismatches**, in forty-six seconds. Twenty-eight forms execute normally verified
programs (57,344 comparisons), and forty-seven retain the trusted route
(96,256 comparisons). Both new byte/halfword merge forms are normally verified.
The four new pure-load forms remain trusted under the harness entry contract;
their observations establish native transport, not verified execution of those
forms. The focused normal-load controls above establish admission under their
bounded typed contracts. No full architectural-state or Lean refinement proof
is claimed. Raw evidence is `raw/kops-{load-controls,load-subset,fidelity}-20261113-load-identity/`.
The complete-corpus published count remains 10,308 / 29,422.


Job 715 supplies an explicit ordinary C object-use site in the four pure-load
CPU fixtures and includes that value in the returned checksum. This is fixture
setup, shared by Native and BPF, not a new product-path load or verifier rule.
The existing Source option B metadata can now establish the harness argument's
object contract before the native load. All six new load/merge forms execute
the normally verified program. The same **75 forms, 153,600 comparisons and
zero mismatches** finish in thirty-three seconds; thirty-two verified forms
account for **65,536 comparisons**, and forty-three trusted forms for 88,064.
This supersedes job 712's trusted pure-load observation for these changed
fixtures; job 712's original evidence and limits remain above. Raw evidence is
`raw/kops-fidelity-20261113-load-context/`. No source cohort or full-corpus
confirmation was repeated for this fixture-only change.

To order the next batch, a parallel read-only inspection resolves the fresh
cohort's native-helper diagnostics to their retained ELF record offsets, then
uses LLVM MC on those actual record bytes. Of 491 such entry diagnostics,
489 resolve to retained records (277 distinct byte/metadata forms); two are
unresolved by this diagnostic join and are excluded from the opcode table.
This is a cohort diagnostic, not another full-tree census or an admission
filter. It avoids treating a source template already lowered by the compiler
as an outstanding native operation.

| Leading actual native record in the refused load cohort | Entries |
|---|---:|
| LOCK CMPXCHG64 + SETcc + MOVZX32 | 272 |
| Direct CALL | 57 |
| Multi-instruction register/stack/CALL sequence | 16 |
| MOVSB with alternatives and exception metadata | 11 |
| GS INC64 | 8 |
| GS MOV16 | 7 |
| GS MOV32 | 7 |
| GS INC32 | 7 |

[remaining-native-records.csv](remaining-native-records.csv) retains the twenty
leading decoded forms. The next batch prioritizes the comparison/exchange
family, investigating its scalar-only operand/value rule and typed pointer
results, with actual old/new values through the ordinary store contract.
For CMPXCHG, RAX always contains the pre-operation memory value: on success
it already equals that word, and on failure hardware loads it. That observation
permits one generic typed transfer, without joining an invented pointer from
the condition flag. This is a proposed transfer, not a completed proof or a
claim that all 272 entries share the same remaining operand failure. The
readonly-LEA identity/extent design is recorded in the workstream coordination file
for the following batch. The complete-corpus count remains 10,308 / 29,422.


The next batch uses Native `1daf7a4ba8`: KOPS `42b186273d` supplies typed
exchange and halfword operations, while VERIFIED's following shared-file
commit also captured the readonly-LEA implementation and its own address-word
relaxation. This actual combined kernel is the tested identity. History is
preserved, and the results below include both workstreams' intervening changes.

The existing RMW path now passes the actual replacement into the ordinary
store path. A full-word XCHG/CMPXCHG result retains the pre-memory type and
value state. CMPXCHG's accumulator equals pre-memory on both outcomes: success
already equals it, failure loads it. A condition result overwriting that
register takes precedence and receives only a scalar boolean. Byte/halfword
results retain conservative unknown initialized upper lanes; 32-bit results
zero-extend. Arithmetic XADD remains scalar. The same decoder now covers
16-bit RMW and GS/LOCK/operand-size prefix combinations. An overlapping GS
value operand retains its original incoming capability before the proof-only
current-CPU address selection, including indirect GS.

Readonly LEA uses a local relocation and one local STT_OBJECT covering its
readonly allocated section. The existing ELF builder supplies that object's
original initializer and extent. A standalone address gets a readonly memory
view with its actual addend and a fresh verifier identity. One following
MOVZX may read that same allocation at a bounded scalar index. Equal bytes
elsewhere supply no alias; no byte search or digest is used. Unsupported
shapes keep the old native-marker refusal. Original machine bytes remain.
Borrowed are the object-image/identity/extent premises from
[NativeLinkLiteral.lean](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/tv/NativeLinkLiteral.lean)
and the width/provenance separation in
[x86_sim_local_bpf.h](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/x86_sim_local_bpf.h).
The simulator and generated Lean contracts are not imported; the processor
comparison is bounded evidence rather than a refinement theorem.

Job 720 passed the fixed 26-case sample, then exposed an expectation error:
three deliberately wrong stored-value cases are accepted because the current
ordinary `check_btf_pointer_store` returns zero, as required by the pending
check policy. The controls were corrected rather than restoring a check.
Acceptance therefore establishes neither valid stored-value types nor field
ownership/lifetime. Job 722 passes typed exchange 10/2, halfword RMW 12/4,
readonly 6/10, old exchange 8/2, conditions 6/2, stores 14/6, LEA 6/4 and
literal binding 5/0 (verified/rejected). Each group takes three or four seconds.
The task-parent writes in typed controls are loaded, never executed.

| Job 722 source cohort | Entries | Before verified | After verified | Rejected | Incomplete | Gains / losses | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| CMPXCHG64/XCHG64 intersection with job 712 preparation | 1,229 | 21 | 37 | 1,135 | 57 | 16 / 0 | 295 |
| Halfword RMW incident definitions | 30 | 0 | 14 | 16 | 0 | 14 / 0 | 28 |
| LEA cohort, initial resource-limited run | 206 | 79 | 83 | 117 | 6 | 5 / 1 incomplete | 48 |

The exchange inventory selects 1,388 definitions; its retained preparation
intersection contains 1,229, so this is not the entire incident family.
[typed-exchange-subset.csv](typed-exchange-subset.csv) and
[half-rmw-subset.csv](half-rmw-subset.csv) retain their complete verdicts.
Cohorts overlap and are never added. The readonly comparison reuses the old
206-entry preparation. One previously verified entry became incomplete; its
entire five-entry guest batch reports zero load rows and `Killed` in stderr,
without a verifier rejection. The initial result, including that apparent
loss, is retained in [readonly-subset-initial.csv](readonly-subset-initial.csv).
Job 727 retries the whole 206-entry cohort with 8,192 MiB guests and one loader
per guest, running independent guests in parallel inside a 40 GiB job budget.
Job 727 completed in 216 seconds on the retained Native `1daf7a4ba8`
image (the image last written at 13:26 UTC; job 723 performed no Native
relink before the retry). It gives **84 verified, 120 rejected and two
incomplete**, with **five gains and zero losses** against the same 79-verified
baseline. All 79 old verified entries are retained, including the entry in
the previously killed batch. Three gains were rejected in the baseline and
two were incomplete. The remaining incomplete entries report the 32,000,001
processed-instruction limit and the 65,537-jump complexity limit. This
replaces the initial resource-limited result when reporting the cohort;
[readonly-subset.csv](readonly-subset.csv) retains every comparison. The
initial CSV and all raw output remain. The checkout had advanced to
`7bd01bc8da` when the retry started, but this target does not rebuild Native;
that source identity is not the image that admitted these entries.

The CPU comparison completes **84 forms, 172,032 comparisons, zero mismatches**
in thirty-four seconds. All nine added forms and the previously trusted
indexed readonly literal form now execute normally verified programs.
Forty-two verified forms give **86,016 comparisons**; forty-two trusted forms
give 86,016. Observations include pointer exchange, successful and failed
pointer/scalar comparison-exchange, retained high halfword workstreams, condition
results and readonly address/indexed reads. These are return/memory/callee-save/
interrupt observations under the harness context, not all architectural state
or a full safety proof. Raw evidence is `raw/kops-fidelity-20261113-exchange-policy/`.

A read-only follow-up of actual direct CALL records finds 57 entries naming
eleven distinct callees: forty entries lack a resident BTF function prototype;
seventeen have a void/no-argument prototype. This informs the next generic
callee-body/fault/ABI work; no callee-name admission list is introduced.
The complete-corpus published count remains 10,308 / 29,422. No full
confirmation was run for this batch.


The fault-access batch uses Native `26f2f17489`. KOPS `7bd01bc8da`
adds resident read-leaf and preserved stack-token semantics; `4ee70237cb`
adds write-leaf semantics. VERIFIED's following commit repairs the ordinary
address-word origin that caused fixed positive cases 27 and 32 to fail.
Job 733 built this combined image in 348 seconds and passed all **33** fixed
sample verdicts in thirty seconds. The earlier failed samples remain raw.
The kernel was published before the parent pointer by VERIFIED; these
combined commits had been published before the successful sample completed.

The call proof resolves the existing ELF relocation to the actual resident
text, with the same all-record symbol-shadow rule as the JIT. It matches
instruction effects and exception-table identity, without callee-name lists
or invented BTF prototypes. Read leaves consume AX, return a full-width
scalar error in AX and scalar data in DX, and prove the exact fault
continuation that zeros DX. An i32 C output never supplies a false
zero-extension fact for the native negative 64-bit error. Checked write
leaves use the actual SAR63/OR address clamp, so successful writes stay in
the lower user half and establish no kernel stack/object facts. Unchecked
write leaves can reach kernel memory: they use the existing typed/bounded
stored-value path, excluding tracked stack/map cells because a conditional
fault cannot establish initialization. Heap field values are not tracked,
as on the existing conditional CMPXCHG path. Both write returns set ECX,
so their error is a zero-extended scalar. The checked body overwrites BX;
the unchecked body preserves its incoming state despite its declared
clobber. Source C/D context and alias assumptions remain explicit. These
rules do not establish complete user-memory safety, ownership or lifetime.

The exact balanced THUNK body now preserves optional abstract SP input and
output masks. Two normal-load controls apply the masks observed in Source
records to unchanged CALL bytes; they test the verifier state transfer.
Actual fixed-register frontend/lowering transport is exercised by the two
processor THUNK cases. An initial attempt to feed x86 frontend IR directly
to BPF codegen failed its required target/layout precondition (job 732);
that produced no KVM verdict and remains raw. Native-only eight-byte result
coercions are also corrected: the existing coercion routine requires less
than eight bytes. New CR3 and FLAGS conditional dereferences ensure full
results cannot be falsely reduced to zero and prune a bad branch.

| Job 734 normal-load control | Verified | Rejected | Seconds |
|---|---:|---:|---:|
| Fault-recovering read widths and unsupported continuations | 8 | 4 | 3 |
| Checked/unchecked writes, scalar results and conditional stores | 9 | 7 | 3 |
| THUNK bodies and observed stack-token masks | 3 | 7 | 3 |
| CPU state including full-width conditional negative | 7 | 4 | 3 |
| FLAGS including full-width conditional negative | 6 | 5 | 4 |
| Existing exchange / existing stores | 8 / 14 | 2 / 6 | 3 / 4 |

All expected verdicts pass. The processor comparison passes **93 forms,
190,464 comparisons, zero mismatches** in 33 seconds. Forty-eight normally
verified forms give **98,304 comparisons**; forty-five trusted forms give
92,160. New checked reads and four write forms execute normally verified;
the unchecked null write stays trusted. Two successful unchecked-read
fixtures also stay trusted because their entry is nullable and pointer
arithmetic precedes the call; their opcode proof passes its separate load
controls. The fixture is subsequently refined with the same original C
object read in both native and BPF sources to establish its ordinary source
object contract. That later fixture is not the source tested by job 734.
Raw is `raw/kops-fidelity-20261113-fault-access/`. The boundary/random paired
processor method follows [kprog/fidelity/driver.c](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/fidelity/driver.c);
resident Linux exception bodies supply the fault semantics rather than a
separate simulator. Per-operation reasoning is borrowed from
[kprog/docs/design.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/docs/design.md),
with its simulator and Lean proof machinery left outside this pipeline.
Observed return, memory, callee-save and interrupt state do not constitute
an all-state refinement theorem.

The CALL inventory selects 2,501 incident definitions; the retained job 712
preparation intersects 1,048 of them. In 87 seconds the intersection gives
**68 verified, 963 rejected, 15 incomplete, two load infrastructure failures**.
There are **17 gains and one previously verified infrastructure failure**
against its own 52-verified baseline. The lost row cannot resolve an ordinary
LDIMM64 private string symbol in the new Native image; another ordinary
private object is unresolved too. This is distinct from native ELF literal
binding and is being diagnosed with the compiler owner. It is not reported
as zero losses. [call-subset-initial.csv](call-subset-initial.csv) preserves
all rows. These compound changes include intervening typed-exchange and
address-word work; they cannot be attributed solely to CALL semantics or
added to overlapping cohorts. The complete-corpus number remains
10,308 / 29,422; the one final whole-tree confirmation is still pending.

The retained plan's object paths point to mutable canonical preparation
products; job 723 regenerated those products. Thus the intersection preserves
its entry selection and frame/pool plan, not byte-identical compiled inputs.
Both unresolved ordinary literals lack `globalUnnamedAddr`; the second one's
address is stored in an extack object. The current constant-copy policy
correctly leaves those address-significant objects live. The compiler owner
has the original initializers and debug identities for an identity-preserving
binding repair. No suffix guess or equal-byte alias is substituted.


Job 738 completes the refined fixture on the same Native `26f2f17489`
image in 34 seconds: **96 forms, 196,608 comparisons, zero mismatches**.
Fifty-three normally verified forms give **108,544 comparisons**; forty-three
trusted forms give 88,064. Successful read data now varies with the generated
state rather than using only the low byte of an aligned address. The shared
original C read establishes the fixture object's existing source contract;
all four successful read widths now execute normally verified, alongside
all four successful write widths. Checked/faulting read returns and the
checked write also execute normally verified. The unchecked null write
remains trusted. The earlier 93-form raw result remains; the fixture-only
refinement does not change or rerun a source cohort and supplies no new
whole-tree admission count. Raw is
`raw/kops-fidelity-20261113-fault-source-contract/`.

Job 739 runs the committed actual-record diagnostic in one second.
[remaining-call-records.csv](remaining-call-records.csv) contains **73
matching record candidates in 24 classes** within this 1,048-entry CALL
intersection. None of the referenced objects has a timestamp newer than
this census. Offset matching still does not independently establish the
native instruction flag or immutable input identity, so these are diagnostic
candidates, not admissions. Nineteen candidates have complex stack/register
and multi-call streams across four shapes; fourteen carry MOVSB and three
STOSB with alternatives and exception tables. Several other candidates use
already-supported update opcodes, so their operand/context proof must be
examined before adding any opcode. These counts do not generalize to the
whole tree or add to source gains. The next body-semantics work starts with
those complex-call and string-operation families, retaining actual patch and
fault continuations.

## Private-literal provider freshness, job 742

The observed missing-kernel-symbol class was refreshed using the existing
parallel unit make graph and the actual Source importer dependencies. A
provider's retained lowered body could precede its original Source, leaving
old compiler-local literal names in `.ksyms`. For example, the retained
provider referenced `.str.45.19013` while current Source owned
`.str.45.19021`. The unnamed-address copy policy and original initializer
remain authoritative; address-significant objects keep their Native binding.
The importer now records its actual provider units, packaging releases its
memory reservation before make refreshes those units, and only affected
packages are retried. Missing provider artifacts use the same path.

Host jobs 743 and 746 passed the extended existing provider-refresh control
in 49.92 and 53.34 seconds. These are host diagnostics. Real KVM job 742
then rebuilt Native from kernel `0eb9cecd02` and passed all 33 fixed Source
controls (16 verified, 17 rejected). Its 350-second control stage includes
that Native rebuild. The literal stage took 403 seconds including root and
provider make refresh, packaging, and normal-verifier guests.

| Own observed missing-symbol cohort | Entries | Before | Verified | Rejected | Incomplete | Load infrastructure |
|---|---:|---|---:|---:|---:|---:|
| Job 735 field cohort | 27 | 27 load infrastructure | 0 | 27 | 0 | 0 |
| Job 734 CALL cohort | 2 | 2 load infrastructure | 1 | 1 | 0 | 0 |

[literal-field-binding-subset.csv](literal-field-binding-subset.csv) and
[literal-call-binding-subset.csv](literal-call-binding-subset.csv) preserve
each cohort separately. Every selected definition prepared, and neither
cohort retains a missing-symbol first diagnostic. The field cohort gains
zero verified definitions: nine now stop at readonly-memory writes, and
others reach ordinary bounds or scalar-pointer refusals. The CALL cohort
recovers the previously verified format-string entry; its other entry reaches
a recursive-call refusal. These two rows overlap the earlier CALL cohort;
they are not an independently additive gain or a whole-family rerun. Native
was rebuilt between the old and new observations, so this measures the
combined current pipeline, not an isolated verifier-opcode delta.

Raw evidence is `raw/kops-literal-source-subset-20261113-provider-fresh/`
and `raw/verified-source-controls-20261113T182114Z/` in the persistent tree;
job 742's stage logs retain producer commands, provider dependencies, and
normal-load diagnostics. Copying is still authorized by original LLVM object
identity and initializer, never byte search or generated name aliases. The
borrowed object identity/extent principle remains
[NativeLinkLiteral.lean](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/tv/NativeLinkLiteral.lean);
its separate simulator/proof pipeline is outside this implementation.

## REP byte transfers, primary instruction semantics

Kernel `d8a1b60a96` models REP MOVSB and STOSB with their actual implicit
registers. Normal completion leaves count zero. An EX_TYPE_UACCESS record
whose fault PC is the REP and whose continuation is its end permits remaining
count from zero through the original count. Conditional partial completion
establishes no initialization of unwritten stack bytes. The destination must
retain an existing bounded writable heap/BTF view, and a copy source must
pass the existing readable-range rule. No scalar address gains a pointer
capability. Advanced address outputs are conservatively scalars; AX and the
abstract SP token stay unchanged for REP itself.

The matcher retains the original ELF, exception records, and alternative
records. A single alternative spanning the primary is admitted here only
when its replacement is inactive under the verifier's boot CPU features.
An active CALL replacement still needs its own semantics and follows the
existing trusted route. Current captured FSRM and FSRS features both select
REP. This result is conditional on that CPU-feature environment, together
with the source's DF-clear execution discipline (option D); it is not a
proof of the replacement routine on another CPU. Runtime code is unchanged.

Job 751 rebuilt the sole Native image in 232 seconds and passed the fixed
33-case sample (16 verified, 17 rejected) in 29 seconds. Twenty new normal
load controls passed in three seconds: 9 verified, 11 rejected. They cover
plain and faulting copies/fills, inactive and active alternatives, wrong
exception metadata, readonly and short destinations, unknown length, scalar
addresses, stack writes, and zero length.

The first CPU comparison completed 101 forms, 206,848 comparisons and zero
mismatches in 34 seconds. Of these, 54 normally verified forms account for
110,592 comparisons. Four new REP forms reached the new opcode semantics,
then required the trusted tier for a subsequent scalar/address subtraction:
their pointer-progress observations exceed this deliberately conservative
address model. The zero-length REP form verified. The raw initial run keeps
that distinction. Additional fixtures compare memory/count observations
separately and include length eight; their rerun is pending at this entry.
The same original C runs natively and through the production lowering.
The borrowed state/width/fault distinction remains
[simulator-spec.md](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/x86/simulator-spec.md);
the bounded processor comparison follows
[kprog/fidelity/driver.c](https://raw.githubusercontent.com/eunomia-bpf/bpf-benchmark/master/kprog/fidelity/driver.c).
The separate simulator and Lean pipeline remain outside this implementation.

The source inventory selects 210 MOVSB/STOSB-incident definitions. Its
intersection with the retained job-734 preparation has 81 entries, all
previously rejected or incomplete. In ten seconds, this subset yields zero
verified, 73 rejected, 5 incomplete, and 3 load-infrastructure failures:
zero verified gains, with no previously verified row in this intersection.
[strings-subset-initial.csv](strings-subset-initial.csv) preserves each row.
The three binding failures name compiler-local literals after the Native
rebuild; the existing freshness mechanism will be checked on that complete
missing-symbol class. Other first diagnostics include fourteen unknown
native records and fourteen sleepable-call refusals. This is not all 210
incident definitions, an isolated opcode delta, or a completed alternative
CALL family. Its canonical objects are mutable and overlap earlier cohorts.

Job 750's extended operand reader found 66 complete current records with
matching current native markers, across 22 classes. Thirty-one referenced
objects are newer than the old census, and seven old diagnostic offsets no
longer identify a complete current record. These are current diagnostic
candidates, not seven recovered admissions.
[remaining-call-operands.csv](remaining-call-operands.csv) preserves the
operand forms. The complex stack streams match the generic `call_on_stack`
shape in `arch/x86/include/asm/irq_stack.h`; their stack/context and typed
call effects still need semantics. Raw evidence is
`raw/kops-native-records-20261113-call-operands-retry/`,
`raw/kops-string-controls-20261113-rep/`,
`raw/kops-fidelity-20261113-rep/`, and
`raw/kops-string-subset-20261113-rep/` in the persistent tree.

## Active transfer alternatives and their resident leaf effects

Kernel `372152f415` adds the active CALL alternative for bounded byte-copy
and fill sequences. The existing external relocation identity resolves the
actual resident target; no helper-name list identifies its behavior. Its
instruction and branch bytes establish byte, word, and 64-byte transfer
paths, and every reachable memory operation must carry its own existing
EX_TYPE_UACCESS continuation. Copy's large path currently models the
resident ERMS REP arm; the alternative MOVSQ implementation on another
feature selection retains its trusted route. The fill body consumes full
RAX for its word stores. A copy can change only AL on a short path or leave
RAX unchanged at zero length or a fault, so its declared clobber never
fabricates initialization of previously unread bits. Address outputs remain
conservative scalars. This changes native-sequence admission only.

Job 770 passed all 38 current fixed Source controls in 30 seconds, then
26 REP controls in three seconds (11 verified, 15 rejected). The six added
cases cover active copy/fill, symbol shadowing, a non-entry call addend,
a mismatched fill/copy replacement, and zero-count copy with uninitialized
RAX. The latter reaches the opcode semantics and then rejects `R0 !read_ok`
at its actual read; an unavailable prerequisite kfunc did not cause the
negative result. Kernel commit was pushed before parent pin `94fa9c13d0`.

The sole Native image was replaced at 22:01. A cancelled job-766 wrapper
left its independently sessioned profiling child running; that child built
the current source while satisfying the Source-control prerequisites. Its
exact remaining descendants were listed and stopped at 22:06 with raw
retained. Job 770 then ran the normal Native target (14 seconds, incremental
no-op), the fixed sample and the focused tests against that same image.
The failed cancellation receipt alone does not describe the orphan's work.

The 107-form processor comparison completed 219,136 comparisons in
32 seconds, with zero differences. The 58 normally verified forms account
for 118,784 comparisons; 49 forms used the trusted tier. New forced-CALL
copy/fill forms include counts zero through 128 and compare their full
source/destination buffers and returned checksum. These two forms still
use the trusted tier; their normal logs end at a verifier summary without
a terminating diagnostic. Thus their processor agreement establishes the
lowering's bounded execution behavior, while the separate small normal-load
controls establish admission of the matched CALL effects. It does not
establish normal admission of these larger fixture programs, faulting
execution, all CPU feature selections, or a formal refinement theorem.
The existing four memory/count-only primary REP forms now verify and
include length eight. Pointer-progress forms still encounter the ordinary
scalar/pointer-subtraction rule after the conservative opcode effect.

The same 210-definition inventory again intersects the retained preparation
in 81 entries: zero verified, 74 rejected, five incomplete, two load
infrastructure failures in 12 seconds. There are zero verified gains and no
previously verified entries in this cohort. [strings-subset-active.csv](strings-subset-active.csv)
retains every row. It overlaps the earlier CALL and REP cohorts; Native,
ordinary rules, and mutable canonical objects changed together, so this is
not an isolated causal opcode delta. The complete three-entry missing-literal
class from the first REP run is being refreshed separately through the
existing root/provider make path. No new whole-tree confirmation was run.

Raw evidence is `raw/steps-kops-rep-active-20261113/`,
`raw/verified-source-controls-20261113T220650Z/`,
`raw/kops-string-controls-20261113-rep-active/`,
`raw/kops-fidelity-20261113-rep-active/`, and
`raw/kops-string-subset-20261113-rep-active/`.
The borrowed kprog distinction between instruction effects, fault progress,
and processor comparison remains the previously cited simulator specification
and fidelity driver. Resident Linux instructions and exception metadata
supply this implementation; its separate simulator and Lean proof pipeline
are not imported into admission.

Job 770 completed the entire three-entry missing-literal class in 305
seconds, including root/provider refresh. All three normal loads now bind
their previous missing objects: zero verified, two ordinary sleepable-kfunc
refusals, one incomplete (`-95`, no terminating verifier diagnostic), zero
load-infrastructure failures. [literal-string-binding-subset.csv](literal-string-binding-subset.csv)
retains the comparison. This is zero verified gain; resolving a binding
failure is not counted as verification. The unfinished row is not assigned
to an opcode or pointer class without a terminating diagnostic.

Job 773 retained the normal-load errno in the same processor harness.
The two large CALL forms return `-28` (ENOSPC): their 32-KiB verifier-log
buffer is exhausted. This does not establish that the semantics or the
program was refused. All 219,136 hardware comparisons still agree, with
58 verified and 49 trusted forms under that old log allocation. The existing
harness now grows its log to the kernel-reported `log_true_size` and retries
the normal load before considering a trusted fallback. The follow-up's
actual verdict will replace this diagnostic limitation when it completes;
these earlier results and raw logs remain retained.

Job 776 resolves the log-allocation limitation on the unchanged 22:01
Native image (`372152f415`): both large CALL copy/fill programs verify
normally. Their kernel-reported log sizes are 169,478 and 169,093 bytes;
the earlier 32-KiB allocation alone prevented a successful normal load.
The existing harness now uses that reported length, preserving the normal
load's actual result before trying the trusted tier. No verifier rule was
changed to recover these two fixture admissions.

This run includes the new 108th form: a copy starts eight initialized bytes
before a real vmalloc guard page, then recovers a read fault when its count
crosses that boundary. Count ranges from zero through 128, and the harness
compares the entire original/compiled input objects, returned remainder,
callee-save registers and interrupt state. Both oracles share the same
initialized prefix; the guard is real rather than a fabricated pointer
extent. This form uses the trusted tier after the normal load refuses its
scalar source address; it is bounded fault-recovery execution evidence,
not normal verification of that source contract.

All 221,184 processor comparisons agree in 33 seconds: 60 normally verified
forms contribute 122,880 comparisons, and 48 trusted forms contribute
98,304. The earlier 107-form results remain recorded. These are form counts
inside the hardware fixture, not additional verified-source definitions.
The runtime capture is `raw/kops-fidelity-20261113-rep-log-size/`.
The wrapper printed the then-current source checkout `9a9f07f9c8`, which
had not yet rebuilt Native; that printed source revision does not change
the image used by job 776. The subsequent sole Native rebuild and
`clearcpuid=erms` comparison test the MOVSQ arm separately.

The MOVSQ fallback extension is committed as kernel `9a9f07f9c8`, with
its exact aligned-word path and each memory instruction's byte-tail or
remaining-word recovery. Job 777 attempted its sole Native rebuild but
failed after 186 seconds at objtool processing `.vmlinux.export.o`:
`elf_open_read: gelf_getehdr failed: invalid 'Elf' handle`. Kbuild removed
that failed build output itself. The retained `.cmd` records a previous successful command, not the
failed invocation: its LD conversion step cannot be assumed to have run in
the failure. The actual failed output was unavailable for inspection.
Subsequent inspection found that `build/.config`, `include/config/auto.conf`
and `include/generated/autoconf.h` were all rewritten at 22:31:08 during
this Native build, changing to GCC 13.3 and `CONFIG_LTO_NONE`. The tracked
configuration still requires Clang 18 and full Clang LTO. Kbuild defines
`cmd_ld_single`, the IR-to-ELF conversion before objtool, only under
`CONFIG_LTO_CLANG` (`scripts/Makefile.lib:245`). This configuration drift
can therefore suppress conversion in an inner make while its outer Clang
invocation still emits bitcode. The concurrent configuration writer remains
unidentified; neither a defective LD-wrapper output nor a corrupt opcode
proof is established by this failure. This shared-link failure was handed to VERIFIED with the exact
command and log. No retry deletes an output or bypasses objtool.

No fixed sample or processor run with `clearcpuid=erms` executed in job
777. Its currently published semantics remain untested on that feature
selection. VERIFIED pushed its later `ec4ce832cf` together with the KOPS
ancestor while this build was in progress, before the pending gate; this
publication is not reported as a passed KOPS test. The sole bootable Native
image remains the 22:01 `372152f415` image. Local follow-up `d33dba43bd`
reduces the resident-body scratch array from 158 to its required 113 bytes
after the compiler warned about the inlined verifier's frame size. That
follow-up is committed, untested and unpushed at this entry.

## MOVSQ alternative confirmed with ERMS disabled

Job 785 restored the tracked Clang 18 / full-LTO configuration through the
existing build entry, then rebuilt the sole Native image from `d33dba43bd`
in 339 seconds. Its 22:58:57 image passed the 38 fixed Source controls
(18 verified, 20 rejected) in 29 seconds and the 26 REP controls
(11 verified, 15 rejected) in four seconds. These gates also include
VERIFIED's ordinary readonly-memory relaxation; their expected verdicts
were unchanged. The smaller native-proof buffer preserves its required
113-byte maximum, but the compiler's overall 1304-byte verifier-frame
warning remains; this entry does not claim that warning was eliminated.

The processor comparison booted that same image with `clearcpuid=erms`.
The retained command line contains the parameter, the kernel reports
force-disabling ERMS, and all four recorded CPU flag lists omit `erms`.
Thus its resident copy helper uses the aligned MOVSQ fallback. The complete
108-form run took 33 seconds: 221,184 comparisons, zero differences,
60 normally verified forms (122,880 comparisons), and 48 trusted forms
(98,304 comparisons). Large copy/fill forms both verify normally; the
real guard-page partial-fault form still runs at the trusted tier after
the source-address refusal. This exercises the fallback's successful and
fault-recovery execution without granting that source a pointer capability.
It is bounded processor evidence, not a full refinement proof or a claim
about every CPU feature selection. The previous default-feature run 776
remains a separate observation and is not added to this run's counts.

Kernel `d33dba43bd` was pushed after the actual gates, before parent pin
`5bb5789bb3`. Raw evidence is `raw/steps-kops-rep-movsq-retry-20261113/`,
`raw/verified-source-controls-20261113T225926Z/`,
`raw/kops-string-controls-20261113-rep-movsq-retry/`, and
`raw/kops-fidelity-20261113-rep-movsq-retry/`. A separate same-family Source
subset follows this successful gate. The maintainer's newly assigned AOT
boot repair uses this current Native and the shared pipeline; the old AOT
artifact's trace evidence remains scoped to its unchanged 15:13 build until
that pipeline replaces it.

The subsequent complete retained Source intersection, job 786, finished in
28 seconds on `d33dba43bd`: 81 entries, zero verified, 75 rejected, six
incomplete, and zero load-infrastructure failures. It has zero verified
gains and zero losses against job 770's same intersection, whose baseline
already had zero verified entries. [strings-subset-movsq.csv](strings-subset-movsq.csv)
retains every row. This Source run used the normal boot feature selection;
the separate 785 processor run forced the MOVSQ path. Neither count is a
claim about all 210 incident definitions or an isolated opcode delta.
Current ordinary diagnostics include sleepable user-copy calls and nullable
or scalar addresses; canonical prepared objects and ordinary verifier rules
changed since the earlier baseline. Infrastructure recovery is not added
to verified admissions.

The maintainer's 23:00 AOT boot-repair assignment now has separate queued
writer stages for units, export, and link followed by one protected boot.
The boot reuses the existing component-composition probe with explicit
`loglevel=8`, leaving kernel-data write protection enabled. The export is
required to regenerate actual JIT objects after the fixes; it is not the
final all-family measurement confirmation, and no new official whole-tree
count is published here.


## Isolation verifier base and instruction preservation on will

After the Workspace split, will prepares the single Native verifier base;
phobos owns AOT image building and boot. Job 613 rebuilt will's base from
kernel `23fc2d8d2d` for `04-isolation` with `CONFIG_EBPFOS_KOPERATION=y`.
The Native stage took 988 seconds. The following fixed-control stage took
68 seconds including its build prerequisites: all 38 actual labels equal
the expected labels (18 verified, 20 rejected). The receipt is
`raw/verified-source-controls-20261114T121712Z/receipt.json`, and the stage
logs are `raw/steps-kops-will-isolation-base-retry-20261114/`.

Job 615's instruction-preservation guest then confirmed that a compiled
kernel definition (`native_frame=1`) keeps all 40 submitted bytes; its
ordinary control (`native_frame=0`) becomes 16 bytes. These are byte lengths,
not instruction counts. Its controller returned zero. Raw data is
`raw/kops-frame-preservation-will-return-claims-20261114/`.

The following opcode CPU-claims stage stopped before its guest ran: this
vmlinux-only Native build had not generated `build/scripts/module.lds`, so
Kbuild could not link the external comparison module. The shared opcode
runner now invokes Kbuild's existing `modules_prepare` before its external
module build, using all available CPUs for both makes. It reuses the same
build directory and preserves existing outputs. This repairs the observed
fixture dependency; it changes no verifier rule or generated kernel code.
Until the repeated capture completes, this run supplies no CPU range/tnum
membership verdict and no all-family coverage credit. Neither the fixed
sample nor the frame-control labels are a whole-image verified count or an
AOT boot result.


### CPU return claims from the isolation verifier guest

Job 616 completed the repaired module build and the real KVM run in 84 seconds.
Both module and check status are zero. Of 110 fixture definitions, 57 loaded
at the normal verified tier and produced 116,736 successful comparisons with
zero Native differences. Each definition received 1,024 boundary/random states
with each of the two static-key settings. Claims mode used no trusted fallback.
Raw evidence is `raw/kops-fidelity-will-return-claims-20261114/`.

The first analysis incorrectly treated EXITs in the topology/stack-use/liveness
instruction dumps as execution states. The parser now starts at the kernel's
`Validating ... func#0...` marker, matching `do_check`'s state-validation trace.
Missing validation markers and unsupported subprogram traces remain uncredited.
The existing bit-leading log confirms the regression fix and the range
boundary diagnostic includes 64 and excludes 65; this parser diagnostic is
separate from the processor observations.

After that repair, 14 definitions have constrained return claims and all
28,672 observed returns satisfy the signed/unsigned 64/32-bit bounds and tnum.
They exercise absolute GS reads/exchange, leading/trailing bit count, bit test,
CPUID, MSR, readonly address/half/literal, and four REP remaining-count forms.
The other 43 verified definitions have an unconstrained return state and add
no range/tnum precision evidence. No observed return was excluded. Intermediate
registers, memory claims and complete opcode-family coverage remain open.
The analyzed records are
`raw/kops-will-return-soundness-validation-20261114/{summary.json,returns.csv,states.json}`.
The earlier analysis is retained separately as raw data.

The 53 rejected forms divide into 42 unsupported helper/native-operation
loads, six nullable input-memory refusals, four pointer-arithmetic refusals,
and one partial-fault copy scalar-versus-frame refusal. They produced no
verified CPU samples and count toward no family. The six nullable refusals
come from assembly-only memory access that does not establish a C dereference;
the actual fixture wrapper passes an address of a live input structure. A
fixture annotation for this existing nonnull entry condition can expose those
memory rules without changing ordinary code or weakening their pointer checks.
These focused labels remain separate from a whole-image count and AOT boot.


### Memory-return observations under the real fixture entry contract

Job 617 completed in 57 seconds with the shared C parameter's existing
`arg:nonnull` BTF contract. Its actual wrapper passes addresses of live input
structures to both versions. The annotation changes no ordinary kernel entry
or runtime instruction. The same Native verifier base is kernel `23fc2d8d2d`.
Both module and check returned zero with empty check stderr. Of 110 forms,
62 verified normally and 48 were rejected. There are 126,976 successful
processor comparisons and zero Native differences. This is a separate run;
its samples are not added to job 616's samples.

All 34,816 concrete returns from 17 constrained forms lie inside every logged
signed/unsigned 64/32-bit bound and tnum. Relative to the prior fixture entry,
the byte, half and word loads now add constrained return observations; their
bounds end at 255, 65,535 and 4,294,967,295 respectively. The double load and
high-memory form also load normally, with unconstrained return states. In all,
45 verified forms remain unconstrained and 48 rejected forms are uncredited.
The LLVM-only alignstack source still has its original nullable, zero-extent
parameter and remains rejected. No excluded actual value was observed, so
these observations require no KOperation rule change. They do not close
intermediate-register, memory-state or full-family obligations.

Capture data is `raw/kops-fidelity-will-nonnull-claims-20261114/`; derived
return records are `raw/kops-will-nonnull-soundness-20261114/`. The previous
capture and analysis remain intact. The restored phobos cohort's 2,403 labels
cannot yet be joined to this evidence as an image count: the available Git
report contains the 4,998-entry aggregate, while the per-definition cohort
and the isolation image's actual build commit/metadata still need a Git
handoff. The existing measurement command owns the final image-wide count;
fixture labels do not replace its inputs or its boot evidence.

### Scalar fault-load continuation batch, 2026-11-15

The existing decoder in job 637 resolved all 16 printed offsets from job 634,
with zero unmatched diagnostics or referenced objects newer than that census.
Thirteen records are single scalar MOV loads with UACCESS exception metadata
and one native goto; three are full-width ZEROPAD loads with a local successor.
The generated rows are retained in `definitions-post-identity-20261115.csv`.
This is host attribution, with no new admission or processor claim.

The implementation extends native single-target CFG/liveness edges and the
existing load matcher. UACCESS branches preserve the pre-load register state;
normal completion writes scalar bits at the real operand width. The exception
table's source, target, type and relocations must describe that instruction.
ZEROPAD uses the existing typed memory access obligation and forgets pointer
capabilities in its result. Ordinary loads, calls and compiled bytes retain
their existing behavior. More than one native goto remains outside this load
rule. The expanded load controls include wrong handler, wrong source and
continuation, and scalar-address zero-pad counterexamples. Four shared
Native/compiled fixtures alternate a live address and a real null-address
fault, covering byte, halfword, word and doubleword loads. Their queued
processor and subset results remain pending.

Job 638 completed on kernel `529cdf589`: the sole Native update took 462
seconds; all 38 fixed expectations matched in 68 seconds, and all 33 load
expectations matched in seven seconds (18 verified, 15 rejected). Kernel
`529cdf589` was pushed before parent `e3b261bd7c` after the loop requested
synchronization. Ordinary pointer admission rules were not changed.

Job 639's first processor run completed in 48 seconds: 119 fixture forms,
67 normally verified and 52 rejected, with all 137,216 successful processor
comparisons equal to Native. The prior fixture admissions were unchanged;
22 constrained forms contained all 45,056 observed returns, with zero excluded
values, invocation failures or Native differences. The four new forms all
stopped before their instruction: LLVM selected the live/null pointer using
an ordinary bitwise AND, which the verifier rejected. They produced no CPU
samples and add no instruction-level execution evidence. Exact return labels
are in `scalar-fault-initial-claims-20261115.csv`.

The shared fixture macro now supplies separate live-address and null-address
forms for each of the four widths. This removes the unwanted pointer-selection
operation from the test source, preserving the actual nofault instruction,
metadata, output initialization and existing verifier rules. The next processor
run is required for these eight forms; no new execution gain is claimed here.

Job 640 completed the full observed 17-entry retained subset in 274 seconds:
one verified, 16 rejected, zero incomplete or load-infrastructure labels.
`handle_exit_race` gained normal admission against job 634. The other rows
reach six pointer-provenance refusals, eight verifier-budget limits, one memory
bound, and one later native marker. All 16 decoded load-marker failures have
moved past that instruction; the earlier unrelated pointer refusal remains.
The exact generated labels are in `scalar-fault-subset-20261115.csv`, with raw
under `raw/kops-scalar-fault-subset-will-scalar-fault-20261115/`. This is the
retained object cohort and must not be added to the image-wide count.

Job 641 failed after 33 seconds with an incomplete guest. The serial log
records a page fault in the Native oracle's `nofault_byte_error` at the null
address, before compiled execution. Its flags have AC clear. Linux's
`do_user_addr_fault` explicitly calls `page_fault_oops` for a supervisor access
to a user address with SMAP enabled and AC clear, bypassing exception-table
lookup. The raw Native module does contain the correctly relocated 12-byte
UACCESS entry for the faulting MOV; its presence alone cannot override that
source-context requirement. No completed processor verdict table or new CPU
claim is derived from this attempt.

The shared macro's four fault forms now consume the existing harness-provided
kernel guard-page address in `input->words[0]`. The harness already initializes
this to the first unmapped vmalloc guard page for its fault-transfer tests.
This changes only the fixture address source; the Native and compiled MOV,
exception metadata and output initialization remain the same. It requires a
fresh processor run, without a kernel, verifier, CPU or benchmark setup change.
The failed run remains at `raw/kops-fidelity-will-scalar-fault-addresses-20261115/`.

Job 642 completed in 53 seconds on the unchanged `529cdf589` base. All eight
live/guard-page forms normally verified and each produced 2,048 successful
Native-equal processor comparisons. All four guard-page forms actually returned
full-width `-EFAULT` (18446744073709551602). Byte/halfword success forms also
matched Native while preserving their initialized upper lanes. Across all 123
forms, 75 verified and 48 rejected; the prior 67 admissions were unchanged.
All 153,600 processor observations had status zero, with no Native, memory,
register or interrupt-state discrepancy and no excluded value. Twenty-four
constrained forms contained all 49,152 observed returns; 51 unconstrained forms
receive no precision credit. Exact return labels are in
`scalar-fault-guard-claims-20261115.csv`; raw is under
`raw/kops-fidelity-will-scalar-fault-guard-20261115/` and the adjacent
`raw/kops-will-scalar-fault-guard-soundness-20261115/` analysis. Intermediate
register/memory obligations and whole-family coverage remain open. This closes
the interrupted fixture attempt without changing SMAP or ordinary rules.

Job 643's existing decoder resolves the one remaining printed native-record
offset to LOCK CMPXCHG32rm with exception metadata, with zero unmatched
locations or referenced objects newer than job 640. The generated row is in
`definitions-post-scalar-fault-20261115.csv`. Its source and instruction effects
must be examined as a class before a further KOperation transfer; this host
attribution provides no new admission or processor claim.

The remaining record's exception data is IMM_REG type 17, physical DX, immediate
`-EFAULT`, with a local continuation immediately after the five-byte locked
CMPXCHG. It preserves the error register on normal completion and writes the
full signed immediate on fault; it is not the external UACCESS-goto shape.
The existing generic RMW transfer currently handles metadata-free CMPXCHG and
typed memory, so a recovery extension must preserve those memory obligations
and include the original accumulator on the fault path.

Before extending that transfer, two shared dword comparison fixtures now seed
RAX's high bit and separately force equality and mismatch. They expose the
actual full accumulator to the existing processor/range comparison, which
previous qword and halfword fixtures do not determine for the 32-bit form.
Their focused processor result remains pending. No further kernel admission
rule is added by these fixture definitions.

Job 644 completed in 65 seconds, but return-state analysis found a real
counterexample to the existing dword CMPXCHG transfer on `529cdf589`.
The equality fixture's 2,048 successful CPU observations retain RAX's high bit;
for input zero, both Native and compiled code return 9223372036854775808.
The verifier records only `[0, 4294967295]` with a 32-bit tnum mask, excluding
all 2,048 values. The mismatch fixture's 2,048 observations have the high half
cleared and fit that fact. All 157,696 CPU comparisons had status zero and
matched Native, so output fidelity alone would have missed this abstract-state
error. Exact return outcomes are in `cmpxchg-dword-before-claims-20261115.csv`;
raw and state analysis are under `raw/kops-fidelity-will-cmpxchg-dword-20261115/`
and `raw/kops-will-cmpxchg-dword-soundness-20261115/`.

The generic repair must retain both dword accumulator outcomes. The current
work therefore prioritizes widening that transfer before adding local IMM_REG
recovery. No instruction rewrite or runtime adaptation is needed. The 77
normal admissions in this run are labels, not a soundness success: one form
has an observed excluded value. Earlier processor claims remain scoped to
their actual forms; they never established this full family.

The repair distinguishes CMPXCHG from XADD/XCHG in the existing decoded RMW
operation. Only CMPXCHG's dword accumulator drops the false zero-extension
fact: its initialized full-width unknown state includes both the preserved
success input and zero-extended mismatch load. Qword pointer exchange and
actual dword XADD/XCHG writes retain their previous transfer. Byte/halfword
results already use full-width unknown facts. This changes abstract state
only, with no compiled instruction rewriting, runtime check, new ordinary
rule or function-name policy. The fixed source controls, existing ten exchange
controls and the same 125-form processor run are queued against the committed
repair before kernel publication. Local IMM_REG recovery remains pending.

Job 645 passed the repaired `6b900161b` Native base: incremental build 445
seconds, all fixed 38 expectations matched in 44 seconds, and all ten existing
exchange expectations matched in 16 seconds (eight verified, two rejected).
The loop then requested immediate synchronization. The exact tested kernel
was pushed first, then parent rebased onto `115e6ee138` and pushed as
`63165fd9b2`; the shared checkout was clean.

Job 646 completed in 47 seconds. The same 125 forms retain 77 normal admissions
and 48 rejections; all 157,696 successful CPU comparisons match Native, with
zero invocation failures, excluded values or memory/register/interrupt-state
mismatches. Both dword comparison forms produced 2,048 actual observations;
the success path still preserves its real high half and the failure path clears
it. The widened facts contain both, eliminating all 2,048 exclusions from job
644 without changing execution. The two dword forms are now unconstrained and
receive no precision credit. Overall, 24 constrained forms contain 49,152
returns and 53 forms are unconstrained. Exact generated after labels are in
`cmpxchg-dword-after-claims-20261115.csv`, beside the retained before table.
Raw is under `raw/kops-fidelity-will-cmpxchg-dword-repair-20261115/` and
`raw/kops-will-cmpxchg-dword-repair-soundness-20261115/`. This repairs the
observed returned-value counterexample; intermediate-state and full-family
obligations remain open. It adds no image-wide verification count or AOT boot.

The next largest unvisited exact record group from job 628 has seven padded
REP MOVSB definitions. Parallel host inspection of their retained records
finds the same five-byte original stream, full-stream alternative CALL to
`rep_movs_alternative` selected by inverted FSRM feature 580, and UACCESS local
continuation. The current generic `native_seq_string_kop` already models this
shape, including the selected resident CALL's instruction and exception-table
semantics. There is no basis for adding another decoder or rule. None of these
seven retained objects carries an explicit KOperation-ID call, so the observed
Native-BTF ID drift is not an additional input defect for this subset. The
existing string controls and an automatic MOVSB subset replay will locate its
current first failures before any code change. These remain retained-object
labels, separate from the complete Source-614 or phobos image cohorts.

Job 647 stopped at the 26 string controls after five seconds: ten verified,
16 rejected, with one expectation mismatch. The seven-entry subset did not
run. The failing positive control (case 6) selects the copy CALL when FSRM is
absent, but its old C constraint omits RAX clobber. The current resident copy
body uses AL/RAX, including its aligned MOVSQ fallback. The existing matcher
requires a declared AX write for a selected copy CALL, so rejection is correct;
case 20's explicitly clobbered active CALL already passes on this same base.
The full generated expected/actual arrays are retained in
`string-controls-before-20261115.json`, with raw under
`raw/kops-string-controls-will-string-alternatives-20261115/`.

The control source now declares RAX clobber for that positive CALL case as the
real kernel source does. Expected labels and verifier semantics remain the
same; a second decoder, verifier relaxation or kernel rebuild is unnecessary.
The corrected control batch must pass before its automatic retained MOVSB
subset replay. The earlier failed attempt is preserved and adds no admission
or full-image count.

Job 649 passed all 26 string expectations in nine seconds (11 verified,
15 rejected), confirming the positive fixture declaration repair. Its subset
then completed six normal rejections and one incomplete row in 81 seconds,
with zero verified entries. Exact generated rows are in
`string-alternatives-partial-20261115.csv`; the passing control receipt is
`string-controls-after-20261115.json`. The subset job failed and is not reported
as a complete class confirmation.

All six first refusals remain at the original REP record. Their logs show
small bounded counts (four or eight in five logs), but scalar user destination
addresses; several sources are stack buffers. The current instruction transfer
requires an ordinary writable memory capability for the destination, so the
record's supported opcode shape alone cannot grant admission. The seventh
customer guest never submitted the load: its retained clock sources were
`tsc-early` before and after, and the shared guest runner rejected that attempt.
Its row remains incomplete, separate from static rejection. No CPU, clock or
memory policy is changed. The full seven-entry class will be replayed once on
the same base to complete that infrastructure failure; the already-passing
26 controls need no repetition.

In parallel, the next automatic source intersection covers BTS64mr, BTR64mr,
XADD32rm and XADD8rm. The committed decoder table supplies 41 definitions;
parallel inspection finds zero explicit KOperation-ID calls in these objects.
The existing bit/RMW and exchange rules cover these opcode forms, so current
per-definition first failures are needed before any further semantic extension.
This retained preparation is not the full Source-614 or phobos image cohort.

Job 650 completed the same seven string definitions in 20 seconds, all rejected
with normal load diagnostics and no incomplete or infrastructure rows. The
previous clock failure cleared without a setting change. Exact generated rows
are in `string-alternatives-complete-20261115.csv`; the prior partial capture
is retained. These scalar user-write address obligations stay separate from
instruction decoding and provide zero image-count gain.

Job 651 completed all 41 automatically selected bit/exchange definitions in
111 seconds: zero verified, 41 native-marker rejections, no incomplete or
infrastructure rows. `bit-exchange-before-20261115.csv` records every verdict.
Logs expose a generic bit-string addressing gap: BTS/BTR register indices can
select words before or after the base, while the current transfer only accepts
indices within a single word. Some observed destinations are initialized stack
bitmaps; the RMW route currently excludes those entirely. Other rows have scalar
or unresolved pointer addresses and must retain those capability obligations.
A generic bit-index address transfer must sign-extend at the actual operand
width and use floor division by the word bit count, retaining Linux's actual
memory effect. Existing access checks must decide the resulting bounds and
permissions. No arbitrary scalar write capability follows from this operation.

The bit-string candidate computes the abstract byte displacement as
`floor(signed_operand_index / word_bits) * word_bytes`, then adds it to the
existing pointer offset with signed/unsigned bounds and tnum. Narrow indices
are sign-extended at their actual width; known narrow signed intervals crossing
zero keep their precision. Full-width coercion remains identity. The original
native instruction, LOCK prefix and bit index execute unchanged. The incoming
base view is restored before continuation, and existing precision tracking
retains the index facts used to justify the memory range.

Scalar RMW may now reuse existing initialization and access rules for tracked
stack/map cells. Typed qword conditional pointer exchange retains its old route;
no conditional pointer replacement becomes an unconditional stored capability.
The existing access checker still decides permissions, alignment and bounds.
Uninitialized cells, pointer-valued RMW inputs and unsupported address views
remain outside the scalar operation proof.

The existing bit controls grow from 16 to 23, adding bounded multiword positive
and negative indices, an out-of-bounds negative word, unbounded index,
initialized/uninitialized stack cells and pointer-valued stack cells. The
existing fixture-only condition-output binding is reused. Eight shared
Native/compiled processor forms cover BTS/BTR/BTC/BT with signed indices,
16/32/64-bit word selection, stack bitmaps and stack XADD. Their verification,
processor effects and retained source labels are pending the committed queue
jobs; no gain or soundness success is claimed for this candidate yet.

Job 652 rebuilt the sole Native base in 470 seconds and passed all fixed 38
expectations in 49 seconds. The bit controls then failed in 11 seconds: 17
verified, four rejected, two reported incomplete, against 15 expected verified.
The generated arrays are retained in `bitstring-controls-initial-20261115.json`.
Jobs 653/654 never started because their dependency failed; they provide no
processor or source verdict evidence. The loop requested immediate publication:
kernel `472adf7c1` was pushed after the fixed sample, while these family failures
remained open. The parent rebase encountered the unavailable PERF kernel pin
`d594dde63a`; the exact resolution and missing-source handoff are recorded in
coordination.md. Parent `70a1e96237` preserves the available published pin and
all upstream packaging changes.

The two incomplete rows are actual normal `-EACCES` rejections. Their terminal
line is `R1 min value is negative, either use unsigned index or do a if
(index >=0) check.` The reporting extractor missed this existing bounds form,
even though its classifier already maps it to `offset_bounds`. The extractor
and the existing export-diagnostic test now cover that observed message; no
load or verifier policy changes follow from the reporting repair.

The two unexpected admissions are initialized-domain mistakes in the new
scalar RMW model. Privileged ordinary stack reads deliberately permit
uninitialized bytes and pointer spills under the existing settings. The
instruction model therefore cannot derive initialized scalar storage merely
from success of that read. Its stack operand matcher now requires the entire
possible byte range to carry initialized scalar, miscellaneous or zero state;
it retains existing access checks and ordinary privileged behavior. This keeps
uninitialized and pointer stack cells outside the scalar native effect, while
preserving the initialized bitmap route. The same 23 expectations remain in
place for the follow-up proof. No processor safety result is inferred from
the incomplete first attempt.

Job 655's existing host diagnostic test passed (one test, eight seconds for
the queued step). The Native build then failed after 18 seconds because the
new stack matcher used `bpf_reg_state.off`, which this tree no longer has.
Its pointer displacement is already carried by `var_off` and its bounds; the
matcher must add only the native instruction's decoded displacement. The
follow-up replaces that stale member expression with the decoded offset.
This is a build repair of the same byte-state matcher, with no offset-policy
or verifier-rule change. The fixed sample and family controls did not run;
jobs 656/657 never started after the failed dependency. No processor result or
new admission is claimed from those attempts.

The loop requested immediate publication of the outstanding commits. Kernel
`9fef5c859` was pushed with the above build failure still open. Parent rebase
again encountered an unavailable PERF kernel integration (`297ba11e35`); its
exact handoff and available-pin resolution are in coordination.md. Parent
`7a143e3de1` was pushed after resolving the gitlink and preserving incoming
parent changes. This publication is recorded separately from a passed focused
proof. The pointer-member build repair is committed for the next sole Native
update and unchanged control expectations.

Job 658 completed on `3fc7fd111`: the sole Native update took 447 seconds;
fixed 38 expectations matched in 77 seconds; bit 23, exchange ten, halfword
16 and typed-exchange 12 expectations all matched in another 37 seconds.
These 61 operation controls give 45 verified and 16 rejected labels. The
initialized stack positive passes; uninitialized and pointer-stack negatives
reject. Actual `-EACCES` bounds refusals now receive their proper rejected
labels. The generated bit receipt is `bitstring-controls-after-20261115.json`.

Job 659 completed in 50 seconds: 133 processor forms, 85 normal admissions
and 48 rejections. All eight new forms verified and each produced 2,048
successful Native-equal comparisons. The six signed bit-string forms observed
247 distinct indices spanning -128 through 127 and returned both carry values;
all complete input-memory comparisons matched. The stack forms also matched
Native. Across all 174,080 status-zero CPU comparisons, there were no invocation,
Native, register, memory or interrupt-state failures and no excluded return
value. The prior 77 admissions remain unchanged, including the repaired dword
comparison. Thirty constrained forms contain all 61,440 observed returns; 55
unconstrained forms receive no precision credit. Exact generated return labels
are in `bitstring-claims-20261115.csv`; intermediate-state and full-family
obligations remain open.

Job 660 completed the same retained 41-definition cohort in 94 seconds:
three verified, 38 rejected, no incomplete or infrastructure rows. The three
gains are `__put_unused_fd`, `init_rt_rq`, and `__wait_on_bit_lock`. Remaining
first failures comprise seven pointer-provenance, 13 offset-bound, one memory
bound and 17 other/native-marker refusals. Exact generated verdicts are in
`bit-exchange-after-20261115.csv`. They are retained-object labels, not a full
Source-614 or image-matched count, and are not added to an image total.

Raw captures for these three jobs are under `raw/steps-kops-will-bitstring-offset-*`,
`raw/kops-fidelity-will-bitstring-offset-20261115/`,
`raw/kops-will-bitstring-offset-soundness-20261115/`, and
`raw/kops-bit-exchange-subset-will-bitstring-offset-20261115/`. They used the
pre-PERF-JIT-merge Native base. The previously missing PERF source is now fetched
through canonical `eb9a14fb7`; rebasing the pointer fix onto it yields
`3f631dde3`, whose additional JIT changes are outside this run's execution
scope. The loop requested publication before further work: that kernel was
pushed first, then parent `ee4f4d744d`. The incoming unavailable CORE offset-fix
pin and the decoded-offset-only resolution are documented in coordination.md.
A fresh sole-base confirmation is required for the merged kernel; these
pre-merge results are not relabeled as that confirmation.

Jobs 661–663 confirm the canonical merged kernel `3f631dde3` on parent
`457a95600f`. Job 661 updated the sole Native base in 452 seconds; all fixed
38 expectations matched in 45 seconds and the related 61 operation expectations
matched in 51 seconds (45 verified, 16 rejected). The initialized-stack positive
and uninitialized/pointer-stack negatives retain their intended outcomes.
Job 662 took 47 seconds: 133 forms, 85 normal admissions, 48 rejections,
174,080 successful Native-equal CPU comparisons. All 61,440 observed returns
from 30 constrained forms are contained; 55 unconstrained forms receive no
precision credit. There are zero excluded values, CPU invocation failures or
Native mismatches. This is bounded fixture return evidence; intermediate-state
and full-family obligations remain open. Job 663 took 81 seconds and retained
all three verified definitions among the same 41 objects, with 38 normal
rejections and zero incomplete/infrastructure rows. These reproduce the
pre-merge outcomes on the canonical merged base; no image-wide count follows.

Generated tables are `canonical-bitstring-claims-20261115.csv`,
`canonical-bit-exchange-20261115.csv`, and
`canonical-bitstring-controls-20261115.json`. Raw data remains under
`raw/steps-kops-will-canonical-bitstring-*`,
`raw/kops-fidelity-will-canonical-bitstring-20261115/`,
`raw/kops-will-canonical-bitstring-soundness-20261115/`, and
`raw/kops-bit-exchange-subset-will-canonical-bitstring-20261115/` in the one
persistent tree. These are Native verifier/CPU guests; the AOT image and
workload boot are outside their scope. Next, decode the actual remaining
native-marker first failures as one class-selected cohort.

Job 665 decodes all 17 remaining native-marker first failures in the retained
41-definition cohort: nine instruction/mask/metadata groups, zero unmatched
offsets and zero referenced objects newer than the census. Every referenced
record still has one native marker. They contain locked dword XADD, byte GS
XADD and register-index BTS; none carries allocated exception metadata.
The exact generated definition table is `definitions-post-bitstring-20261115.csv`.
This establishes attribution to retained native records, not an admission or
complete instruction proof. Actual load traces often reach these instructions
with scalar bases after probe-safe ordinary field reads, or with read-only
per-CPU memory. Recognizing a memory opcode cannot recreate those missing
capabilities. The typed write requirements remain intact; shared ordinary
pointer propagation belongs to VERIFIED. This separates those failures from
the local IMM_REG recovery in the earlier CMPXCHG source partition.

Job 664 performed the same read-only decoding but its submitted REV was
mistyped. The wrapper recorded the invalid-commit diagnostic and the actual
HEAD `fdb849da85f9fd95e98d5c4b0c163454577629eb`, then completed. Its raw record
is retained. Job 665 reran with that exact valid revision; the published table
and receipt use 665, rather than treating 664's requested revision as valid.

Job 666 completed in five seconds on the existing canonical Native base:
the automatic CMPXCHG32 opcode partition names four source candidates, of
which one retained object is available. Its normal load rejects at native
record 10512, whose single locked CMPXCHG carries local IMM_REG17 recovery.
The exact generated before table is `recovery-exchange-before-20261115.csv`.

The existing scalar-RMW matcher now recognizes a single native instruction
whose exception entry resumes at its end and writes a signed immediate to
an initialized scalar register. It retains typed read/write authority. Its
abstract write becomes unknown scalar bits, including unchanged pre-fault
memory, and all native outputs become full-width unknowns, including the
unchanged accumulator or error register on either path. Pointer-valued memory
and pointer replacement remain outside this fault model. Multiple instructions,
external continuation and other handler types retain their prior route.
No compiled instruction changes. The existing exchange controls gain eight
cases: typed dword/qword and initialized-stack positives, with scalar address,
read-only memory, uninitialized stack, wrong continuation and wrong handler
negatives. Three shared Native/BPF processor forms cover normal comparison
success, mismatch and a preserved high-half error value. Actual fault execution
and intermediate-state/family completeness remain outside those CPU forms;
no CPU result is claimed before the queued run completes.

Job 668 updated the sole Native base in 691 seconds, including its wait
behind job 667, then passed all fixed 38 expectations in 51 seconds. The
exchange controls completed in 38 seconds but failed two positive expectations:
new dword/qword cases enter as `mem_or_null(sz=8)` because their assembly uses
only the incoming address; both reject with the expected ordinary nullable
memory diagnostic. The initialized-stack recovery case passes and all five
new negative cases reject. Actual outcomes are nine verified and nine rejected;
`recovery-exchange-controls-initial-20261115.json` retains the mismatch.
Typed-exchange controls and dependent jobs 669/670 did not run. The correction
adds the missing input-null branch to the two fixture positives; the kernel
model and all expected outcomes stay unchanged. This branch is fixture input
setup, not generated product code. The loop requested publication: kernel
`dbbe4b477` was pushed after the fixed sample passed, then parent `41ca47d3c7`.
That publication carries this explicitly incomplete operation-family proof.

Job 672 passed all 18 exchange expectations (11 verified, seven rejected)
in four seconds, then all 12 typed-exchange expectations (ten verified,
two rejected) in 18 seconds. The same expected labels are retained after
the two positive fixtures establish their nonnull input. Job 673 completed
in 52 seconds: 136 forms, 88 normal admissions and 48 rejections, with all
180,224 status-zero CPU comparisons matching Native. Each new recovery form
has 2,048 actual comparisons; all previous 133 form statuses are unchanged.
Thirty constrained forms contain all 61,440 observed returns. The other
58 admitted forms, including these three, are unconstrained and receive no
precision credit. There are zero excluded returns, invocation failures or
Native mismatches. These new CPU cases cover normal comparison success,
mismatch and preservation of the error register's high workstream, not an actual
fault or all intermediate states. The generated bounded-return table is
`recovery-exchange-claims-20261115.csv`.

Job 674 completed the retained opcode partition in four seconds: the one
available definition still rejects at record 10512. Its actual subprogram
trace reaches that point with the target address in R5 as scalar after a
user-address clamp; no writable pointer capability follows from that clamp.
The ordinary typed write boundary remains intact. This is zero new source
admissions, not a missing CPU comparison. The generated before/after tables
retain that outcome. The other three source candidates lack retained objects
in this partition and receive no load verdict. Raw data is preserved under
`raw/steps-kops-will-rmw-recovery-nonnull-*`,
`raw/kops-fidelity-will-rmw-recovery-nonnull-20261115/`,
`raw/kops-will-rmw-recovery-nonnull-soundness-20261115/`, and
`raw/kops-recovery-exchange-subset-will-rmw-recovery-nonnull-20261115/`.
All use kernel `dbbe4b477`; the earlier fixed-38 confirmation is job 668.
These are focused verifier and CPU guests; no AOT workload boot or image-wide
number is implied. Actual-fault CPU and complete family obligations stay open.

The timestamp, safe-MSR, scalar-load, bit-string and local-RMW-recovery batch
now has its focused control and bounded processor results. The existing
`kops-export-recovery` target accepts an optional `KOPS_COHORT` input, retaining
its original export receipt default. This reuses the existing cohort reader
for the initial 252 retained definition rows and their original census, so a
single verify-only confirmation can consolidate their current labels without
creating another pipeline or rebuilding Source. A subsequent native-record
report will attribute actual remaining first failures. The initial manifest's
109 definitions absent from retained preparation remain outside this run;
the exact phobos image cohort and full-image measurement remain pending.

The batch confirmation (job 676, 829 seconds) loaded all 252 original retained
objects on `dbbe4b477`: 52 verified, 195 rejected, three incomplete and two
load-infrastructure outcomes. Relative to job 627, 42 definitions gain a
verified label and all ten earlier verified entries remain verified. These
are retained-cohort diagnostics, not a full Source or image count. The 109
original manifest definitions absent from retained preparation stay outside
scope. `operation-batch-verdicts-20261115.csv` and
`operation-batch-comparison-20261115.csv` preserve every actual outcome.
The loaded Native image is 5,014,528 bytes with mtime 1794717072866801328;
its receipt reports that it does not predate the built verifier object.

The two infrastructure rows retain the unresolved
`x86_clear_cpu_buffers.ds.11880` symbol. One incomplete row reaches 32,000,001
processed instructions with a truncated log. The other two expose a distinct
verifier bug: safe-MSR output R7 is modeled as the union of zero and -EIO,
then narrowed to zero by a branch, while the earlier constant prepass still
asserts its pre-operation value -EINVAL (low 32 bits 4294967274). The actual
load returns -EFAULT with the constant consistency diagnostic. This is not
an ordinary semantic rejection and remains incomplete in the published table.
The constant transfer in const_fold.c treats native sequences as ordinary
helper calls and invalidates only R0–R5, although a native operation can write
a callee-saved allocated GPR. Repair belongs to that native transfer; removing
the sanity diagnostic would leave the false fact behind.

Job 677 attributes all 135 remaining native-marker first failures to 91
instruction/mask/metadata groups, with zero unmatched offsets and zero objects
newer than the census. Exact generated rows are in
`definitions-operation-batch-20261115.csv`; the largest group is the already
examined seven REP alternatives, followed by six locked XADD32 records.
These include ordinary capability limits as well as unmodeled instructions;
no admission claim follows from decoding. Raw outputs remain under
`raw/kops-export-recovery-will-operation-batch-20261115/` and
`raw/kops-native-records-will-operation-batch-20261115/`.

The native-call constant transfer now conservatively forgets all registers in
this lightweight prepass, rather than applying the helper-only R0–R5 kill.
The full native opcode verifier still derives its actual input/output facts;
ordinary call transfer, the consistency diagnostic and compiled bytes are
unchanged. The actual retained RDMSR/WRMSR partition supplies the observed
callee-saved regression directly, instead of duplicating it in an artificial
fixture. Existing MSR controls and the instruction-preservation guest cover
the neighboring behavior. Their execution evidence follows on the committed
candidate, after the fixed 38 source controls.

The native constant-transfer repair passed job 678: sole Native update
446 seconds, fixed 38 expectations all matched in 55 seconds, eight MSR
expectations matched in four seconds (two verified, six rejected), and the
instruction-preservation guest passed in four seconds. The compiled native
frame retains all 40 submitted bytes exactly; the ordinary optimization
control translates 40 submitted bytes to 16 bytes as expected.

Job 679 completed in 47 seconds with all 136 form statuses unchanged:
88 normal admissions and 48 rejections, 180,224 status-zero Native-equal
CPU comparisons, zero excluded return values, invocation failures or Native
mismatches. Thirty constrained forms contain 61,440 observed returns;
58 unconstrained forms receive no precision credit. The generated table is
`native-constants-claims-20261115.csv`. Return-state membership remains a
bounded observation; intermediate-state and full-family obligations stay open.

Job 680 completed the automatic 25-definition RDMSR/WRMSR partition in
60 seconds: 24 verified, one normal rejection, zero incomplete/infrastructure
rows. Both observed constant-prepass bug reproductions now verify, and all
22 previously verified entries stay verified. The remaining diagnostic is
`R7 invalid mem access 'scalar'`. The exact generated table is
`msr-constants-after-20261115.csv`. This subset result does not replace the
252-definition table's actual previous-base labels or imply an image total.

All three runs use kernel `9cda4f0bf` and retain raw data under
`raw/steps-kops-will-native-constants-*`,
`raw/kops-fidelity-will-native-constants-20261115/`,
`raw/kops-will-native-constants-soundness-20261115/`, and
`raw/kops-msr-constants-subset-will-native-constants-20261115/`.
The shared checkout's other workstream published the parent pointer while the kernel
commit was still pending these controls; canonical publication of `9cda4f0bf`
is now complete after the fixed sample passed. No AOT workload boot follows
from these Native verifier/CPU controls.

The next actual native-record partition contains RDPMC (three definitions),
XGETBV (one), and XSETBV (two). The existing architectural matcher now models
RDPMC and XGETBV as consuming ECX and supplying zero-extended 32-bit EDX:EAX;
XSETBV consumes those three 32-bit workstreams and preserves GPRs. Existing source
CPU-context obligations remain conditional under option D. Original bytes
execute unchanged. Six additions to the existing architectural control family
exercise the three positive contracts, two incorrect register declarations,
and an extra-instruction suffix. No ordinary verifier check is added.

Three shared processor forms distinguish executed arms (return one after
workstream-width or restored-XCR0 checks) from unavailable hardware (return three).
The RDPMC form checks the existing virtual PMU declaration; XCR forms check
OSXSAVE and restore exactly the XCR0 value read from this CPU. CPU settings
stay unchanged. A return three is a skipped instruction, not hardware evidence.
No actual execution result is claimed before the queued run. The shared
checkout advanced to VERIFIED's void-pointer-result commit `953c1bceb` during
this work; its independent change is preserved in the candidate lineage.

Job 682 passed on `6768d7f82`: the sole incremental Native update took
20 seconds after job 681, followed by fixed 38 expectations matching in
47 seconds and all 16 architectural expectations matching in 18 seconds.
The original ten outcomes are retained; all three new positive contracts
verify and the wrong-input, wrong-output and extra-instruction negatives
reject. `counter-xcr-controls-20261115.json` is the generated receipt.
The shared parent rebase changed the requested commit's identity; the
wrapper explicitly records actual HEAD `31e775e5e0` and the unchanged kernel
commit. The canonical kernel push completed after this fixed-sample pass.
CPU feature-arm observations and source-definition outcomes remain pending
jobs 683/684; no executed-arm count follows from these load-only controls.

Job 683 completed in 52 seconds: 139 forms, 91 normal admissions and
48 rejections, with 186,368 status-zero CPU comparisons matching Native.
All prior 136 admission statuses are retained. `xcr_width` and `xcr_restore`
each returned one on 2,048 comparisons, exercising actual XGETBV and the
same-value XSETBV/restore path. `counter_width` returned three on all 2,048
comparisons because this guest declares no usable PMU counters: RDPMC was
skipped and receives no CPU execution credit. XCR0 restoration always returned
one, with no observed state-change return two.

The first return-fact analysis reports 4,096 apparent exclusions: all
`counter_width` returns three and all `xcr_restore` returns one. These logs
contain branches pruned as safe before their paths reach a printed EXIT.
The analyzer incorrectly treats only expanded EXIT states as a complete
return union. For example, counter_width prints the execution EXIT with R0=1
but prunes all three early-return paths at their final move; xcr_restore
prints two/three but prunes its restored-value path. Such logs cannot support
that exclusion conclusion. The initial table is preserved as
`counter-xcr-claims-initial-20261115.csv`; no kernel semantics fix is inferred
from it. A third trace, the earlier msr_safe_write form, also contains pruning,
so its previous containment claim needs the same explicit qualification.

The return-log reader will label any such unexpanded main-function control
flow unsupported, rather than reconstructing ordinary instruction semantics
or changing the verifier. The genuine earlier CMPXCHG32 counterexample and
its repair will be reanalyzed from retained raw data to confirm that the
reader still distinguishes their actual results. Original tables stay intact.
This changes evidence interpretation, not load admission, generated code,
CPU settings or the measurement framework.

Job 684 completed six retained definitions in 19 seconds: four verified,
two rejected, zero incomplete/infrastructure rows. The remaining failures
are a scalar address and pointer offset bounds; generated exact rows are
`counter-xcr-subset-20261115.csv`. These source labels are conditional on
existing source CPU-context obligations and do not imply RDPMC executed in
this guest. Actual parent identities are 31e775e5e0 for 683 and 4cfa4cca63
for 684 after shared rebase, both with kernel6768d7f82. Raw data remains under
`raw/kops-fidelity-will-counter-xcr-20261115/`,
`raw/kops-will-counter-xcr-soundness-20261115/`, and
`raw/kops-counter-xcr-subset-will-counter-xcr-20261115/`.

The reader now marks main-function state pruning as unsupported trace
coverage. It retains the actual logged EXIT states, but neither grants
containment credit nor alleges an excluded value from an incomplete union.
This also qualifies previously published msr_safe_write containment labels
where its captured log prunes a path; the original raw data and generated
tables remain unchanged. Only three current traces contain this condition:
counter_width, xcr_restore and msr_safe_write. A dedicated invocation of the
existing reader is exposed in kops.mk for retained-observation analysis,
separate from loads and the default fidelity run. Queued analyses use the
new current capture and both sides of the observed CMPXCHG32 bug; the original
negative capture is expected to return a nonzero analysis result if its real
counterexample is still detected. No new kernel or CPU run is needed for
this evidence-reader correction.

The evidence-reader correction is confirmed by three queued analyses of
retained real KVM captures (jobs 687–689, about three seconds each). Their
question is whether refusing to interpret pruned EXIT unions conceals the
previously observed instruction-model bug. These jobs run no guest and load
no definition; kernel identity below belongs to the original CPU capture.

| Retained CPU capture | Kernel | Corrected return-log result |
| --- | --- | --- |
| 683, current counter/XCR forms | 6768d7f82 | 30 contained, 58 unconstrained, three unsupported pruned traces, 48 rejected; zero exclusions among unpruned traces |
| 644, original CMPXCHG32 bug | 529cdf589 | The real high-half counterexample still excludes all 2,048 successful-path returns; one unrelated pruned trace is unsupported |
| 646, repaired CMPXCHG32 | 6b900161b | Zero exclusions; the same unrelated pruned trace remains unsupported |

Job 688's nonzero result is the expected detection of the retained pre-repair
counterexample, not a new failure of the current kernel. Jobs 687 and 689
return zero. Exact generated tables and summaries are
`counter-xcr-claims-20261115.csv`,
`cmpxchg-counterexample-pruning-20261115.csv`,
`cmpxchg-repaired-pruning-20261115.csv`, and
`return-pruning-regressions-20261115.json`.

For the current capture, all 186,368 actual CPU comparisons remain Native-equal
with zero invocation failures. Of the 91 admitted forms, 30 unpruned constrained
traces contain all 61,440 observed returns; 58 are unconstrained. The three
pruned traces (6,144 observations) receive no return-union precision or exclusion
claim. XGETBV and XSETBV actually execute; RDPMC remains skipped on unavailable
virtual hardware. Previous msr_safe_write containment labels in older raw
captures are qualified by this same pruning limitation. Original tables stay
as historical records. These results establish the reader's limit while
retaining its ability to expose the real dword accumulator bug; complete
intermediate-state and opcode-family obligations remain open.

The next source-selected class is RDRAND64/RDSEED64: three retained first
failures in the batch's actual native-record table. Before changing their
semantics, the existing subset runner will re-load that complete opcode
partition. The proposed transfer gives the destination an arbitrary scalar
of the actual operand width and a normalized condition output only zero/one;
it must not reuse the bit-scan result bound of 64. Feature selection and
failure-zero properties need separate CPU fixtures because raw entropy
values from separate Native/BPF calls cannot be compared for equality.
No such transfer is implemented in this step. The existing Native image is
reused while VERIFIED's larger scalar cohort finishes; no base is replaced.

Job 691 completed in ten seconds: all three retained RDRAND64/RDSEED64
first-failure definitions reject on their native marker, with zero incomplete
or infrastructure rows. `entropy-before-20261115.csv` is the generated table.
The job's source checkout had advanced to VERIFIED's `9ce907d07`, but it
reused the existing Native base confirmed in 682, 5,010,432 bytes with mtime
1794720990432377601. It is not execution evidence for those later source-only
changes. The class gets one generic transfer: arbitrary scalar operand-width
output, plus a normalized condition result in zero/one. Six additions to the
existing bit-operation controls cover 64/32-bit random and 64-bit seed
positives, prefix/suffix negatives, and a negative that would falsely verify
if entropy were bounded like a bit-scan result. Three shared CPU forms compare
failure-zero and dword upper-lane properties across independent draws, with
unavailable-feature returns kept distinct. Actual random values are not
compared for equality, and success/failure frequencies are not inferred.

The entropy transfer extends the existing native scalar-bit decoder for the
register forms of RDRAND and RDSEED at 32/64 bits. Its arbitrary-result flag
prevents their outputs from receiving the scan-result bound; dword outputs
are zero-extended and full-width coercion remains an identity. The optional
normalized condition suffix receives only the boolean range. The 16-bit
partial-register route is unchanged. Existing opcode, register and metadata
matching stays local to the KOperation domain; ordinary code gains no check.
The six new bit-family controls and three CPU property forms are committed
for focused proof. CPU results must distinguish feature skips (three) from
executed properties (zero) and violations (one); pruning continues to make
return-log coverage unsupported rather than inventing a full postcondition.

The first entropy proof chain did not run. Shared reader job 686 ended with
a failed guest batch; jobs 692–694 then received DependencyFailed with zero
worker-log bytes and no live matching step process. They yield no Native,
control, processor or source verdict. Raw receipts are retained. The loop's
explicit publication request took precedence over waiting for that proof:
kernel `0c04c3de0` was fetched, rebased unchanged and pushed first, then the
parent was rebased onto current origin and pushed as `504e30011b`. This is
publication of an unvalidated candidate, not a passed fixed-sample claim.
The replacement chain depends on successful job 691, after the old shared
readers have ended; control expectations and CPU settings stay unchanged.

Job 695 updated the sole Native base in 461 seconds, then completed the
fixed source sample in 43 seconds. Exactly one expectation differs: case 13
changes from rejected to verified, so actual labels are 19 verified and
19 rejected. The other 37 expectations match. This ordinary fixture contains
no entropy operation: it reads an eight-byte word across task->saved_state's
nominal u32 field boundary and dereferences the resulting word. VERIFIED's
`6e7775fc1` change deliberately gives an option-A out-of-view full-word read
an address-word origin. That changes this fixture's previous expectation;
KOPS preserves the actual mismatch rather than tightening ordinary behavior
or silently editing the fixed sample. The exact receipt is
`entropy-fixed-controls-initial-20261115.json`, with full retained outputs at
`raw/verified-source-controls-20261115T064607Z/`.

This contract/expectation mismatch is handed to VERIFIED, the ordinary
verifier and fixed-sample owner. The KOperation-family step did not run after
the assertion; dependent jobs 696/697 never started and provide no CPU/source
result. Independent bit-family, CPU and entropy-source checks will now reuse
the completed Native update. They do not establish a full fixed-sample pass;
that remains open for the owner to resolve. Kernel0c04 was already published
under the explicit earlier loop instruction, with validation pending recorded.
No ordinary verification policy or fixed expectation is changed by KOPS.

The entropy-family focused runs completed on the built `0c04c3de0` base.
Job 698 matched all 29 bit-operation expectations in 16 seconds: 18 verified,
11 rejected. All original 23 outcomes remain unchanged; the entropy-result
negative confirms that its value is not narrowed to a bit position of at
most 64. Job 699 completed in 63 seconds: 142 forms, 94 normal admissions
and 48 rejections. All prior 139 statuses remain unchanged. Every one of the
192,512 status-zero CPU comparisons matches Native, complete input memory,
callee-saved registers and interrupt state.

| New processor form | Actual executions | Property passes | Violations | Feature skips |
| --- | ---: | ---: | ---: | ---: |
| RDRAND32 failure-zero and upper lane | 2,048 | 2,048 | 0 | 0 |
| RDRAND64 failure-zero | 2,048 | 2,048 | 0 | 0 |
| RDSEED64 failure-zero | 2,048 | 2,048 | 0 | 0 |

These compare properties of independent entropy draws, not their random
values. They do not record carry success/failure frequencies and do not prove
that both carry branches occurred. The pruning-aware return reader reports
30 contained unpruned traces (61,440 observed returns), 58 unconstrained,
six unsupported pruned traces and 48 verification rejections. It finds no
excluded values among supported traces. The three new entropy traces are
pruned and receive no complete return-union claim despite their actual
property comparisons. `entropy-cpu-properties-20261115.csv` separates these
facts from `entropy-claims-20261115.csv`.

Job 700 loaded the three retained source definitions in ten seconds: one
verified, two normal rejections, zero incomplete/infrastructure rows. The
verified gain is x86_init_rdrand. Remaining first failures are variable pointer
offset bounds and nullable memory, rather than an unrecognized entropy marker.
Exact rows are `entropy-after-20261115.csv`; the matched family receipt is
`entropy-controls-20261115.json`. This is one retained source-class gain,
not an image total or a complete opcode-family proof. The base also contains
VERIFIED's ordinary address-word changes, so the class result is reported
on that combined lineage without assigning unrelated pointer effects to KOPS.

Raw outputs remain under `raw/steps-kops-will-entropy-focused-*`,
`raw/kops-fidelity-will-entropy-focused-20261115/`,
`raw/kops-will-entropy-focused-soundness-20261115/`, and
`raw/kops-entropy-subset-will-entropy-focused-20261115/`. Full fixed-source
sample acceptance remains open at the independent case-13 address-word
expectation handed to VERIFIED. These focused results do not silently change
that sample or imply an AOT workload boot.

While inspecting the next source class's fixture context, the shared local
CMPXCHG-recovery macro was found to initialize its error operand from
`input->words[2]`, outside the declared two-element array. The adjacent
counter field is physically present, but that does not make this array read
a valid C expression. The macro now uses the valid first element and still
sets the high bit deliberately. All three recovery variants receive the same
repair; the kernel model and CPU setup are unchanged. Earlier raw instruction
observations remain retained, with this source-fixture limitation explicitly
qualified. A fresh run of the existing full processor-form matrix will replace
the three variants' current validation evidence with well-defined inputs.

The next unmodeled register-state class is selected automatically by
RDFSBASE/RDGSBASE/WRFSBASE/WRGSBASE opcodes from the retained native-record
table. The existing subset runner will establish its before outcomes while
reusing the current Native base; no model change is implemented here.
Native Linux's fsgsbase.h defines these register-width accesses under an
FSGSBASE feature premise. Future semantics must preserve that CPU-context
obligation and must never turn a read base value into a verifier pointer
capability. This setup remains separate from the open fixed-sample case 13.

The corrected recovery input passed a fresh real KVM comparison (job 701,
41 seconds): 142 forms, 94 normal admissions and 48 rejections, with all
192,512 status-zero comparisons matching Native, memory, saved registers
and interrupt state. Each recovery variant has 2,048 actual comparisons:
success preserves the seeded accumulator high bit, mismatch clears it,
and the normal error register preserves its high bit. The initializer now
reads within its declared array. This is the current validation evidence
for those three variants; the older out-of-array initialization remains
qualified in history. Job 702 analyzed that capture in three seconds:
30 constrained unpruned traces contain 61,440 observations, 58 are
unconstrained, six pruned traces unsupported, 48 rejected, and there are
zero excluded values among supported traces. The generated exact table is
`recovery-input-claims-20261115.csv`.

Job 703 completed the automatic FSGSBASE partition in 12 seconds: four
retained definitions, all normal rejections at their native marker, zero
incomplete/infrastructure rows. The generated table is
`fsgsbase-before-20261115.csv`. These runs still use the 0c04 Native image;
worker HEAD554 names the source-only ordinary-verifier correction, not a
newly executed base. That correction is preserved in the next candidate.

The next generic architecture transfer covers all four FSGSBASE register
operations at 32/64-bit width. Reads return arbitrary scalar hardware bits,
with a dword clearing upper bits; writes consume the selected scalar-width
operand and preserve GPRs. No pointer capability comes from a base read.
Existing source CPU-context premises stay conditional under option D.
The architectural fixture and its existing runner will add six positives
and three negatives, with processor properties checked only under the
existing feature/CR4 execution premise and pinned FPU-test context. No
additional runtime check enters generated kernel code.

The FSGSBASE candidate decodes the register forms of all four operations
through the existing x86 instruction decoder, using the actual operand width
and allocated GPR. It rejects neither ordinary code nor a source function by
name; unrecognized native forms retain their previous trusted route. The
existing architecture controls now have 25 cases: the previous 16 outcomes,
six register-width positives and three suffix/prefix/pointer-use negatives.
Five shared processor properties cover 32-bit upper-lane clearing, agreement
of full FS/GS reads with the corresponding MSRs, and same-value restoration
of both bases. Feature absence returns three, a property match one, and a
violation two. Existing migration pinning/FPU test context is reused without
an adapter change. No processor result is claimed before execution.
The candidate also includes VERIFIED's committed554 ordinary correction;
fixed-sample expectations remain unchanged for the new-base confirmation.

The first FSGSBASE proof job 707 was stopped before any stage completed.
VERIFIED started reader706 after the planned dependency704; letting 707
replace its base could mix the cohort. KOPS first enumerated its exact
process tree, then sent SIGTERM only to its listed supervisor3388145. The
existing handler reaped its session; all listed descendants were confirmed
gone. Jobs708–710 never started and carry zero-byte worker logs.

A separate writer was also observed after the old705 receipt said Killed:
step_profile3381494 was orphaned under PID1, leading through build.py3381729
to Kbuild3385662. Its start matched705's07:09:05 invocation, which reused
704's output directory. Before any signal to that foreign tree, a fresh
enumeration found it had exited; KOPS sent it no signal. The installed Native
image changed from5,014,528bytes at07:16:17 to5,010,432bytes at07:23:51 while
reader706 was active. This timing is handed to VERIFIED/CORE;706 requires
its actual per-batch scope to be assessed, rather than a uniform-base claim.
All raw data and partial build outputs remain. The replacement KOPS proof
will depend on reader706, followed by the same unchanged controls and
processor/source checks. No proof is inferred from either interrupted chain.

The maintainer's07:40 priority instruction is adopted: future families are
selected by definitions recoverable from VERIFIED's current isolation
verify-only refusal histogram, largest first. The retained252 rows are focused
regression evidence, not the ranking universe for future work. The published
2026-11-15 image histogram contains only unrecorded rejection causes, while
the complete normal-census histogram from November12 is historical; neither
supplies a current family ranking. The existing current proof closes the
already-committed FSGSBASE change, then subsequent CPU topics follow the
owner's verify-only histogram and per-definition first failures.

Per the explicit loop request, source publication of ec59/kernel and the
rebased parent commits completed before the delayed proof. Reader706 failed;
jobs711–714 never started (zero worker logs), so no fixed-sample, architecture,
CPU or source result is inferred. All interrupted receipts stay. The next
proof chain starts from successful703 after the old readers/writers have ended.

The replacement FSGSBASE proof completed on November15 at08:17 UTC.
Job715's worker records parent30f0e5e063 and kernel ec59ec433; the sole
Native base updated incrementally in19 seconds. The unchanged fixed38
sample passed in41 seconds (18 verified,20 rejected), including rejection
of case13 after VERIFIED's554 correction. The architecture25 sample passed
in4 seconds (14 verified,11 rejected); the previous16 outcomes remain,
and the six new positives and three new negatives match. Exact receipts
are `fsgsbase-fixed-controls-20261115.json` and
`fsgsbase-controls-20261115.json`. No expectation was fitted to the result.

Job716 completed147 shared processor forms in49 seconds:99 normally
verified and48 normally rejected, with every prior142 admission unchanged.
All202,752 actual comparisons have CPU status0 and matching Native return,
memory, preserved-register and interrupt-state observations. Each of the
five new FS/GS properties executed2,048 times with return1, zero return2
violations and zero return3 feature skips. Full-width reads agree with their
corresponding MSRs, dword reads clear the upper lane, and each same-value
base write reads back the original value in the existing pinned test context.
The exact property counts are `fsgsbase-cpu-properties-20261115.csv`.
This is executed property evidence under the declared CPU-context premise;
it does not prove every intermediate architectural effect or fault path.

Job718 read that retained capture in2 seconds:30 constrained unpruned
traces contain61,440 observations,58 are unconstrained,11 pruned traces
unsupported and48 rejected. The five new forms all have pruned exits, so
none receives a complete scalar-return postcondition claim. Among supported
unpruned traces there are zero excluded actual values. The exact rows and
scope are `fsgsbase-claims-20261115.csv` and
`fsgsbase-returns-20261115.json`. All raw logs remain under
`/workspaces/store/trees/edit-loop-native/raw/kops-fidelity-will-fsgsbase-retry-20261115`
and its corresponding return-observation directory.

Job717 completed the automatic four-opcode source partition in8 seconds.
All four retained definitions now verify, against zero in the baseline:
`x86_fsbase_write_cpu`, `x86_fsbase_read_cpu`, `wrfsbase`, `rdfsbase`.
`fsgsbase-after-20261115.csv` records each normal-load verdict. There are
zero incomplete or infrastructure outcomes in this partition. Jobs716–718
record parent3744ce16fc, a coordination-only successor of the requested
parent, with the same ec59 kernel. These four gains and fixture admissions
are focused diagnostics; no whole-image total is obtained by adding subsets.
The image continues to load all definitions through its trusted route.

This closes the already-committed FSGSBASE regression step. Further CPU
families follow the current isolation verify-only histogram from VERIFIED,
ordered by affected definitions. The image's unrecorded-cause table and
historical November12 normal census remain unsuitable substitutes for that
current ranking. No AOT image or workload boot was performed by this workstream.

The next step repairs a concrete input-selection bug in the existing refusal
report command, without running a new census. `--tree T --census C` previously
ignored C and always selected image-load records through `trusted_classes`.
The entry point now calls the existing `refusal_histogram(census=C)` for that
explicit input and names C's entries.csv in its Markdown. Only completed
normal-load rejections enter the table; incomplete and infrastructure rows
remain unknown. The no-census route is unchanged. The existing measurement
fixture now invokes the real CLI with a normal census and conflicting image
records, testing that the explicit census wins and unavailable outcomes stay
outside the rejection table. The number of host unit tests is unchanged.
The focused queued host proof is pending; no new KVM or image-count result
is claimed by this reporting repair.

Job719 passed both existing measurement controls on November15 at08:23 UTC:
pytest reported2 passed in1.17s, with a5-second pipeline step. The actual
worker was40b82b6e5f. The conflicting-image fixture confirms that the explicit
normal census supplies the CLI refusal table, including its unavailable
outcomes. Raw proof remains at
`/workspaces/store/trees/edit-loop-native/raw/steps-kops-will-census-report-controls-20261115`.
This is host report validation, not guest execution or a new measured total.

The current complete verification attempt720 stopped in preparation after
4,458 seconds, before census_export or any new load guest. The existing
preparer refreshed31,683 entries from the completed compiled units, then
pool/binding emission failed with backend status3. Retained `0_10/load.bc`
names `bit64` as71155 in `ebpfos.koperation.bindings`, but the generated
current-Native-to-current-Native identity map starts at71159. Other parallel
failures name71153/71154. A refreshed target's numeric table cannot interpret
an older module's numeric IDs. The concrete exception is retained in
`binding-input-failure-20261115.json`; the full raw step log stays at
`/workspaces/store/trees/edit-loop-native/raw/steps-kops-will-current-isolation-census-20261115`.
This is a finished preparation failure diagnostic, with no new normal-verifier
verdict, guest result or current refusal histogram.

The generic repair extends the existing target binding implementation.
`census-unit --bindings` reads each retained module's symbolic metadata;
`koperation-ids` resolves those names against the actual target Native ELF.
The backend re-emits IDs and declared payload ID fields, preserving the
existing source-invariant options and ordinary generated instructions.
One resolver is shared by parallel preparation workers and caches target
resolutions by operation name. Old numeric IDs remain module-local and do
not key the shared lookup. The target ELF and both resolver tools participate
in preparation dependencies. Explicit-table callers keep their existing API.
The tree's shared preparation now supplies its actual Native target, covering
all prepared entries without a function list or a new admission screen.

The existing guest control now supplies retained symbolic metadata and an
empty explicit numeric table, then exercises production preparation, load,
JIT export, link and Native comparison. Its metadata is emitted by the current
C++ fixture producer. No additional unit test is introduced. Focused proof is
queued before retrying the complete census. VERIFIED's uncommitted exporter
label work is preserved; the focused binding test will reuse the existing
exporter binary through `KOPS_BINDING_REUSE_DRIVER=1`, so that test does
not build another workstream's draft. This tests binding and execution against the
one existing Native base and does not assert the newer export labels.

Job721 passed the existing binding guest control in32.26 seconds (35-second
step). The actual worker was e63083fd08 on the unchanged ec59 Native base.
The fixture started with symbolic tzcnt64 metadata carrying old ID32000 and
an empty explicit numeric table. Production preparation resolved the guest's
own BTF; the trusted export loaded `bound_count`, export returned0, and both
Native and linked-JIT execution returned0 and printed
`rebound count and ordinary scalar agree`. Raw output remains under
`/workspaces/store/trees/edit-loop-native/raw/kops-bindings-will-symbolic-bindings-20261115/compiler-operation-bindings`.
This proves the fixture's binding/load/execution path, not normal verifier
admission or all prepared entries. The guest reused the existing compiled
exporter; host collection imported VERIFIED's uncommitted export.py label
edits, retained as a source-scope limitation. No new-label publication is
inferred, and a complete normal census needs the owner's committed reader.

The shared tree now exposes its existing compiled-unit preparation recipe as
`verified-package`; `verified-inputs` calls that same recipe after its usual
Native/driver step. This lets the queue finish binding preparation while
exporter-label code is being committed, without a duplicate pipeline or a
Source unit target. The resolver receives make's `inputs/native.btf`, derived
from the actual Native ELF by the existing replacement-if-different rule.
Its cache observes that BTF fact instead of the whole ELF, so a verifier-only
relink with an identical graph does not force all binding emissions. The ELF
remains the preferred source type graph in census.py. The guest proof above
already uses raw target BTF; the staged preparation now exercises the shared
make edge. No Native or AOT image rebuild is needed for this stage.

Job722 stopped in29 seconds before guests. Symbolic resolution fixed the
first missing-ID case, then exposed a second generic preparation defect:
root `source.bc` maps71190 to frame_address0, while imported unit0_7458 maps
that same71190 to fault_movzx64rm16. The joined load.bc contains both210-row
tables. A dictionary keyed by the joined old IDs silently chooses one name;
the backend correctly rejects the wrongly selected payload codec. The exact
exception and diagnostic are `binding-merged-failure-20261115.json` and
`binding-merged-failure-20261115.log`. This attempt supplies no normal-load
verdict or new execution count. Completed intermediate bindings stay in the
shared preparation; all run evidence stays.

The correction moves operation normalization before import linking. Census
normalizes the root module and every Source or standalone provider against
its existing target type graph while each still has its own old-ID namespace.
Their joined symbolic tables then agree. The existing backend's per-call ID
and payload translation is moved into `plan/koperation_rebind.h` and reused
there and in census; codec checks, output constraints and CallBr handling
remain. No ordinary instruction rule, pointer capability or runtime check
changes. The shared Source corpus is retained; current packages are refreshed
by the changed census tool as make requires, rather than reconstructing an
ambiguous old joined table or selecting functions by name.

The same existing binding guest fixture now has a root and a private imported
provider which both use32000 for different operations (tzcnt64 and sfence).
It packages each against the guest BTF before import linking, re-emits and
executes the combined entry through the usual production path. This replaces
the narrower fixture rather than adding a test. Its prior single-operation
result remains721; the mixed-namespace proof and complete preparation are
pending the rebuilt shared census/backend tools.

The same fixture also exposes its preparation phase through
`kops-binding-preparation-controls`: capture the guest BTF, normalize the
colliding modules, import, emit and package, then retain the binding table
without loading/exporting/executing it. It delays the export collector import
until the complete path needs it. This allows a focused preparation proof on
committed code while the owner's collector labels remain a draft, before
another complete package pass. It is not KOperation execution or normal-load
admission evidence; the default full fixture still performs those later steps.
No separate fixture implementation or extra test node is added.

Job723 rebuilt and installed the shared census-unit and bpf-codegen in30
seconds. Job724 then reached the mixed-namespace fixture's private import,
but LLVM's existing module verifier rejected the newly generated normal
helper call because it lacked a debug location in a function with debug
information. The failure is in the fixture producer, before operation load or
execution. The producer now gives its generated body the retained function's
source location, including that ordinary helper call. Module verification and
all expectations remain. Job725 depended on724 and supplies no preparation
proof. A fresh focused fixture run precedes the complete package retry.

Job726 stopped at fixture-producer compilation in14 seconds: LLVM's debug
location classes need the explicit DebugInfoMetadata header. That include is
now present. The shared binding-tools step also builds the existing fixture
producer with the census/backend targets, so C++ fixture compilation completes
before the guest BTF capture. This preserves the current toolchain and tests;
no compiler/verifier rule was relaxed, and726 supplies no operation execution.

Job727 built the shared census/backend/fixture tools successfully in5 seconds.
VERIFIED committed the exporter labels as d0daa5ee17 before this proof, so
job728 used the committed host collector and rebuilt the current compiled
driver. The complete mixed-namespace guest test passed in42.41 seconds
(45-second step), worker0f2e677d2c and unchanged ec59 Native base. Both source
modules start at32000 for different operations; pre-import normalization makes
their target tables consistent, and the retained preparation table is
`binding-merged-targets-20261115.csv`. Trusted export returned0, and both
Native and linked-JIT execution returned0 with the expected scalar result.
The raw target capture, export and execution are under
`/workspaces/store/trees/edit-loop-native/raw/kops-bindings-will-merged-bindings-final-20261115/compiler-operation-bindings`.
This closes the focused import-binding proof after the two fixture failures;
it supplies no normal verifier admission or complete instruction-family claim.
The next complete shared package pass reuses the compiled corpus and the
new census tool. The full normal-load census and its official classification
remain subsequent stages owned jointly with VERIFIED's publication command.

Job729 completed the shared preparation in3,036 seconds on the unchanged
Native base. The finished export plan has31,683 prepared entries; all passed
the shared packaging and binding phase. No normal-verifier admission follows
from preparation alone. Raw step output remains at
`/workspaces/store/trees/edit-loop-native/raw/steps-kops-will-merged-bindings-final-package-20261115`.
VERIFIED's job730 already follows729 and runs the complete ordinary-load
census; its log confirms the prepared pools are current and selects three
parallel batch workers. KOPS does not start another complete census.

VERIFIED's8e266ae61e table supplies the next ordering input within its retained
scalar-address subset: pointer_provenance468 precedes other38, memory_bounds29,
offset_bounds18 and memory_alignment9. Its575 completed rejections are separate
from2,530 incomplete and25 infrastructure outcomes, with318 completed normal
admissions. These are published subset outcomes, not an additive image total.
The largest class needs KOperation-boundary attribution before choosing a new
processor family: an operation's presence in a function does not establish
that changing it would remove an ordinary pointer-authority rejection.

The retained subset also keeps the earlier base-transition limitation:
its image.json says image_predates_verifier_object=true (image07:16:17,
verifier object07:16:47), and orphan705 replaced the base at07:23:51 while
reader706 was active. Its ec59 checkout field therefore does not establish
one guest base for every recorded batch. This exact evidence is handed back
to VERIFIED for the report's scope, preserving every outcome. The full730
census after the now-completed preparation supplies the next matching-input
classification. Historical mutable prepared paths are not reused to decode
older native-record offsets after729 refreshed their objects.

## Current missing-symbol class refresh, job 732

Question: can the existing root/provider refresh resolve the missing private
objects observed by the full census, without another instruction semantics
rule? Job 730 supplied the complete observed first-error class: 3,163 entries
whose diagnostic says `ldimm64 failed to find the address for kernel symbol`.
The existing `kops-literal-source-subset` target refreshed those roots and their
requested providers in the single persistent tree, then loaded all 3,163
prepared definitions normally. Job 732 took 8,205 seconds, including lowering,
preparation and KVM loads. The queue budget was 20 GiB; the normal-load guests
used four CPUs and 4,096 MiB each, with the existing memory-derived parallelism.
No AOT image was built or booted, and no new instruction family was opened.

| Observed class | Verified | Rejected | Incomplete | Load infrastructure |
|---|---:|---:|---:|---:|
| Job 730, before refresh | 0 | 0 | 0 | 3,163 |
| Job 732, after refresh | 1,623 | 1,361 | 161 | 18 |

[current-symbol-refresh-verdicts-20261115.csv](current-symbol-refresh-verdicts-20261115.csv)
retains the generated per-definition results;
[current-symbol-refresh-comparison-20261115.csv](current-symbol-refresh-comparison-20261115.csv)
retains their before/after membership. The adjacent JSON is the producer's
class report. Of the incomplete rows, 135 explicitly report a load worker
killed by signal 9. The remaining 18 infrastructure outcomes still name
missing private objects and stay unresolved. These outcomes are not normal
verifier refusals. The full configuration count and refusal histogram remain
VERIFIED's measurement publication; this focused result is not added to them.

The concrete stale-input diagnostic was unit 0_1221: current Source and its
refreshed idioms product name `.str.72.29373`, which Native defines, while the
retained later stages and load module named `.str.72.29369`. A real make dry-run
scheduled the stale tail correctly. The refresh uses that existing dependency
path, with no suffix alias or byte-matching substitution.

The checkout pin throughout this run was `ec59ec433`. Its component-specific
budgets are 128,000,000 instructions (`BPF_COMPONENT_LIMIT_INSNS`) and 1,048,576
jumps (`BPF_COMPONENT_LIMIT_JMP_SEQ`), matching the observed failures. The
ordinary budgets are 32,000,000 and 65,536; the statistics printer still prints
the ordinary instruction constant even for a component. An earlier version of
this report incorrectly compared the component's failures with those ordinary
limits and inferred a different loaded base. That inference is withdrawn.
The sole Native image was last written at 08:37:36 UTC and its verifier object
at 07:16:47; neither Native nor the exporter changed during this run. The raw
guest version is Linux 7.1.8+, Clang/LLD 18.1.3. The CSV's kernel field identifies
the checkout. The actual remaining scope limit is that these admissions precede
VERIFIED's compiled-instruction-preservation fix; its committed fix and the
completed current Source graph must precede the full confirmation.

Raw output remains under
`/workspaces/store/trees/edit-loop-native/raw/kops-literal-source-subset-will-current-symbol-refresh-20261115/`
and the matching `raw/steps-kops-will-current-symbol-refresh-20261115/`.
The conclusion is a scoped recovery of 1,623 admissions from the observed
missing-object class, with 179 outcomes still unresolved. It supplies no new
instruction-semantics proof, workload execution claim or complete census.

The remaining infrastructure class has a more specific producer limitation:
each of its 18 roots has moved from `src/<id>.bc` to `src/removed/<id>.bc`.
They remain in the retained compilation manifest, while the current extraction
index names their current definitions under new stable IDs. For example,
retired `0_30867` / `t_show.9341` still refers to `.str.36.31902`; the current
index has `0_33040` / `t_show.9342`, and Native defines `.str.36.31906`.
The existing make invocation cannot regenerate a retired Source root. This
identifies a retained-cohort membership limit, rather than an instruction
semantics failure or a reason to invent symbol aliases. The complete current
Source graph and its existing compilation collection must finish before
packaging the next current-configuration census. This producer handoff goes
to VERIFIED; all retired inputs and raw verdicts remain preserved.

Seven incomplete entries return `-EOPNOTSUPP` after printing only the root's
validation header and a zero-instruction summary. Their retained IR includes
by-value `bpfptr_t` or `sockptr_t` arguments, whose record words contain a
`void *`. A likely common source is entry initialization:
`init_native_record_arg()` calls `btf_native_pointer_arg()`, which returns
`-EOPNOTSUPP` without a diagnostic for an unresolved or zero-size non-struct
pointee. The ordinary native pointer-argument path already handles opaque
pointers with zero accessible extent. This is a static diagnosis handed to
VERIFIED, without a guest trace proving that return branch; the seven rows
remain incomplete. It supplies no instruction-family refusal or admission.

## Fixed controls after compiled-instruction preservation, job 733

Question: does VERIFIED's generic compiled-instruction-preservation change
retain the fixed source-control verdicts before the complete current census?
Job 733 updated the sole Native verifier base from kernel `c8d24aad1` and
rebuilt the committed census exporter. The existing verified-source-controls
then submitted its unchanged 38 cases to normal verification in a real KVM
guest, using four CPUs, 2,048 MiB and one load worker. The queue budget was
20 GiB, and the full step took 726 seconds including incremental Native and
tool preparation. No AOT image was built or booted.

| Fixed controls | Expected | Observed |
|---|---:|---:|
| Verified | 18 | 18 |
| Rejected | 20 | 20 |
| Incomplete or infrastructure | 0 | 0 |

[source-controls-preservation-20261115.json](source-controls-preservation-20261115.json)
is the generated expected/actual receipt. The controller also passed its
existing negative-diagnostic assertions. This establishes the fixed sample's
behavior on the updated base; it does not establish complete source admission,
whole-image counts or byte preservation for every compiled definition. Those
remain the complete census and the instruction-preservation control's scope.

The Native image was installed at 17:37:23 UTC and the verifier object at
17:30:15. Raw case objects, load diagnostics and the guest capture remain at
`/workspaces/store/trees/edit-loop-native/raw/verified-source-controls-20261115T173807Z/`;
the step output is `raw/steps-kops-preservation-base-controls-20261115/`.
Job 734 follows this completed producer and updates the canonical current
Source graph and compilation collection. Packaging and the official census
must consume that completed manifest, preserving retired raw data.

## Current Source extraction resource failure, job 734

Question: can the current Source graph complete before packaging the full
census? Job 734 used the committed shared graph on `c8d24aad1`, with 16
extraction workers and a declared 20 GiB queue budget. Available memory at
admission was 23 GiB; the existing host reserve gave this job an actual
11 GiB aggregate limit. After 470 seconds the queue supervisor terminated
its process group with exit 137: sampled tree PSS reached 11,816,752,128
bytes against a limit of 11,811,160,064. Its reported summed RSS was
25,304,031,232 bytes; two processes needed the supervisor's conservative
RSS fallback. Workspace cgroup OOM counters stayed zero. This is a queue
resource failure during extraction, with no compiler or verifier verdict.

Job 737 depended on 734 and never started: its receipt says DependencyFailed
and its worker log is absent. All raw output remains, including
`queue/job-734/trials/1794763657363836305/memory-limit.jsonl` and
`raw/steps-kops-current-source-after-preservation-20261115/`. The extractor's
module log and worker-plan snapshot are retained beside that step's evidence.

The actual argument boundary explains why make's requested width could not
control extraction: `units.mk` omitted `--jobs $(JOBS)`, leaving the extractor
at its CPU-count default. That one argument is now forwarded to the existing
memory allocator. The retry requests eight workers in this shared tree, with
the same hard queue budget; it adds no memory threshold or admission rule.
The completed fixed KVM sample remains job 733. Focused make/memory controls
and the extraction retry follow this committed recipe change; no recovery
success is inferred from the failed attempt.

The first recovery job, 738, stopped in its focused host control after 25
seconds, before extraction ran. Its old assertion expected verified-inputs to
call pools.json directly; the committed pipeline now calls verified-package.
The existing control now follows that stage and still requires its pools
request to bypass units/compilation.json. No test node or resource policy is
added. The original failure output remains in
`raw/steps-kops-source-width-retry-20261115/verified-memory-controls.log`.

Job 739 passed the existing make/extraction host test, then stopped in the
separate stage-memory control after 35 seconds. That control still expected
only kernel-globals to refresh after a Native metadata change, while the
current graph explicitly names Native on every stage that reads it and on
code generation. Its existing assertion now requires those stage stamps to
advance; unchanged-object and unrelated-plugin assertions remain. This is a
second stale fixture expectation, not an extraction or memory-limit result.
Source extraction had not started in this attempt, and its raw output stays
in `raw/steps-kops-source-width-controls-retry-20261115/`.

Job 740 passed the complete existing focused memory-control stage in 33
seconds: the make/extraction test passed in 25.19 seconds, followed by all
real stage-memory controller assertions. The controls retain shard-width
changes, unchanged outputs, interrupted reservations, allocation containment,
Native metadata dependencies and the packaging boundary. No new test node
was introduced. The fixed KVM sample from job 733 remains unchanged.

The same queued job then started the canonical Source retry with `JOBS=8`.
Its extractor log confirms `workers 8`, so the requested width now reaches
the actual producer. Source completion and its memory outcome remain pending;
the passed host controls are not a new verifier admission or recovery count.
Raw output is `raw/steps-kops-source-width-memory-final-20261115/`.

Job 740 completed the current canonical Source graph and compilation
collection at 22:10 UTC. The Source step took 14,506 seconds with eight
requested and observed extraction workers. The queue admitted 15 GiB against
the declared 20 GiB request. Its retained supervisor record reports a peak
aggregate PSS of 9,050,470,400 bytes, summed RSS of 15,692,845,056 bytes and
`aggregate_budget_exceeded: false`. The earlier focused control stage remains
33 seconds. This completes the bounded Source recovery; it is not a normal
verifier-admission count.

The Native ELF stayed at its 17:37:14 compilation, and the completed Source
manifest was written at 22:10:38. Job 741 started next and packages that same
cohort in the one prepared tree. Full verification uses the measured 6,144 MiB
guest size, with concurrency selected from VERIFIED's current measurement.
Old census 730 is not substituted, and duplicate static names are not joined
by dropping their compilation suffixes.

There is a current-head scope qualification: CORE's later main pins kernel
`84983b176`, while this completed producer, the sole kernel checkout and
Native image remain `c8d24aad1`. The in-progress package must retain that
actual compilation scope; it does not label definitions from the newer pin.
Any subsequent Native update needs its matching Source/package before a
current-configuration verified count can be published.

Job 741 failed at 22:55 UTC after 2,674 seconds. The first propagated error
was a missing `inputs/prepared/0_22642/load.tmp.bc` during publication;
`llvm-objcopy` also reported an invalid temporary object in unit `0_22647`.
This was a packaging failure, not a compiler emission refusal or verifier
verdict. The queue admitted 6 GiB, and its retained supervisor reports peak
aggregate PSS of 4,996,017,152 bytes with
`aggregate_budget_exceeded: false`.

VERIFIED identified its concurrent 22:47 recipe test as the other package
writer: `verified-census` also reached `verified-package`, so the two runs
used the same temporary names. Commit `1501110ee0` records the cause.
VERIFIED has started job 743 as the sole package writer, reusing the completed
740 Source and the same canonical preparation directory. KOPS adds no
compiler or loader change for this orchestration failure and queues no
duplicate retry. Raw evidence remains under
`raw/steps-kops-source-width-package-retry-20261115/` and queue job 741.
The full matched census and its verified count remain pending that package.

## Source 740 instruction families and the kprog GS address input, 2026-11-15

The maintainer withdrew the full-census and fixed-control-sample waiting
conditions at 23:23 UTC. KOPS resumed family work beside packaging, reading
740's committed producer outputs without writing `inputs/prepared/`.

Question: which compiled Source families should run first, and does the
unmodified kprog encoder retain the address input of their actual MOV-GS
records? The setup is the retained `c8d24aad1` Native ELF and Source 740,
kprog commit `1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722`, its own pinned libbpf
headers, and the existing Native image in a 2,048 MiB, four-vCPU KVM guest.
The existing measurement fixture was extended rather than adding a test node.

| Step | Result | Seconds |
| --- | --- | ---: |
| 744: focused report fixture | 1 passed; compiled Source can rank without a census | 30 |
| 744: retained Source MC inventory | 31,690 compiled definitions joined; 16 decode workers | 52 |
| 744: pinned kprog installation | upstream tool retained, no source modification | 7 |
| 745: operation-input reader | failed before reading units: test venv lacks PyYAML | 0 |
| 746: same reader with system Python | 5,443 MOV-source definitions; 5,478 actual native records | 12 |
| 747: actual MOV-GS byte comparisons | 11 forms, 17 retained records; zero-GS controls agree, nonzero-GS counterexamples | 17 |

Source-family incidence puts MOV first (5,443), followed by INC (3,561), TRAP
(3,185), DEC (2,927) and CALL (2,754). Families overlap, and these counts do
not predict verified gains. Some source MOVs already lower to ordinary BPF;
the next inventory therefore reads actual native records across every compiled
unit before setting the subsequent proof order. The retained source ranking
is `source740-family-ranking-20261115.csv`.

The MOV-source reader produced 3,020 encoder translations and 2,458 unavailable
translations. Every definition remains a trusted proof candidate in this
intermediate table: an encoder result is neither an instruction-refinement
proof nor a kernel load verdict. The reader exposed eleven distinct single
MOV-GS load byte sequences, referenced by seventeen records. The unmodified
encoder emits the same load statement with and without `gs:`; its statement
has no GS-base input.

Job 747 calls kprog's own native register wrapper and unmodified simulator
statement for each of those actual byte sequences. Each form has sixteen
valid-memory input states at GS base zero and sixteen at GS base 32. All 176
zero-base comparisons agree, and all 176 nonzero-base comparisons differ in
the resulting GPR state. Exact bytes, input ownership and emitted statements
are retained in `source740-mov-gs-forms-20261115.json`; per-form observations
are in `source740-mov-gs-observations-20261115.csv`. This is a concrete
counterexample to using this unmodified kprog translation for indirect GS
loads. It does not establish a fault in the kernel's separate current-CPU
selection rule, which this experiment leaves unchanged.

Limits: the observations compare GPR results on valid reads, not all flag,
fault, memory-authority or concurrency states. They add zero verified
definitions. A complete family proof and the matched normal-load census
remain separate work. No compiler output, image, package, ordinary-code
check, verifier rewrite protection or `coerce_reg_to_size` rule was changed.
Raw outputs remain in `raw/kops-source-ranking-source740-20261115/`,
`raw/kops-operation-inputs-source740-20261115/` and
`raw/kops-segment-observations-source740-20261115/`, with the corresponding
queued step logs and receipts.

## Actual native records, full kprog rendering and scoped model checks, 2026-11-16

Source incidence is an initial priority proxy; actual remaining instruction
records give a different order after ordinary MOVs have lowered to BPF.
Job 750 read all 31,690 compiled units in 39 seconds, retaining 12,863 referenced
native records. Distinct owning definitions rank UD2 first (3,203), then LEA
(1,827), CALL (408), STI (319), CLI (314) and NOP (295). The actual ranking is
`source740-native-family-ranking-20261116.csv`. These are overlapping proof
families, not whole-image verified counts.

An initial adapter error is corrected explicitly. Jobs 746/750 called the
low-level `encode()` and treated its UD2 error as a complete kprog refusal;
754 consequently produced a superseded parser-refusal table. The complete
`append_branch_or_ret()` renderer supports UD2 through
`X86_SIM_L_INVALID_OPCODE_FAULT()`. Job 755 reran the actual record inventory
through that full entry point: 10,929 records render and 1,934 remain
unavailable. The older outputs stay as failure evidence; their parser
disposition is not a result from the complete tool. No normal-load census
used these diagnostic tables.

| Check | Result | Seconds |
| --- | --- | ---: |
| 750 actual record inventory | 12,863 records; source-only ranking superseded for proof order | 39 |
| 751 initial LEA GPR observations | failed: two unrelocated PC-address forms lack the complete code-address relation | 11 |
| 752 LEA with explicit local allocation binding | 9 forms / 3,389 records; 288 GPR comparisons agree | 8 |
| 753 upstream LEA model | Lean 4.19.0 checks 10 modules with 3 concurrent workers | 40 |
| 755 full kprog renderer | 10,929 rendered / 1,934 unavailable records | 37 |
| 755 full-model compile | failed on upstream relative include path; no guest ran | 1 |
| 756 full UD2 model | real KVM rejects the private entry-input ISA before analyzing UD2 | 6 |
| 757 operand-free UD2 opcode model | real KVM rejects its architectural-fault memory access after 2 instructions | 9 |

For LEA, nine local `__bug_table` address forms have their original instruction
bytes and PC-relative relocation shape in the control, bound to explicit
12-byte control allocations. The comparison observes GPR results, not a
certificate for every original allocation or its kernel BTF capability.
The two PC-relative forms from 751 are separate obligations, not evidence
that kprog's complete code-address model is wrong: the low-level encoding
alone omits the program's code-token relation. Nine external resident targets
also require that actual binding, and fifteen compound LEA records are
outside the single-instruction control. Their raw records stay available.
The model's ten Lean modules, including `X86LeaHandler`, check without
warnings or admitted-proof diagnostics. The universal model theorem and
these concrete comparisons do not establish the remaining record-binding,
fault, allocation-authority or concurrency obligations.

UD2 has one distinct observed byte form (`0f 0b`) in 5,508 records belonging
to 3,203 definitions. The unmodified full kprog program first fails in this
kernel on its private entry observer, `BPF_MOV uses reserved fields`, before
any instruction analysis. A second control wraps the same upstream,
operand-free UD2 emitter without those unused entry observers. That ordinary
BPF artifact reaches its modeled architectural fault and is rejected with
`R0 invalid mem access 'scalar'` after two instructions. Neither result adds
support for a private proof ISA to this kernel, and neither changes the
compiled definition. Linux's returning WARN path is a separate environment
relation; kprog's architectural fault alone does not prove it.

`source740-ud2-kprog-verdicts-20261116*.csv` publishes the 3,203 per-definition
trusted proof dispositions from the actual opcode-model load, with its
diagnostic retained in `source740-ud2-model-load-20261116.json`. They are
KOperation proof dispositions, not 3,203 new normal-verifier refusals or
admission losses. Official whole-definition labels still come from VERIFIED's
matched census and measurement command. New verified gain from this work is
zero; the verifier's instruction-preservation and width-eight identity
protections remain unchanged.

Raw 751/752, 753, 755/756 and 757 outputs are under the corresponding
`raw/kops-lea-observations-*`, `raw/kops-lea-model-*`,
`raw/kops-operation-inputs-source740-renderer-20261116`, and
`raw/kops-fault-observations-*` directories, with every queue attempt retained.
CALL is the next actual family: the full renderer records 747 unresolved-call
records across 408 definitions; their kernel call-target/context relation
remains a proof obligation rather than a reason to modify ordinary code.


### UD2 Linux contexts and LEA code-address relation, 2026-11-16

The question is whether the largest actual family can be related to Linux's
returning exception path, and whether the two unresolved LEA PC-address forms
were failures of the model or of the comparison relation. The subjects stay
Source 740 and its Native `c8d24aad1`, pinned upstream kprog and Lean 4.19.0;
no canonical prepared input, image or kernel code changes.

| Check | Result | Seconds |
| --- | --- | ---: |
| 759 reference/dispatcher | UD2 reference module checks; another import runs out of memory | 70 |
| 760 retained independent results | 85 modules retained, 62 checked; NumericAddress fails and dispatcher remains dependent on it | 70 |
| 761 allocation trace | 1 GiB virtual reservations and then an 8 MiB thread stack fail under the admitted 4 GiB address limit | 11 |
| 762 actual UD2 contexts | 5,508 records: 4,177 warning metadata, 1,331 nonwarning metadata; all 3,203 owning definitions stay trusted | 3 |
| 763 allocator option trial | ineffective; NumericAddress still fails; option removed | 2 |
| 764 reduced worker-width trial | NumericAddress still fails; no complete dispatcher result | 5 |
| 765 LEA code-address relation | real KVM, 2 actual forms, 64 relation comparisons agree | 7 |

The generic formal runner now retains independent successes when an import
fails, while failing its actual dependents and the overall command. The
checked `Reference.X86` prints `ud2_step`, `ud2_decodes` and `ud2_refines`
depending on `propext` and `Quot.sound`; the retained log and module table are
published here. This establishes the upstream reference model's architectural
fault result, not its entire dispatcher, concrete instruction fidelity or the
Linux handler. The resource failures remain recorded; no memory protection
was relaxed, no upstream theorem was edited, and ineffective allocator
settings were removed. Repeating these trials requires a changed resource
condition, rather than treating them as semantic refusals.

The Native BTF layout gives a 12-byte `bug_entry`, a 16-bit flags field at
byte 8 and the bug-address displacement at byte 0. Every actual UD2 record
binds through its ELF relocation to a table entry. The two context tables
publish the metadata grouping and trusted labels. Warning metadata does not
prove return: Linux can panic or take another exceptional path. Nonwarning
metadata also does not prove termination; the CFI handler is a separate path.
`arch/x86/kernel/traps.c::handle_bug` and `kernel/lib/bug.c::__report_bug`
show why the interrupted frame and source B/D premises must stay explicit.
WARN_ONCE can change diagnostic state; there is no assertion that all global
memory is unchanged. Source 740's verifier fallthrough remains its existing
conservative returning-frame approximation. These context tables neither
replace the normal census nor add an ordinary-code check.

For 765 the complete upstream renderer emits `X86_SIM_X86_CODE_ADDRESS` for
the actual seven-byte RIP-relative LEA records. The comparison relates that
logical code token to the actual next-instruction label executed by the CPU,
checks its CODE tag and checks every other architectural GPR for equality.
There are 16 input states at each of two GS bases for each form; the 64
relations agree with the original bytes. The earlier scalar mismatch from
751 remains raw evidence of the inadequate comparison relation. Nine external
resident targets and fifteen compound LEA records still require binding or
composition; the successful local controls and model theorem do not certify
all allocation, flag, fault or concurrency obligations. New whole-definition
verified gain remains zero, and VERIFIED owns the official matched census.


### CALL target contexts, 2026-11-16

Job 767 checks the complete CALL family against the unmodified upstream
`KernelTypes` and `kfunc_codegen` using the same Native BTF, without loading or
rewriting a definition. Its 747 records contain 783 call instructions across
408 owning definitions and 34 relocated target names. The BTF bridge renders
387 calls; 396 lack a supported target signature. All definitions retain
trusted proof labels in `source740-call-context-definitions-20261116.csv`.
The target table and exact upstream signatures/statements are published
beside it. The earlier job 766 failed because the upstream instruction
objects are immutable; the adapter now uses their dataclass replacement API.
Both attempts take one second and their raw output remains retained.

The largest target is `preempt_schedule_thunk`: 320 calls across 192 owning
definitions have a BTF `void(void)` signature. This only makes the upstream
bridge render; `arch/x86/entry/thunk.S` and its `THUNK` macro additionally
preserve interrupted registers around the scheduler. Ordinary SysV argument
and clobber treatment is not a proof of that assembly contract. Population
count and user-memory assembly helpers are the next actual target groups;
they retain missing-signature or exceptional-memory/ABI obligations. There
is no substitution of a hand-written target list, no new runtime contract
check, and no assumption that a BTF prototype proves callee effects. The old
408-row unresolved-call table records the unbound renderer stage; this new
context evidence supersedes its implication that every target lacks a
renderable bridge, while preserving every trusted disposition. New verified
gain remains zero and the official normal-load census is independent.


### Complete actual-family proof-disposition handoff, 2026-11-16

Job 768 runs the existing disposition command over every actual mnemonic in
one batch, with the actual operand-free UD2 model receipt. Its two CSV pages
contain 7,547 family/definition rows covering 5,688 distinct owning definitions.
All proof labels stay trusted: 2,905 rows await refinement/binding, 1,439 retain
full-renderer limitations and 3,203 retain the UD2 model-load refusal. These
are overlapping family dispositions, never sums of normal-verifier losses.
The model-refusal association applies only to UD2, not to other families in
that same definition. Composite records retain their complete rendering
limitations rather than pretending that each isolated mnemonic suffices.

The full table makes STI, CLI, NOP and every smaller actual family visible
without replaying a census or publishing incomplete one-function reports.
CALL's later target-BTF bridge and the successful scoped LEA comparisons are
additional evidence, not completed whole-definition proofs; their trusted
labels agree with this table. `source740-all-kprog-verdicts-20261116*.csv`
and its JSON receipt are the measurement handoff. They attach proof context
without changing any of the six definitions, normal-load results, code or
image. VERIFIED owns publication through the measurement command alongside
the matched 748 census.


The independent 760 results also check `Refinement.X86Lea`,
`Refinement.X86Call`, `Refinement.X86Push`, `Refinement.X86Scalar` and
`Refinement.EntryEnvironment`. Their model equalities compose materialized
native addresses and successful stack-transfer/canonical-target premises;
they do not establish a kernel callee's assembly ABI or mutable effects.
These successful imports were already retained in the published module table
and need no repeated build. Job 768's measured reporting time is one second.


### Actual CALL target bodies, 2026-11-16

Job 769 takes every target discovered from the actual CALL family, resolves
its sized function symbol in the same Native ELF, and disassembles the 34
bodies in parallel. The complete upstream renderer accepts 19 body instruction
sequences and leaves 15 with external/indirect target or instruction limits.
The table `source740-call-native-bodies-20261116.csv` retains exact addresses,
sizes, instruction counts and failures; raw `bodies/*.asm` and `*.json` retain
all bytes and rendered statements. This diagnostic takes one second, with no
guest or new compilation and no per-function allow list.

The two scheduler thunks have balanced saves/restores in the actual ELF,
with their internal C scheduler calls still unresolved by the unbound body
renderer. Population-count and user-memory leaf instruction bodies render,
but this alone proves neither their nonstandard call interfaces nor fault
continuations. Crucially these are pre-boot Native ELF bytes, not observed
runtime-patched text. The user-memory bodies visibly retain the runtime-const
placeholder and inactive NOP alternative slots; the boot-time constant and
feature patches, exception recovery and mutable callee state remain separate
obligations. No pre-boot disassembly is promoted to a resident-body proof.
All labels stay trusted and the six measurement definitions are unchanged.


### Universal CALL relocation model, 2026-11-16

Job 770 extends the existing parallel Lean import builder to the pinned
upstream translation-validation modules, without editing those sources.
`NativeLinkRelocation` and `NativeLinkRelocationTable` check, including the
E8 signed-displacement target equation, code-byte frame, canonical decoder
and CALL state/event preservation and reflection for every accepted patch
table. The exact printed axiom dependencies and module table are published
here; they include Lean's `ofReduceBool` for some table-separation results.
These universal model results retain their range, target, code-separation
and invocation premises. They do not prove that the actual current JIT
artifact satisfies every premise or that a called C/assembly body preserves
the caller's state.

The same 39-second job retains 140 modules and checks 16 more, but
NumericAddress fails to create a thread and its five dependent modules,
including ControlABIComposition, remain incomplete. Job 771 separates module
pool parallelism from per-Lean-process threads, trying one internal thread;
it still fails after six seconds. This time the queue admitted 3 GiB, rather
than the earlier 4 GiB, so it is not a completed test of the one-thread option
at 4 GiB. The following UD2 target never runs because the first make target
fails. No memory protection, model premise or compiled definition changes.
The independent-module pool remains parallel. There is no whole-definition
verified gain.


Job 772 binds the generic CALL relocation model to all 783 actual source ELF
call sites: every call is five-byte E8 with exactly its external target's
PC32/PLT32 relocation at the immediate, addend -4 and an undefined source
symbol. The published table retains each raw relocation and the corresponding
sized target in the pre-boot Native ELF. ELF's `S + A - P` then gives
`target - (PC + 5)`. The checked universal model applies only after its
signed-range, final target identity, code-frame and caller-state premises
are supplied. These symbolic facts do not claim that a runtime patch occurred;
all definition labels remain trusted. The check takes one second.

A distinct internal-task-pool configuration in 773 also fails after one
second: Lean's frontend asserts `g_task_manager` when its internal pool is
disabled. Thus neither that configuration nor the earlier one-thread trial
solves the resource issue. The independent-module pool and its retained
successful results remain useful; no further identical resource trial is
needed. Raw 771 and 773 remain available with actual admitted budgets and
commands. The next independent tool step is the complete upstream native-link
input path, whose host Rust dependency is not installed yet; current renderer
and native-CPU controls remain scoped to their actual intermediate inputs.


### Complete upstream proof-link input path, 2026-11-16

The question is which actual records can reach the full upstream proof-input
renderer, including native-link's relocation and entry transformations.
The unmodified pinned native-link builds in the persistent tool build using
one shared Rust 1.85.0 host dependency. Job 774 takes 93 seconds under the
admitted 3 GiB limit, with sampled peak PSS 829,386,752 bytes and no aggregate
budget excess. Its archive stays in raw; no kernel, image or Source build
runs. The memory controller chooses one Cargo worker inside the constrained
budget; all subsequent independent record jobs use 16 workers.

Each original native record receives a sized entry symbol in a separate raw
proof fixture so the upstream linker can find its boundary. This changes
fixture metadata, never the canonical compiled unit or original text. The
command uses `--mode proof --preserve-entry-abi`. Proof-link transformations
and their preservation premises stay explicit; an intermediate generated
artifact is not silently treated as the original compiled definition.

| Check | Result | Seconds |
| --- | --- | ---: |
| 774 upstream native-link build | succeeds with one shared Rust installation and persistent build | 93 |
| 775 first linked-input collection | upstream renderer crashes on an empty linked NOP stream; partial raw retained | 2 |
| 776 complete linked-input collection | every 12,863 record attempted; independent results retained, final command fails for pipeline bugs | 57 |
| 777 per-definition disposition publication | 5,688 owners / 7,547 overlapping family rows, all trusted | 1 |

The 776 collection retains 6,163 linked-and-rendered records, 3,887 linker
limitations, 1,929 later rendering limitations and 884 pipeline errors. All
5,508 pure UD2 records link and render; this confirms that UD2 support itself
is present beyond the primitive encoder. The existing actual model-load
refusal still applies in proof scope, with its private-entry ABI and Linux
fault environment limitations unchanged. Of the pure LEA records, 3,398 fail
linking (3,389 reference local `__bug_table` section symbols), while the two
PC-address forms link and render. The upstream linker refuses that section as
outside its rodata/bss binding. The 752 controls therefore establish only their
explicit local allocations, not an original `__bug_table` binding.

The upstream linker removes the 884 pure-NOP streams to zero bytes. Its
renderer then indexes an empty instruction list. The adapter now records that
pipeline error for each affected record, continues all independent records,
retains the complete table and returns failure after collection. No NOP
identity or boot alternative is declared proved, no error is hidden as an
ordinary verifier rejection and no function is removed from the image.

`source740-linked-kprog-verdicts-20261116*.csv` (three bounded pages) and its
receipt replace the earlier unbound-renderer table as the current proof
attachment. Their 7,547 family rows retain 572 pending proofs, 2,098 linker
limitations, 1,411 renderer limitations, 263 owners/families with pipeline
errors and 3,203 UD2 opcode-model refusals. These overlap by owning definition;
all 5,688 unique owners keep trusted proof labels. The earlier table remains
historical intermediate evidence. None of these counts is a normal census
loss or a redefinition of any of the six measurements. New whole-definition
verified gain stays zero; VERIFIED publishes the attachment through the
existing matched-census measurement command.


### Empty-stream repair and focused normal model load, 2026-11-16

The 884-record pipeline error is repaired once in the existing upstream
`x86_abi.check_definedness`: an empty instruction sequence contributes zero
stack extent and zero finite return sites. The tracked four-line patch is
`../kprog-empty-stream.patch`; it is applied to the single shared kprog source
installation, without a second implementation or source copy. Nonempty
analysis, C simulator semantics and the Rust linker stay unchanged. This
relaxes an invalid analysis entry assumption; it adds no ordinary-code
compiler, runtime or verifier check. Tool identity from this point is the
pinned upstream source plus that explicitly recorded patch.

Job 778 retries only the 884 recorded pipeline errors in parallel and retains
the other 11,979 outcomes with their original artifact paths. It finishes in
five seconds: 7,047 linked-and-rendered records, 3,887 linker limitations,
1,929 renderer limitations, zero pipeline errors. The total remains 12,863;
none of the raw failed attempts is deleted or overwritten. Empty linked
models are generated rather than treated as proved NOP erasure; boot
alternatives and original artifact correspondence remain obligations.

Job 779 compiles the actual repaired source and performs its normal verify-only
load in a 2 GiB KVM guest. All 884 empty-record models have one exact C source
form, so one compiled model load represents that form. The guest boots and
the model is refused with EINVAL (`BPF_MOV uses reserved fields`) before
instruction analysis. This is the existing private proof-entry ABI limitation,
not evidence that a native NOP is unsafe. The generator fix succeeds; no
whole-definition verifier gain is claimed and every label stays trusted.

The first combined report, 780, incorrectly associated the pure-NOP model
receipt with 32 compound NOP-family rows. Its raw output is retained and
superseded. The shared reporter now binds every model outcome to its actual
form owners by exact compiled ID and record offset, covering all families
without function-name lists or aliases. Job 781 publishes the corrected
complete table: 572 pending family rows, 2,098 linker limitations, 1,411
renderer limitations and 3,466 actual model refusals (UD2 plus the covered
NOP records), across 7,547 overlapping family rows / 5,688 unique owners.
The six measurement definitions and all ordinary census tiers are unchanged.

Use `source740-repaired-kprog-verdicts-20261116*.csv` (three bounded pages) and
its JSON receipt as the latest measurement proof attachment. Earlier tables
retain their explicitly intermediate scopes. The same-cohort kernel pointer
has also been aligned by VERIFIED's `840486e338` with `c8d24aad1`; this does
not rebuild or relabel Source 740 or the ongoing matched census. New
whole-definition verified gain stays zero.


### Universal RIP-relative LEA step, 2026-11-16

The largest remaining LEA binding class references writable `__bug_table`
metadata, which also contains code and string relocations. Treating it as a
fresh readonly byte array would change the premise. This proof instead closes
the address-only instruction step before object capabilities: a seven-byte
REX.W/RIP-relative LEA computes a value without reading the target memory.

Tracked patches extend the existing upstream `NativeLinkRelocation` module
and reuse its canonical X86 decoder, signed-relocation equation and existing
`Refinement.X86Lea` C-simulator materialized-address core. No separate decoder,
interpreter or ordinary-code verifier rule is introduced. The theorems cover
all 16 destination GPRs and every 32-bit displacement; decoding produces
`PC + 7 + signExtend(displacement)`. Under the existing signed-range premise,
the relocated destination equals its target. The complete canonical-model state theorem
preserves flags, modeled XMM0, memory, permissions and ordered effects, apart
from the specified destination GPR and next PC. Logical code/object tokens
still need their existing representation relation, and target object authority,
lifetime, runtime patching and compound-record composition remain separate.

Job 782 fails after 24 seconds because the newly written associativity step
does not close; its error and generated `sorryAx` diagnostic are retained and
are not a checked proof. The corrective tracked patch supplies the explicit
`(PC + 2) + 5 = PC + 7` equality. Job 783 checks the entire module in 25 seconds,
with the exact printed axiom dependencies retained here. The handler theorem
uses Lean.ofReduceBool along with the listed foundational axioms; the final
checked module prints no admitted-proof axiom. No memory guard or theorem
premise is relaxed. Module-level parallelism remains in the existing runner;
this focused dependency finishes within a minute. New whole-definition
verified gain remains zero and the current trusted labels are unchanged.


Job 784 completes the actual-record premise table in three seconds: 3,415
LEA instructions across 1,827 owning definitions, with 3,401 matching the
proved RIP64 template and 14 outside it. Of the matching contexts, 3,389
point to writable `__bug_table`, nine need external-symbol binding and three
are unrelocated PC-relative forms. One PC-relative form belongs to a compound
record; this is separate from the two earlier single-instruction controls.
The CSV retains every actual instruction byte, destination, source displacement,
text relocation, target section flags and object-internal code/string
relocations. Final load-time PC/range/target and object authority remain
explicit premises; an unrelocated zero displacement is never mistaken for a
final relocated address. All owning definitions keep trusted proof labels.
The template/model evidence adds no ordinary code check or new whole-image
number; it does not establish all operations in a compound record.


### Remaining LEA instruction form and hardware boundaries, 2026-11-16

The fourteen LEAs outside the RIP64 template are all in-place register-plus-
signed-byte forms inside sixteen-instruction compound records. A second
tracked extension to the same upstream relocation module proves this generic
form for every one of the 16 GPRs and all 256 displacement bytes, including
the RSP/R12 SIB encoding. It composes the existing materialized-address LEA
handler with the canonical decoder and preserves the rest of the canonical
state and event trace. It proves the local instruction step; the surrounding
loop, atomic behavior, object authority and entry/token representation are
still independent obligations.

| Check | Result | Seconds |
| --- | --- | ---: |
| 785 RIP hardware fixture preparation | fails on missing upstream import path; no guest runs | 1 |
| 786 RIP hardware boundaries | 80 forms / 2,560 state comparisons, zero differences in real KVM | 7 |
| 787 added self-addressing model | full-frame statement syntax fails; not a checked module | 44 |
| 788 self-addressing hardware boundaries | 96 forms / 3,072 comparisons, zero differences in real KVM | 10 |
| 789 complete model module | both template decoders, materialized handler composition and full-frame theorems check | 46 |
| 790 actual instruction premises | all 3,415 LEAs bind to one of the two modeled templates | 3 |

The same hardware runner observes all destination registers, signed32 or
signed8 displacement boundaries, arbitrary test input GPR values, selected
arithmetic flags and DF, modeled XMM0 and 64 private stack bytes. The signed-
byte control also includes the actual displacement four. Each input uses two
GS bases; the proof's LEA templates have no segment override. RSP is represented
as an offset from the observer's captured entry stack base, and the expected
post-state uses that explicit relation. Hardware outputs are not normalized
after comparison. The observer captures flags before clearing DF only in its
host-C epilogue, so the recorded DF remains available for comparison while
the C caller's ABI is restored. These are bounded hardware observations,
separate from the universal theorems and from a certificate for all hardware
state or concurrent/interrupt behavior. They compare against the canonical
LEA post-state, not the complete production simulator dispatcher.

The initial 787 module error generates a diagnostic admitted-proof axiom;
that failed result remains raw and is superseded. The corrected 789 checks
all prior RIP64 and new self-addressing results together; exact axiom
requirements (including Lean.ofReduceBool for handler composition) are
published in the model log. The shared patch installer records applied inputs
by timestamp in the persistent tool build so later patches to the same source
do not reapply earlier ones. No duplicate theorem implementation or source
copy is installed, and no ordinary code check, runtime instruction or compiled
body changes.

The latest LEA address table contains 3,401 RIP64 and 14 SELF64_disp8
instructions across the same 1,827 owners. It preserves all 3,389 writable
bug-table targets, nine external symbols and three PC-relative contexts;
the self-addressing contexts need compound-record composition. All definition
labels remain trusted and the six measurement definitions stay unchanged.
`source740-lea-address-*` supplements the current all-family proof attachment,
not a new whole-definition count. The older RIP instruction table's second
page is moved to the standard `...-20261116-001.csv` name so the shared paged
reader discovers it; its contents are retained.

Maintainer commit 43176632f8 advances main's kernel gitlink to 8630c440b
again. These proofs and guest controls still state their actual Source 740 /
Native c8d24aad1 cohort. KOPS leaves that single in-use tree and image with
VERIFIED while its census reads them, and claims no experiment on the newer
parent pin. New whole-definition verified gain remains zero.

### Source 740 UD2 fault delivery and conditional Linux return contract

The question is whether the architectural invalid-opcode model can be treated
as the Linux WARN/BUG behavior at all actual UD2 sites. The setup retains Source
740, Native c8d24aad1, pinned kprog plus the tracked proof-input/theorem patches,
and a real 2 GiB/four-CPU Native verification guest. No AOT image is built or
booted, and neither a compiled definition nor its admission tier changes.

| Check | Result | Seconds |
| --- | --- | ---: |
| 791 fixture build | declaration-order failure before a guest runs | 0 |
| 792 first fault-frame comparison | guest boots; nonarchitectural observer slots cause comparison failure | 6 |
| 793 corrected hardware observer | 32 bounded fault frames agree; zero differences | 9 |
| 794 conditional model | two new proof errors; module not checked | 46 |
| 795 first proof repair | remaining relative-address cancellation error; not checked | 45 |
| 796 context report | dependency failed; never starts | 0 |
| 797 complete theorem module | flags, relative-address and conditional PC/frame lemmas check | 50 |
| 798 actual metadata premises | 5,508 records / 3,203 owners retain trusted labels | 3 |

Every actual selected UD2 record has the same literal two bytes `0f 0b`.
The hardware observer installs an alternate signal stack, records SIGILL's
saved frame before any fixture recovery, and checks the fault PC/address,
vector six, zero error code, ILL_ILLOPN, all sixteen architectural GPRs,
flags, modeled XMM0 and 64 private stack bytes. RSP retains the existing
explicit entry-base coordinate. The saved flags include RF added by exception
delivery; that expected bit is stated before comparison, separately from the
ISA's unchanged pre-delivery state. Input arithmetic flags and DF vary; two
GS bases are used. The original 792 failure compared sixteen extra slots that
are only observer bookkeeping with sixteen real GPRs; the corrected comparison
names each actual architectural field and retains component comparisons in the
raw frame CSV. Recovery changes the user signal frame only after capture and
advances its PC to the wrapper continuation. This is a userspace fixture,
not a kernel WARN return certificate or execution of a compiled definition.

The additional lemmas in the existing upstream NativeLinkRelocation module
check all 16-bit metadata flags: the local report update preserves every bit
except DONE, retains WARNING, and marks WARN_ONCE done; an already-done once
warning skips the __warn call but can retain other report effects. The relative
bug-address theorem retains a signed32 binding premise. The handle_bug PC
algebra accepts an arbitrary returned report/CFI state: handled and unchanged
PC advances two, handled changed PC stays changed, and an unhandled result
restores the fault PC. Other fields remain those of the returned state; no
claim preserves them from the pre-fault state. Callback return, its memory and
ordered effects, panic policy, actual exception delivery/exit and the C source's
correspondence to this conditional algebra remain explicit obligations.
Diagnostic admitted axioms in failed 794/795 are superseded by the successful
797 module; exact successful axiom requirements are published.

The actual metadata report now requires the observed PC32 relocation kind,
retains its field offset/symbol/addend and original section flags, and keeps
initial flags distinct from shared mutable runtime flags. All 5,508 tables
are writable; 2,661 initial WARN_ONCE sites can set DONE. There are 4,177
warning-metadata and 1,331 nonwarning-metadata records. Neither warning nor
nonwarning alone establishes a return or a terminal behavior: report/panic/CFI
and frame effects must be related to the actual kernel. ELF writable status
does not prove runtime write authority, identity or lifetime. The new
`source740-ud2-return-*` tables and `source740-ud2-fault-*` evidence supplement
the existing all-family attachment; all 3,203 UD2 owners remain trusted in
proof scope. The six measurement definitions and ordinary census tiers stay
unchanged. Raw runs, including both failed comparisons and proof errors, stay
under their original steps/observation/model directories.

### Proof-only scalar entry compatibility, complete affected-form batch

The question is whether the private proof-entry instruction is essential to
checking the affected models through this Native kernel. The setup uses the
same actual Source 740 records, the one shared kprog prefix and Native
c8d24aad1. A tracked prelude overrides only UNSPECIFIED and numeric entry-SP
observations with two fresh ordinary helper results per visit. The normal
verifier marks each get_prandom_u32 RET_INTEGER result unknown; the prelude
casts two to u32 and joins them into a u64. Raw socket context is declared as
such, and arbitrary scalar return bits are retained. CODE, RETURN, NUMERIC,
exclusive-choice and native object/callee bindings keep their upstream
meaning. No compiled definition, production call path, kernel or image changes.
This is a proof-input compatibility probe, not a certified native entry ABI.

| Check | Result | Seconds |
| --- | --- | ---: |
| 799 NOP with scalar entry | one model accepted, 51 instructions analyzed; real 2 GiB guest | 7 |
| 800 fresh-choice algebra | proof tactic's constant-shift internal error; not checked | 46 |
| 801 UD2 with scalar entry | model refused at its null fault-store after 48 helper calls; real guest | 12 |
| 802 complete algebra module | every u64 and arbitrary fresh-choice prefix reconstructed; checks | 49 |
| 803 affected-form batch | 34 ALU32 compile errors; eight compiled; duplicate plan targets stop loading | 18 |
| 804 repaired affected-form batch | all 42 compile and load; ten models accepted, 32 refused | 9 |
| 805 scoped owner association | 5,688 owners / 7,547 overlapping family rows remain trusted | 0 |

The algebra is universal over two independent abstract u32 outcomes and over
arbitrary-length lists of choices. Its corrected bitwise proof avoids the
upstream tactic error; exact successful axioms are published. This says
nothing about concrete PRNG surjectivity: verification-only never executes
the proof programs or samples their randomness. The relation from the
verifier's helper abstraction through the emitted BPF, its scoped private
helper effects, and the native input/stack/pointer environment still needs
certification. No native helper event is erased globally, and no finite seed,
constant return or cached choice substitutes for a fresh input.

All 7,047 currently linked/rendered records reduce to 42 distinct C forms,
including compound records. Preparation now uses the existing memory-profiled
pool, retains each compile error and continues independent forms. Its first
pool used one worker under the actual 3 GiB job budget and initial memory
estimate; learned per-unit peaks permit six workers on the corrected run.
The normal guest loads two proof programs at a time in 2 GiB with four CPUs.
No load is missing from the final 42-row result. The repaired Clang command
states BPF v3, which the simulator's existing `+w` ALU32 operand requires;
each loader target label is distinct while its actual program symbol remains
unchanged. Failed and successful generated C, BPF objects, commands and logs
stay with the raw runs. Each compiled form receives its own retained load
index, and preparation errors cannot borrow a different form's load result.

The mixed outcomes are associated through exact form/load-index and compiled
ID/record-offset ownership, including every mnemonic of a compound record.
The supplementary table has 3,946 family rows with model refusal, 2,098 link
limitations, 1,410 render limitations and 93 accepted-model/refinement-pending
rows. These are overlapping proof-scope diagnostics, not new measurement
numbers. All 5,688 definition labels remain trusted. In particular, the ten
accepted proof models do not establish the safety of their containing native
definitions. The current ordinary census and the previous primary repaired
attachment stay separate; `source740-scalar-entry-*` supplies the new entry
scope and outcomes to VERIFIED. Whole-definition verified gain remains zero.

The experiment's existing config now lists the one current ordered formal
patch set, and all theorem recipes read it. Earlier recipes each listed only
their local patches even though they shared the cumulatively patched source
module; the common input list states the actual source rather than implying
an earlier isolated tool version. It adds no execution gate or second source
installation. The six measurement definitions remain unchanged.

806 checks the actual failed 803 collection through the corrected owner
association: 4,039 affected family rows remain pipeline errors, with no
accepted model or semantic refusal borrowed from another form. It also runs
the current config-driven theorem recipe: all 47 existing modules are
retained from the checked builds, with the full nine-patch input set stated.
This takes one second plus a zero-second retained theorem step and boots no
additional guest. Its negative-path receipt is supplementary evidence, not
the final successful 804 dispositions.

The final input variation removes even the probe's synthetic native RDI/context
binding. `socket-scalar-all` initializes every ordinary GPR from a fresh
unknown scalar, keeps RSP's existing offset-zero representation with a separate
unknown numeric base, and leaves helper/context bases null. The BPF program
still has its declared raw socket context, but that context supplies no native
argument capability. This broadens numeric inputs and withholds pointer
authority; it does not invent a concrete object binding. 807 boots the real
2 GiB guest, prepares all 42 forms with six workers, and completes every load
with two workers in 14 seconds: ten accepted, 32 refused. 808 associates those
actual outcomes in one second; all definition labels remain trusted, with the
same 93 accepted-model/refinement-pending family rows. The latest supplementary
`source740-all-scalar-register-*` files state this entry scope; the earlier
raw-context probe is retained for its explicit, narrower setup. Native code/
return/stack/object authority, source calling convention and scoped helper
effects remain separate from the checked all-word choice algebra. These are
not whole-definition admissions, and the six measurement definitions remain
unchanged.

### Whole-definition census correction: current-task proof-call clobbers

The maintainer's 03:53 direction identifies the missing outcome: accepting
small models had not turned whole compiled definitions verified through the
census load path. Work now starts from the actual census's terminating
failure. The retained 730 census has 205 UD2-family definitions stopping at
`R12 !read_ok`. A representative full log initializes W12, expands a current-
task KOperation to helper158, then loses R12 before its later read. The actual
prepared body carries the KOperation at that point, not an ordinary helper.
LLVM's native call-clobber mask already includes R12; changing ordinary helper
ABI rules would misidentify this failure.

The native current-task recipe emits only a GS load into RAX. Its proof uses
the ordinary typed current-task helper, whose generic caller-save invalidation
also clears R1-R5/R12. Kernel 12816872d adds one descriptor-defined preservation
mask for helper calls in the temporary KOperation proof. Forward verification,
argument-alias liveness, live-register definitions and precision backtracking
use the same mask. Ordinary helpers keep their existing effects. Restoring
the KOperation restores its original instructions and clears temporary aux
metadata. Native emission and coerce_reg_to_size's early return for size eight
or larger remain unchanged. The kernel pin moves forward from main's 8630,
preserving the intervening CORE and PERF changes.

| Focused check | Actual result | Seconds |
| --- | --- | ---: |
| 809 subset launcher | import-path failure before a guest starts | 1 |
| 810 fresh whole-definition baseline | all 205 load through the census exporter: two verified, 203 rejected | 26 |
| 811 changed verifier/descriptor objects | four objects compile in the one persistent build tree | 11 |

810 selects definitions automatically from Source 740's actual UD2 instruction
records intersected with that retained diagnostic, then reads the canonical
prepared objects. It supplies only referenced object/frame inputs, calls the
same normal export_units and collect_verification used by a census batch,
and uses the existing census summarizer. No Source or prepared object is
written, and no trusted retry, standalone model, JIT export or AOT image is
used. The real 2 GiB/four-CPU Native guest completes all 205 planned rows.
190 still stop at R12; thirteen stop at other helper diagnostics. The two
accepted definitions are explicitly the pre-repair baseline, not gains from
12816872d. The next focused comparison targets the current repeated R12 class
on the repaired Native, and its rows must supply any claimed whole-definition
gain. The common paper measurement definitions are unchanged.

The compiled objects in 811 use the retained Native Kbuild flags and peak at
783,492 KiB for the sampled process tree. This does not yet mean the repaired
verifier ran: Native c8d remains the input of the in-flight 748 census. Before
replacing that one Native, its two current guests need a result checkpoint
and the old reader must stop, otherwise later batches would silently mix
kernels. VERIFIED was woken by terminating only its listed Pueue wait-client;
KOPS did not terminate 748 or its guests. Kernel/source/subset work proceeds
while that concrete input dependency is handled.

812 recollects the retained 205 load rows without a second guest. The focused
summary now has no full-census previous manifest: definitions outside this
selection are excluded from its comparison, rather than falsely reported
as regressions. comparison.csv retains the exact selected before/after rows.
The superseded derived receipt stays in raw output; the published receipt
is corrected. Measurement definitions are unchanged.

After VERIFIED stopped the two old census readers, job 813 incrementally
updates the sole Native verification base at kernel 12816872d. It requests
12 GiB and 16 build workers and runs native-only, with no AOT image target.
The next subset reparses the same selected retained LLVM into the canonical
prepared tree against that Native, then loads all current 190 R12 failures.
The source compilation remains 740, distinct from a future official matched
Source/image census.

813 completes the in-place Native update at 04:40:59 UTC in 642 seconds.
Its 12 GiB queue budget holds: sampled aggregate PSS peaks at 6,479,104,000
bytes. This is a build result; execution of the repaired verifier still
requires a real guest load.

814 ends at 04:47:16 with status 137 before any guest starts. Its 8 GiB
aggregate budget was exceeded (sampled PSS 8,603,692,032 bytes). The focused
packager discovered provider dependencies and entered units.mk; the newer
Native linked IR invalidated src/index.json, triggering full Source
extraction with sixteen workers. Its report plan is empty. This supplies
neither a verifier refusal nor a repaired-definition verdict. Raw outputs,
including partial preparation and extraction, remain in the persistent tree.

The independent VERIFIED package job 815 already owns that same Source and
prepared update. The next focused load therefore follows 815 and reads its
canonical export directly, without another preparation request. Selection
still intersects the actual Source 740 UD2 records with the 190 baseline
R12 failures. Its resulting cohort must state the current package inputs;
it cannot support an unchanged-compiled-input causal comparison if the
provider refresh changed those inputs. Official six-number measurement
definitions remain unchanged. No further whole-definition gain is claimed.

816 completes the focused whole-definition load at 06:06:47 UTC, after shared
package 815 succeeds. All 190 selected definitions have prepared entries and
normal-load rows: 26 verified, 164 rejected, with no missing rows. The real
2 GiB/four-CPU guest uses two load workers and finishes in 16 seconds. The
published native128-definition-* tables retain every definition's outcome.
120 still stop at R12 !read_ok; the other refusals include pointer contracts,
bounds, alignment and helper binding/type diagnostics. The 26 passes are
actual whole-definition normal-load verdicts, rather than accepted models.
All selected definitions were rejected in 810, but 815 refreshed provider
inputs before 816, so this is a current-package result rather than an
isolated numerical effect of the current-task descriptor patch. It is not
an official whole-configuration measurement.

The remaining R12 logs expose the same proof-call boundary class in two
forms: the per-CPU descriptors' temporary this_cpu_ptr helper, and temporary
typed proof services such as pushf64. Both appear inside original compiled
KOperation definitions. The per-CPU native emitter preserves R12, while
ordinary helper invalidation clears it; the pushf64 native recipe also
preserves argument registers that its temporary kfunc call clears. The next
repair extends descriptor-scoped call effects to those actual proof calls,
leaving ordinary calls and native emitted code unchanged.

Kernel fa4c32bac implements that extension using the existing temporary mask,
including forward verification, argument tracking, liveness and precision
backtracking already sharing it. Typed proof-kfunc calls now receive the
same descriptor contract as stock proof helpers. The fixed typed-opcode
macro preserves R12 only: its native recipes leave the physical sixth
argument R9 untouched, while other native scratch outputs retain their
conservative call effects. Every per-CPU read/store/arithmetic/xadd/cmpxchg
descriptor preserves argument registers across the temporary CPU-selection
helper; explicit proof instructions still update all native result/scratch
registers. Ordinary calls carry no preservation mask, and restoring the
original KOperation clears the temporary aux data. No native instruction
bytes, verifier input checks, header layout or ordinary call ABI change.

817 compiles the eight affected verifier/descriptor object targets in the
one persistent build in 12 seconds, sampled PSS 505,078,784 bytes within its
4 GiB budget. This is a build diagnostic. The queued execution chain is
818 Native-only update (12 GiB), 819 target-binding/pool refresh retaining
815's completed LLVM packages (8 GiB), then independent 820 normal-load
comparison and 821 existing frame/flags/per-CPU controls (4 GiB each).
820 repeats all 190 entries, including the 26 accepted in 816, to expose
both recovery and regressions. 821 adds an ordinary-helper R12-clobber
negative arm to the existing instruction-preservation control. The new
kernel's guest results remain pending; no admission increment is inferred
from compilation or queue submission. The raw 816 inputs and logs remain
retained, and official measurement definitions remain unchanged.

818 finishes the sole Native update at 06:28:12 UTC in 616 seconds with
sampled PSS 6,461,455,360 bytes under its 12 GiB budget. 819 completes the
binding/pool refresh at 06:37:19 in 547 seconds, sampled PSS 1,429,948,416
bytes under 8 GiB. The completed LLVM preparation remains the 815 input;
this chain does not extract Source or rerun its lowering/package stages.

821 completes all three real Native-fa4 guest controls at 06:37:42 UTC.
The instruction-preservation control takes seven seconds: ordinary BPF
optimizes 40 submitted bytes to 16, while both compiled-component arms
retain all 40 original bytes. The ordinary-helper negative arm reaches
R12 !read_ok and rejects with EACCES, confirming the proof-only contract
has not changed that ordinary helper's clobbers. All 39 driver checks pass.
The flags controls finish in six seconds with the expected six verified
and five rejected; per-CPU RMW controls finish in nine seconds with six
verified and four rejected. These are scoped controls, not whole-definition
or whole-configuration counts. The 190-definition comparison 820 is still
running; its active-load serial records are retained and no final result
or repair increment is inferred from partial progress.

### Census scheduling budget and durable batch rows

The maintainer's November 16 07:39 task prioritizes a complete, affordable
census on one unchanged Native base. Native remains fa4c32bac for this work.
Future KOPS Native rebuilds are queued after VERIFIED's census job. The six
measurement definitions are unchanged.

The shared offline loader now measures each verify-only object's own CPU
usage, excluding time waiting for another load's verifier lock. Crossing the
stated budget stops that worker, records budget_exceeded without a verified
or rejected verdict, and continues the plan without retrying that budgeted
load. Ordinary image-path loading and the kernel verifier are unchanged.
The census parent atomically checkpoints actual entry rows and progress as
each batch finishes; an interrupted first batch does not publish a final
measurement receipt. Completed batch receipts include the kernel-image path,
mtime and size, without custom digests; superseded guest rows stay preserved
and are not reused for a new guest identity.

822 passed the interruption/persistence control but exposed an outdated
five-entry fixture list after adding the sixth budget sample; 823 never
started because that dependency failed. c8f833a513 fixes the fixture and keeps
superseded rows separate. 824 passes both existing focused test nodes in
13 seconds, including the real fork/reaper's two simultaneous CPU-budget
stops followed by successful queue-tail loads. These are host diagnostics.

825 is the real 4 GiB, default-load-concurrency control on batch-011's retained
64-entry throughput plan, using the current prepared objects and Native fa4.
In 131 seconds it returns all 64 rows: 45 verified, 17 rejected, two worker-loss
rows. Every one of the reference's 32 accepted entries remains accepted.
Four OOM kills occur before the 60-CPU-second budget; the original summary's
8 oom_events counted both the invocation and kill markers, and stays retained
as generated. The reporter now counts each pair once. This control fails the
no-OOM condition, so the 6 GiB/four-load census defaults remain unchanged.
Its slowest accepted load takes 0.015887 wall seconds. The next control keeps
this exact Native/input/concurrency setup, uses a one-CPU-second budget, and
requires all 45 currently accepted entries to remain accepted. No definition
or verifier limit changes between these controls.

827 passes the stronger same-Native comparison at fa4c32bac: the exact same
64-entry plan at 4 GiB/default load concurrency and one CPU second per load
returns 45 verified, 16 rejected, three budget_exceeded, zero missing rows
and zero OOM events. All 45 admissions from 825 remain accepted. The control
subprocess takes 12.5899 seconds, including guest transport and collection;
825 took 130.9932 seconds on the same base. These are scoped control wall
times, not isolated kernel performance or configuration benchmark results.
The three over-budget definitions carry explicit non-verdict rows rather
than rejection or admission labels. Generated completeness receipts for both
trials are published, with every failed raw attempt retained.

These validate only the short control's 4,096 MiB, automatic load concurrency
and one-CPU-second parameters. ec5ed89a1b also applied them as census defaults;
VERIFIED's later full-corpus timing evidence corrects that generalization:
the retained timing-file join places one accepted load at 22.02 wall seconds.
This is not an isolated CPU sample. The 64-entry control does not cover that
tail or justify a one-CPU-second full-census limit. Full censuses therefore use
6,144 MiB, four loads and 60 CPU seconds; short controls independently use
4,096 MiB, automatic concurrency and one CPU second, always stated explicitly.
The general CLI/transport/driver fallback is 60 seconds. Measurements' six
definitions remain unchanged. VERIFIED owns one package and unchanged Native
fa4 throughout its full census; every future KOPS Native rebuild depends on
that census job. KOPS performs no Native/prepared write. Earlier requests to
change 826 to the short-control parameters are withdrawn.

828 confirms the final one-CPU-second default forwarding and both existing
focused test nodes: two pass in 30.43 seconds. No further guest replay is
needed after the validated 827 control, since these defaults match its
explicit parameters. The implementation, default change and generated real
control receipts are committed and pushed; VERIFIED receives the exact
parameters and the request to refresh 826's already-parsed census command.
This completes the census-speed handoff. The official isolation count still
waits for VERIFIED's single matched full census, and KOPS schedules every
future Native rebuild after that census job.

829 passes the two focused host controls in 27.95 seconds after separating
full-census and short-control defaults. The 22-second accepted tail reported
by VERIFIED determines the full-census budget; no new guest run is needed to
repeat the already checked 64-entry short-control result.

Proof work now uses only the external kprog tool source/build, leaving the
owner's Native and prepared corpus untouched. The next generic entry lemma
uses the existing EntryEnvironment.Value, Frame and X86Entry relation to bind
every GPR to the same native source-state witness, including stack-register
aliases, code position, numeric argument and saved return word. It extends
the earlier word-coverage algebra without manufacturing a context capability
or assuming arbitrary independently chosen aliases describe a coherent entry.
The actual entry/frame certificate, memory authority, helper-event projection
and concrete generated BPF correspondence remain separate obligations. This
static model work cannot add a whole-definition or configuration admission.

830 checks the complete updated NativeLinkRelocation module successfully.
The dependency report has 49 modules: 48 retained and one checked in 208.989
seconds; sampled tree PSS peaks at 1,094,611,968 bytes within its 4 GiB queue
budget. Source is the pinned external kprog commit plus the ten recorded
patches, with Lean 4.19.0. No Native image or prepared definition is written
or loaded; the repository kernel checkout remains fa4c32bac.

| New universal model law | Checked scope |
| --- | --- |
| materializes_source | Every GPR is reconstructed from fresh scalar-word choices, with SP materialized through the stated real stack-base witness |
| all_gprs_from_one_entry | One native entry state supplies all GPR values together with code position, actual saved return word and numeric argument, including argument/SP aliases |
| aliases_share_value | Equal source register values remain equal after materialization; independent choice variables need not imply inconsistent aliases |

All three new theorems print exactly propext and Quot.sound as their axioms,
with no admitted proof. The full axiom log and module/input tables are
published. The C entry macro's RSP read uses its separate numeric stack base;
the other GPR inputs remain unknown scalars. The theorem does not certify
this concrete C/BPF implementation, prove a supplied native ABI/frame
witness, create pointer permissions, erase helper effects, or establish
concrete PRNG surjectivity. Those limits remain open, as do the Linux WARN
callback and mutable-object obligations. All prior per-definition semantic
labels remain trusted and no whole-definition count is increased.

VERIFIED's subsequent timing-file clarification states 22.02 wall seconds,
not a direct per-load CPU sample, for its slow accepted entry. The runtime
comment and budget rationale now use that precise unit. The full-census
60-CPU-second limit is conservative; the small control provides no evidence
that a one-CPU-second limit covers the entire accepted distribution.

## Source-declared invocation register contracts, 2026-11-16

USECASE's shared compiler now consumes function BTF declarations named
`bpf_kop_preserved_regs`, retaining operation names across numeric rebinding.
The remaining question is which production descriptor classes can supply
those declarations from their static native/proof invocation contract.
Kernel a7f4337b7 annotates existing declarations and family macros; it changes
no native emission, proof instruction, verifier rule or runtime instruction.
The compiler consumes this source metadata before compilation. A verifier
result never supplies the metadata or rewrites an emitted definition.

| Invocation class | Declared preserved registers among r1–r5 | Explicit scratch excluded |
| --- | --- | --- |
| Current-task and ordinary/per-CPU loads | r1, r2, r3, r4, r5 | result r0 |
| Per-CPU immediate/register stores | r1, r2, r3, r4, r5 | result r0; register stores also write r6 |
| Per-CPU arithmetic and XADD | r1, r2, r4, r5 | r0, r3, r6 |
| Per-CPU CMPXCHG | r1, r2 | r0, r3, r4, r5, r6, r7 |
| TZCNT | r1, r4, r5 | r0 plus the proof's r2/r3 |

The declarations deliberately describe the complete invocation, including
explicit proof scratch writes, rather than copying the proof helper's larger
preservation mask. Family macros cover their existing widths and area forms
without a new operation list. This source step does not establish new
instruction equivalence, grant memory authority or raise a verified count.

The focused confirmation compiles the existing eight kernel object targets
in the one shared build; it neither links nor replaces Native, prepared
objects or the image. VERIFIED retains Native fa4c32bac throughout its census.
The metadata reaches a running kernel only in a subsequent Native build,
queued after that census, followed by the existing compiler/guest controls.
Object compilation is a diagnostic, not an execution result.

831 succeeds at 10:50:38 UTC on parent 9d9aa281b2 and kernel source
a7f4337b7. All eight existing targets finish in 49 seconds with 16 make
workers; sampled process-tree PSS peaks at 390,019,072 bytes within 4 GiB.
The retained log includes 166 unused-function warnings in koperation.c;
compilation returns zero. Native fa4 and prepared inputs remain untouched.
The generated receipt and queue memory record are published with the result.

The objects are LLVM bitcode, so a DWARF-only inspection cannot consume
koperation.o. That diagnostic failure is retained under the same raw step
directory. LLVM's bitcode reader instead shows the declared BTF annotation
values in all five changed translation units; that small generated evidence
is published too. Final linked BTF and production compilation against it
remain for the post-census rebuild and existing guest control. No new guest
was booted for 831, and no per-definition label changes.

VERIFIED's newer retained-data join reports five accepted loads above one
wall second and a maximum of 29.95 wall seconds. The earlier 22.02-second
entry remains a real example, rather than the current maximum or an isolated
CPU sample. The full-census 60-CPU-second budget stays unchanged.

## Durable focused whole-definition loads, 2026-11-16

Job 820 selected the complete 190-definition baseline cohort on Native fa4,
but a single busy guest exceeded its outer timeout before collection. The
question is whether focused instruction-family loads can reuse the same
bounded batches and durable progress that now protect full censuses.

The existing assembly_group selector now sends every fresh family through
the existing census_export runner. This removes its separate single-guest
native-family branch. Selection still intersects actual instruction records
with the requested baseline, including earlier accepted entries; compilation,
input bindings and verdict definitions are unchanged. Batch sizing, per-load
CPU budget and guest timeout are explicit options recorded in cohort.json.
The shared runner controls concurrent guests from available memory and the
job's budget, records the base image, and saves each finished batch before
the complete join. A fresh run uses 60 CPU seconds per load by default.

Collection-only mode reads both legacy single-batch data and the active
batch list from a newer run without launching guests. Such a collection
describes its retained data, not a newly measured kernel. The existing census
resume test is extended within the same test node to exercise focused
delegation, accepted baseline members, explicit budgets, multiple batches,
and both collection formats. Focused host confirmation follows this commit;
current fa4 inputs remain with VERIFIED until its census finishes. The six
measurement definitions and trusted semantic labels remain unchanged.

834 passes both existing focused nodes in 12.22 seconds on adfafd6f64;
sampled tree PSS is 942,986,240 bytes within 4 GiB. The test exercises the
actual common runner with mocked transports: four baseline definitions
remain selected and are loaded in separate batches, while the extra record
outside the baseline stays outside the cohort. Collection of both current
and legacy saved data starts no guest. These are host diagnostics; a real
cohort load remains pending stable prepared inputs after census 832.

833 failed before pytest because its system Python lacks pytest; no test or
guest started. Its raw failure remains, and 834 uses the existing full-test
virtual environment. No code change was needed for that invocation repair.
VERIFIED has accounted for the old orphan and confirmed 832 as the sole
writer. It rebuilds Native in place from a7f4337b7 before its package/census;
new results must therefore name a7, rather than the earlier fa4 base. KOPS
keeps the kernel pin fixed throughout 832, with later Native work after it.

The next static entry obligation extends the existing scalar entry relation
through generated register writes. It materializes a register's actual
numeric value before the existing width/slice writer, then converts SP back
to its offset from the certified stack base. The law covers all scalar
widths, high-byte slices and all registers from one coherent relation. It
reuses EntryEnvironment and X86Scalar rather than adding another register
or memory semantics. The tracked eleventh formal patch changes only the
external existing NativeLinkRelocation module. Actual source ABI/frame
witnesses, private-stack release, helper effects and C/BPF correspondence
remain open. Its queued formal check follows this source commit; no Native
or prepared input is written and no definition is relabelled.

835 reaches the new numeric-value and width-write laws, but the complete
module fails because a continued lambda in the final state-update expression
needs parentheses under Lean's layout rules. Its error recovery prints a
sorryAx for the unfinished third theorem; this is a failed check, not an
admitted proof or a verified result. The ordered follow-up patch fixes that
syntax, preserving the original failed log and all earlier model evidence.
A complete fresh module check follows the corrective commit.

836 checks the complete corrected NativeLinkRelocation module successfully
at 11:19:19 UTC. Its dependency table has 50 modules: 49 retained and one
checked in 86.549 seconds. Sampled tree PSS peaks at 1,132,296,192 bytes
within the 4 GiB queue budget. The pinned kprog source plus twelve recorded
patches and Lean 4.19.0 are the setup; compiled kernel definitions, Native,
prepared inputs and the image remain untouched by this static job.

| New universal law | Result and scope |
| --- | --- |
| numeric_value_materializes | SP's converted offset materializes to the requested numeric word for every base and register |
| register_write_materializes | The existing generated width/slice writer agrees with canonical x86 scalar writes after materialization |
| register_write_preserves_relation | A coherent relation for all GPRs survives every such write, including partial SP writes and 32-bit zero extension |

The first theorem prints propext. The other two print propext,
Classical.choice, Lean.ofReduceBool and Quot.sound, inheriting the existing
generated scalar-refinement proof's trusted reduction. The full log is
published; the corrected module has no unfinished-proof axiom. The failed
835 log remains separately published with its error recovery intact.

This settles the numeric register transfer in the stated entry relation.
It still does not supply the real ABI/frame witness, prove concrete helper
choices, erase private-stack-release effects, grant object authority or
certify the generated C/BPF implementation. Those obligations continue;
all semantic per-definition labels stay trusted. A new whole-cohort guest
load is unnecessary while the owner's matched census 832 is pending.

## C adapter and processor register writes, 2026-11-16

The numeric-frame laws checked by 836 use kprog's generated width writer.
The next question is whether the actual surrounding C adapter, including SP
materialization and re-encoding, produces the same observations as hardware.
The existing operation observer now generates register MOV forms across all
scalar widths and GPRs, both same-register and distinct-register inputs,
plus the encodable legacy high-byte and mixed-workstream cases. It calls the pinned
C read/write macros directly. Native observations retain all GPRs, flags,
modeled XMM0 and the observer's separate caller stack. SP uses the native
wrapper's actual base; the wrapper restores the host stack before C resumes.

The control splits forms between four independent guest processes so each
owns its native stack marker and GS state. This extends the same observer
and persistent build, with no new pipeline or copied tool/kernel sources.
It writes no Native/prepared input and uses the sole a7 Native image already
updated by 832. Commit first, then a dry-run and the focused KVM control.
It remains a bounded comparison, not a source ABI, private-stack release,
helper-effect, object-permission or whole-definition certificate. The six
measurement definitions and existing semantic labels are unchanged.

The older full NumericAddress/ControlABI checks failed with a 4 GiB virtual
address limit despite less than 1 GiB RSS; their traces show a rejected 1 GiB
allocation followed by a thread-stack allocation failure. Lean thread-count
and allocator trials did not fix it. A materially different 12 GiB check can
reuse the existing call-model target after 832 releases memory. Current
available memory around 15 GiB would admit only about 3 GiB after the queue's
12 GiB reserve, so an immediate nominal 12 GiB submission would repeat the
old restriction. No memory limit or reserve is relaxed; the planned check
uses the existing dependency queue and the one persistent formal build.

837 succeeds at 11:46:08 UTC on Native a7f4337b7: the real 2 GiB, four-CPU
guest runs four independent observer processes. All 144 generated forms,
covering 4,608 input/GS combinations, agree with the pinned C adapter.
There are zero mismatches. The entire build/guest/transport step takes
17 seconds, not an isolated instruction timing. Sampled tree PSS peaks at
442,086,400 bytes within the admitted 4 GiB budget. The four generated CSV
parts, byte/operand metadata and compact receipt are published unchanged.

| Control | Result |
| --- | --- |
| Scalar widths | 8, 16, 32 and 64 bits, every GPR |
| Alias cases | Same-register and distinct-register sources |
| Byte lanes | Legal legacy high-byte, high/high and high/low aliases |
| Observed frame | All GPRs, flags, modeled XMM0, separate caller stack |
| Parallel execution | Four processes; independent native stack/GS state |
| Comparisons | 4,608 agree; zero mismatches |

This bounded execution complements the checked numeric laws and exercises
real SP conversion in the C macro. It does not certify an arbitrary native
entry, the simulator's private stack-release effects, object permissions or
whole definitions. Existing trusted labels remain unchanged.

838 is queued after 832 for the existing call-model target, with two Lean
threads per module, a parallel import pool and a declared 12 GiB budget.
Both dry-runs passed. Its inputs are commit 6dc078d8b0 and the current twelve
tracked source patches. The post-census dependency lets the job obtain a
different virtual-address budget from the earlier admitted 4 GiB failures;
the actual admission record must still be checked when it starts. It writes
only the one shared external-tool formal build, with no Native/package
change. A full model certificate remains unclaimed until that check ends.

## Queue recovery and actual model memory admission, 2026-11-16

The Workspace restarted at 12:00:37 and 16:37:58, interrupting 832 during
packaging. VERIFIED recovered the daemon and resumed the sole package/census
writer as 839 on the same Native a7 base. The old 838 formal task remains
stashed behind killed 832 and has no worker, memory-admission or result
record; it did not check a module. Its request and queued history stay.

839's actual hard budget is 15 GiB, although it requested 20 GiB. At 17:00,
26 GiB is available. A separate 12 GiB formal check therefore fits beside
that actual bound on the 31 GiB host. The earlier serialization plan used
the requested 20 GiB rather than this actual admission. KOPS will resubmit
the existing model target independently, keeping both hard limits and the
queue's reserve unchanged. This is the first actual larger-budget check,
not a repeat of the old admitted 4 GiB failure. It writes only the shared
external formal build, with no Native/prepared access or competing producer.
The start receipt must confirm that the full new budget was admitted.

The existing production-BTF binding KVM target can run after 839 releases
its shared compiler/input producer. It reuses the current compiler and the
existing test node. Its synthetic mixed-argument fixture and exercised
TZCNT root remain explicit limits; it is not a full descriptor-semantics
certificate. Both jobs use the current committed code and existing build
paths. The six measurement definitions and per-definition labels stay as
before until actual verdicts arrive.

VERIFIED also attributes the old census's 3,163 ENOENT loads to concurrent
packaging writes. Those entries remain infrastructure outcomes, not verifier
refusals or a claimed source-semantics limitation. The sole 839 writer gives
those prepared definitions a fresh verdict; KOPS does not repeat its census.

840 actually receives all 12 GiB, then fails in NumericAddress with the same
thread-creation exception after 18.514 seconds in that module. The graph
records 155 retained modules, one checked, one failed and five dependent
modules untested. Sampled tree PSS is 997,001,216 bytes and its aggregate
budget is not exceeded. Thus the earlier nominal-versus-admitted-budget
explanation alone is insufficient. The host's task limit is 38,466 with
about 261 active tasks; this is not evidence of task-count exhaustion.

The next diagnostic traces the failing module at the same actual 12 GiB
limit and two Lean threads. The existing trace target now forwards the
thread option and can select the specific formal module; it does not
change a proof or add another checker. Only mmap/mprotect/clone/clone3 are
traced. This separates failed virtual allocations from thread-stack/runtime
behavior without printing process environments or blindly raising limits.
All 840 outcomes and the failure log are retained and published. No complete
NumericAddress/ControlABI certificate or normal-verifier verdict follows.

841 is queued after 839 for the existing production-base binding test,
with driver reuse and an 8 GiB limit. No additional test node was added;
the test's synthetic-contract scope remains as described above.

842's focused trace actually receives 12 GiB and reproduces the failure.
It records 179 successful clone/clone3 returns and 135 mappings sized for
8 MiB thread stacks, despite `-j 2`. The terminal failure is an 8,392,704-byte
MAP_STACK allocation returning ENOMEM; RSS/PSS stays below 1 GiB. Full raw
trace: raw/kops-ud2-model-numeric-budget12-allocation-trace-20261116/threads.log.
This is virtual-address/thread expansion, not an instruction-semantics
rejection. The trace includes transient mappings, so their sizes are not
summed as a peak address-space measurement.

Lean 4.19's shipped CoreM/AddDecl/MutualDef sources expose Elab.async, which
controls asynchronous declaration checks separately from the module pool.
The existing runner now exposes that official scheduling option and records
it in plan.json. The next check uses Elab.async=false while retaining two
Lean threads, the parallel import pool and exactly the same 12 GiB cap.
Statements, proof tactics and trust level are unchanged. This specifically
tests the observed thread expansion rather than increasing memory again.
The existing asynchronous behavior remains the default for other calls.

843 completes the same two requested model targets successfully. Its 162-module
graph retains 156 already checked modules and checks six: NumericAddress
(56.765 s), X86CallMemHandler (5.632 s), X86HelperDispatch (4.946 s), HelperABI
(0.935 s), ControlABI (13.486 s), and ControlABIComposition (1.343 s). The
whole step takes 84 s, with sampled PSS 871,166,976 bytes under the actually
admitted 12 GiB. There is no aggregate budget excess. This isolates the
asynchronous declaration expansion as the effective cause of the previous
resource failure; changing the official scheduling option fixes it without
changing theorem statements, tactics, trust settings or the module pool.

| Check | Result | Scope |
| --- | --- | --- |
| NumericAddress and dependent control/helper modules | Passed | Universal model theorems under their stated premises |
| NativeLinkRelocationTable and remaining graph | Retained checked outputs | Same pinned source, tracked patches and shared formal build |
| Concrete compiled definition binding and full ABI/frame correspondence | Open | No new whole-definition verified label |

The generated module table, execution plan, receipt, memory record and complete
axiom output for the six newly checked modules are committed alongside this
report. Reported dependencies include propext, Classical.choice,
Lean.ofReduceBool and Quot.sound; the log contains no sorryAx. The successful
tail-transfer and returning-helper composition theorems still require the
concrete entry, retained object, memory authority and event correspondences
that their statements accept as premises. This is a completed model-checking
step, with no guest boot, no new normal-verifier admission and no change to
the six measurement definitions. Failed 840/842 evidence stays separate.

### Production-base binding control after the package failure

839 ends before a census guest starts: packaging's object-arguments stage
loads the canonical types.so, which reports unknown pass name
`ebpfos-btf-native-object-descriptions`. The source registers that pass,
while the shared plugin is dated November 15 00:40. This is a stale tool
artifact, with no aggregate budget excess (2,944,713,728 bytes sampled PSS
under the actual 15 GiB). VERIFIED receives the exact stage/source diagnosis
and retains ownership of shared tool refresh and packaging.

841 is dependency-failed without a worker or memory record, so it executes
no test or guest. The next binding job uses the same existing test, reused
exporter, unchanged Native a7 and linked BTF from 11:09, with no package or
Native prerequisite. Its dry-run schedules only that test. The fixture's
synthetic-contract scope remains unchanged; the six measurement definitions
and whole-definition verdict labels remain unchanged.

844 boots the retained a7 guest successfully and captures its actual BTF.
It then fails the existing negative emission control: the installed old
bpf-codegen removes declared-body.o when an unsupported i256 result is
submitted. The current source already uses a pending file and atomic rename;
the installed binary's November 15 10:17 timestamp predates that repair.
No bound function executes. The test fails in 24.91 s with 530,012,160 bytes
peak sampled PSS under the actual 8 GiB. The assertion stays intact; the
diagnosis is handed to VERIFIED for shared tool refresh. The complete error
and memory records are committed, and all remaining raw files stay.

The maintainer's 17:37 direction prioritizes the existing concrete 190-UD2
cohort next. 845 selects that same baseline cohort, including all previously
accepted members, with 190 selected and 190 prepared entries. It uses the
existing batched census path, a 32-unit-number range per batch, 6144 MiB guests,
four requested loaders, 60 CPU seconds per load and 1200 s per guest, on
fixed Native a7. Prepared-input writers follow this focused load; it does
not reprepare, change the compiler, build a Native or build an image. This
checks retained compiled definitions under the new verification base; it
cannot measure code-generation gains from newly declared register tags.
The common census preserves original unit numbers for stable incremental
batches. This sparse cohort therefore creates 162 batches, rather than six
consecutive groups, with two guests running concurrently under its admitted
15 GiB job limit. The initial scheduling note's six-batch prediction is
withdrawn; no batch result is dropped or rerun to change that grouping.

845 completes all 162 planned batches and all 190 definition loads in 613 s.
The common census receipt records normal BPF_PROG_LOAD with the kernel JIT,
without a trusted retry or workload boot. The actual Native image remains
a7f4337b7, path inputs/native.bzImage, mtime_ns 1794827390688801702,
size 5,014,528 bytes. The admitted job limit is 15 GiB; peak sampled PSS is
990,492,672 bytes with no aggregate budget excess.

| Same 190-definition cohort | Native 128 baseline | Native a7, job 845 |
| --- | ---: | ---: |
| Verified | 26 | 64 |
| Rejected | 164 | 124 |
| Budget exceeded, without a verdict | 0 | 2 |
| Prior verified definitions lost | — | 0 |

Thirty-eight rejected definitions now verify, and all 26 baseline admissions
remain verified. The two budget outcomes remain separate from both verdicts.
The remaining rejected classes are pointer_provenance 57, other 20,
offset_bounds 17, register_initialization 14, memory_bounds 9,
memory_alignment 4, ownership 2 and program_context 1. Thirteen definitions
still terminate at R12 !read_ok; this is the next register-class diagnosis,
alongside the larger pointer class. These are observations of the whole
compiled definitions under a7, not a causal attribution to every individual
intervening descriptor change or to new compiler optimization.

The unchanged generated per-definition entries, baseline comparison, cohort,
census receipt and memory record are committed with this report. VERIFIED
receives them for the common measurement publication. The full configuration
still awaits its own completed census; the six definitions are unchanged.
Kprog instruction-semantic labels remain trusted pending concrete binding,
entry/frame, memory authority and event-correspondence proofs. The normal
64/190 admission result does not promote those separate proof obligations.

### Remaining frame/MSR proof-call preservation class

The completed 845 diagnostics expose the next instance of the same generic
proof-call contract gap. Frame-address and safe/unchecked MSR descriptors
live outside the fixed typed-opcode macro updated in fa4. Their temporary
proof services therefore still clear ARG6, although the native recipes
preserve its physical R9. The frame-address family reads RBP into RAX;
the MSR recipes use RAX/RCX/RDX/R8 and their declared pointers/stack only.
The existing MSR exception handler changes RAX/RDX or its encoded R8 error
register and retains R9. Ordinary helper/kfunc calls keep their ABI effects.

Kernel 373abf49b extends the existing source-declared
proof_helper_preserve_mask to both frame-address operations and all four
safe/unchecked RDMSR/WRMSR variants. It changes no native bytes, proof
instructions, generated program bytes, verifier rules or runtime checks.
The width-eight coerce return and compiled-instruction preservation remain
intact. The incoming alignment change 50f724726 is retained beneath it;
the current census 846 keeps its already built a7 image unchanged.

The source is committed before object and KVM checks. All object writes,
the sole Native refresh and focused loads follow 846. Focused comparisons
will use 845's actually remaining register class, rather than repeat the
entire 190-definition set. An ordinary-helper rejection control remains
necessary to distinguish this descriptor-only contract from an ABI change.
No recovery count is claimed for this new source until those loads finish.

### Full historical register-initialization cohort on the current base

The maintainer's 18:40 request selects all 1,770 definitions classified
register_initialization by the completed November 15 census, across every
instruction family. Of those historical refusals, 1,668 named R12 and the
other 102 named other registers. This is a historical cohort identity;
the new run counts each actual outcome on Native a7 rather than extrapolate
the 190-definition UD2 result. 847 never started after 846 failed, so its
frame/MSR source repair has not reached the running base.

The existing focused control now accepts a baseline error-class selector.
It delegates to the same normal-load census batch runner. Current packaging
maps 1,752 definitions and retains their object files; 18 historical names
are absent from its manifest. The full 1,770-row comparison retains those
18 as unmapped, without an attempted-load or verifier verdict. A separate
unmapped-definitions.csv records them and cohort.json records both sizes.
This repairs incomplete reporting of a historical cohort, without changing
the six measurement definitions or introducing another loader.

The existing checkpoint test also covers cross-family selection and an
unmapped baseline definition. No new host test node is added. The current
base and prepared inputs stay fixed for this run; all subsequent Native and
preparation writes follow it. Counts and the next fix will be recorded after
the actual completed result, with budget/infrastructure outcomes separate.

848 passes the two existing host controls, then loads the 1,752 current
manifest members on the retained a7 image. Independent inspection recovers
the exact original batch plans for all 18 absent names: their object and
frame files still exist, and each original ELF root symbol remains present.
The focused runner now supports a retained-missing-only supplement. It reads
those saved plans and rebases their existing pool sidecars through the same
pool_labels helper; it never guesses a renamed function or recompiles a
retired source. This allows the original 1,770-member cohort to be completed
without repeating the 1,752 current members. The existing checkpoint test
covers that supplement as well.

The current run also reproduces the missing-tail infrastructure failure.
After stopping all budget-exceeded workers, export_parallel abandoned the
pending tail if reap notifications took more than five seconds. Verifier
cleanup can outlive that delay; the kernel already checks signal_pending
inside its verification loop. The runner now keeps polling for those reaps
under the existing outer guest timeout, then reuses the slots normally.
The existing real-fork control hides reap notifications for eight seconds
after simultaneous budget stops and requires both tail loads to finish.
This relaxes a scheduler timeout; kernel limits, verifier rules, ordinary
programs and the six measurement definitions are unchanged. Already
completed verdicts remain evidence; only never-attempted loads need recovery.

849 checks that repair and the historical-plan supplement successfully:
both existing host nodes pass in 38.97 s, with 953,473,024 bytes sampled PSS
under the admitted 4 GiB. It includes actual forked workers and delayed reap
notifications, plus the existing mocked guest-transport checkpoint controls.
This is host scheduler/planner evidence, with no new KVM admission count.
The common focused target now depends on its existing driver build rule, so
the next load installs the fixed driver incrementally. Installation waits
for 848 to finish; its already running guests keep their current inputs.
The retained-18 dry-run schedules that driver refresh and the same loader,
with no Native or prepared-corpus rebuild. Later retries select only the
recorded never-attempted loads, and their completed same-base rows join the
earlier outcomes in the historical cohort report.

848 ends with all 1,752 planned rows retained, but 552 incomplete loads
(551 never attempted and one unterminated diagnostic). Its attempted rows
record 423 verified, 743 rejected and 34 budget outcomes; 110 terminate at
R12 !read_ok. This is a confirmed partial R12 count, not the complete
1,770-member result. Generated entries and memory evidence are published
without converting uncertain rows into either verdict.

850 installs the fixed driver and completes the 18 exact retained inputs
in 36 s: one verified, 16 rejected, one incomplete, and no observed R12
refusal. There is no remaining unmapped definition. 851 then retries only
848's 552 incomplete definitions on the same a7 image. Previously completed
verdicts and budgets stay untouched. The existing focused collector now joins
these saved same-base rows by exact definition identity through the common
census summarizer, so the final 1,770-row table needs no additional load.

The attempted R12 rows expose a second path around the descriptor contract.
Registered typed proof services can enter check_native_prototype_call, whose
shared clear_caller_saved_regs ignored kop_helper_preserve_mask even though
the regular kfunc path already honored it. Thus RDTSC and control-register
descriptors that already declare ARG6 preservation can still lose R12.
Kernel 39f235844 makes that existing clearing helper honor the same temporary
mask, while ordinary calls retain a zero mask and their full clobbers. It
also declares ARG6 preservation on all widths of the fault-load, MOVZX,
fault-store and bounded-buffer families: their emitted recipes and exception
fixups retain physical R9. The earlier frame/MSR descriptors remain included.
No native/proof instruction bytes, compiled definitions, ordinary ABI or
runtime checks change; coerce>=8 and compiled-instruction preservation stay
intact. Source is pushed before the parent pin. KVM proof and the sole next
Native refresh wait for completion of the current-base 1,770-member report.

851 completes all 552 targeted loads in 881 s: 200 verified, 334 rejected,
17 budget outcomes and one incomplete diagnostic. No definition is left
never attempted. Together with 848's completed outcomes and 850's 18 exact
retained inputs, the common collector records all 1,770 unique definitions.

| Current Native a7, same historical 1,770-member class | Definitions |
| --- | ---: |
| Verified | 624 |
| Rejected | 1,093 |
| Of those rejected, terminating R12 !read_ok | 145 |
| Other terminating register-initialization diagnostics | 111 |
| CPU budget exceeded, without a verdict | 51 |
| Incomplete verifier diagnostic, without a verdict | 2 |
| Never attempted or absent from the combined cohort | 0 |

The remaining 145 is an observed first-refusal count. The 53 uncertain loads
do not establish absence of a latent R12 failure, and other earlier refusal
classes do not prove later instructions. Historical R12 diagnostics numbered
1,668; that difference is not a claim that every shifted diagnostic verified.
The 624 admissions are normal kernel/JIT outcomes, not completed kprog
instruction-correspondence proofs. All semantic trust labels keep their
existing scope. This is a finished historical-class report, not a new full
configuration result or a change to the six measurement definitions.

856 publishes the generated 1,770-row entries and baseline comparison,
common census receipt and cohort metadata. It only collects completed
same-base observations; no guest is rerun. Collection settings explicitly
record the actual 6144 MiB/four requested loaders/60 CPU-second budget used
by the three source parts. 855's first collection used the collector's
default settings in that metadata; 856 corrects those descriptive fields
without changing any verdict or rerunning a guest. Native remains
a7f4337b7, image mtime_ns 1794851442859442771, size 5,014,528 bytes.

852 passes the two existing host controls for collection and retained-root
handling. The existing instruction-preservation KVM controller now also
loads an ordinary Native call, without a KOperation marker or descriptor
mask, and requires the same R12 rejection as an ordinary helper. 853 fails
that fixture's initial BTF lookup because ktime_get_ns is inlined in this
isolation image. Using native_sched_clock, confirmed in the actual ELF/BTF,
854 passes both negative arms and all compiled-instruction controls on a7.
The Native prototype-path diagnostic is checked, rather than assuming the
ordinary kfunc path. This adds no host test node or runtime image check.
The new kernel repair remains committed source pending its next-base tests.

857 completes every queued step on the single updated Native 39f235844.
The remaining-R12 cohort has all 145 loads recorded in 806 s: 112 verified,
18 rejected and 15 budget outcomes, with one terminating R12 !read_ok.
There are no incomplete or never-attempted rows. The image's mtime_ns is
1794861164461525654 and size is 5,018,624 bytes. Peak sampled job PSS is
6,775,260,160 bytes under the admitted 15 GiB; no aggregate excess occurs.

| 857 check | Result |
| --- | --- |
| Changed kernel objects | Passed, 10 s |
| Sole Native update | Passed, 438 s |
| Shared tools and target bindings | Passed, 39 s and 522 s |
| Ordinary helper and Native ARG6 clobbers; compiled instruction retention | Passed |
| Existing MSR and fault read/write controls | Passed |
| Same 145 former R12 refusals | 112 verified, 18 rejected, 15 budget; one R12 remains |
| Production binding regression | Passed; existing synthetic-contract execution fixture |

The generated per-definition entries/comparison, common census receipt,
memory and step records, positive/negative control receipts and instruction
preservation checks are committed. This is a scoped result on the new base,
not a fresh whole-1,770 or whole-configuration count. The shared compiler and
binding refresh are part of its setup; the result is not an isolated timing
or single-commit attribution. Semantic trust labels and the six definitions
remain unchanged.

The one R12 first-refusal is at function entry, before a call: original source
has five arguments, while LLVM argument promotion materializes six physical
arguments. The existing debug projector declines the promoted pointer, even
though its actual SSA argument has an entry-block whole-value local debug
binding; extraction also removed the original private debug linkage. This
leaves a stale five-argument BTF prototype and R12 unreadable at instruction
zero. The next change targets the existing generic parameter-description
writer, retaining logical source ABI and source roles; it will not initialize
an extra kernel register without a real physical parameter.

### 2026-11-16: residual promoted-entry metadata, job 858

Question: does projecting IPO's actual physical arguments from existing whole
source debug values resolve the entry-time R12 failure without changing the
compiled instructions or inventing an input contract?

Setup: source 1a1ccc76ad, existing shared census-unit and prepared-object tree,
Native kernel 39f235844 (image mtime_ns 1794861164461525654, size 5,018,624),
6,144 MiB guest, four requested loads, 60 CPU-second load budget. Selection is
the register-initialization/R12 diagnostic class from 857; it contains one row.
The original five-argument source signature stays in source.value-abi; the
six physical inputs use the existing whole formal debug values, an initial
local pointer's exact pointee description, and raw integer field bits.

| Step | Result | Seconds |
| --- | --- | ---: |
| Shared tool refresh | pass | 30 |
| Existing packaging host node | 1 passed, including LLVM instruction comparison | 161 |
| Focused reprepare and normal KVM load | 1 verified, 0 rejected/budget/incomplete | 105 |

The normal BPF_PROG_LOAD/JIT verdict becomes verified. All 145 previous R12
rows have now been observed on this same Native: 857 provided 112 verified,
18 rejected and 15 budget results; 858 replaces its one remaining R12
rejection with a verified row. Their common-collector table follows separately.
The 15 budget results and other earlier diagnostics retain uncertainty about
latent R12 failures. This is not a new 1,770-definition or whole-configuration
count. It does not supply concrete kprog instruction/entry/frame/object/event
correspondence, and semantic definition labels remain trusted. There is no
trusted retry, AOT image build, workload boot or change to the measurement
number definitions. Peak sampled process-tree PSS is 1,815,910,400 bytes within
the actual 12 GiB job budget. All raw outputs remain under the shared tree.

860's existing common collector completes in one second, joining the 857
and 858 diagnostics by exact definition identity, without another guest.
The complete **145-definition** table on Native39f is **113 verified,
17 rejected, 15 budget exceeded, 0 incomplete/unmapped**. It contains zero
terminating R12 diagnostics; one other register diagnostic is an R0 read.
The 17 refusals comprise five pointer-provenance, four memory-bounds, six
other, one offset-bounds and one register-initialization result. This table
uses 857's already completed normal verdicts and replaces only the one row
loaded after the metadata fix. Budget and earlier-refusal uncertainty remains.

A followup separates entry-local pointer candidates from formal debug
observations, so differing local alias descriptions cannot inhibit an
existing valid formal's projection. Existing formal types and annotations
remain authoritative in either record order. Source a63d40fc7e adds both
orders and LLVM instruction comparisons to the same existing packaging test
node. 860's host portion is pending at this publication; the joined table
above records the completed collection step, not its eventual host verdict.

860 completes successfully at 21:21:52 UTC. Its source a63d40fc7e refreshes
shared tools in 30 seconds and passes the existing packaging host node in
80.56 seconds (82-second step). Both formal/local record orders preserve the
formal's pointee type and physical parameter slot while retaining local
variables and unchanged LLVM instructions. Peak process-tree PSS is
1,812,046,848 bytes within the actual 4 GiB budget. This closes the followup
metadata priority test; it adds no KVM execution or definition verdict to the
already published 857/858 table. No further guest replay is required by this
metadata-only priority correction. Native39f and the sole prepared tree stay
available for the owner's next census.

### 2026-11-16: scalar MOV entry-coordinate composition

Question: do the existing generated register reader and writer compose into
the complete reference MOV transition over one coherent entry register bank,
including SP materialization, widths, high bytes and source/destination aliases?
Setup: source 1874dd281f, pinned kprog 1c76020b, Lean 4.19.0, one shared
formal build and NativeLinkRelocation module, 4 GiB job budget. There is no
guest execution or Native/prepared-image writer in this formal step.

| Job | Result | Seconds |
| --- | --- | ---: |
| 861 | failure at record-update lambda syntax, line 519 | 52 |

861 parses the register-read theorem but fails the full transition statement.
The error recovery prints sorryAx for that statement; it is not an admitted
proof. Preserve the raw log and module/memory tables. The next patch changes
only lambda parentheses and will be checked before reporting any new theorem.
This conditional entry model leaves concrete C/BPF entry/frame correspondence,
private/helper effects and memory authority open; semantic definition labels
remain trusted and the normal-load census counts are unchanged.

862 checks the corrected complete module successfully at 21:29:37 UTC,
source 9a69abf74a, 50-second step, within the actual 4 GiB budget and peak
process-tree PSS 1,131,033,600 bytes. Both register_read_preserves_relation
and register_move_preserves_relation depend on propext, Classical.choice,
Lean.ofReduceBool and Quot.sound; the successful log contains no sorryAx.
The theorem uses one coherent source register bank, reads before writes even
for aliases, materializes SP before slicing, and re-encodes SP after writes.
It derives the whole canonical MOV transition including PC and unchanged
flags, vector, memory and base fields, with no ISA events. This is a universal
conditional numeric entry-model result, complementing 837's bounded actual
C-adapter/hardware matrix. It supplies neither the concrete C/BPF entry
certificate nor the private-stack/helper-event correspondence. Semantic
KOperation labels remain trusted; no guest or normal-load count is added.
The 861 failure remains recorded separately above.

### 2026-11-16: actual C adapter with stack-tagged aliases, job 863

Question: do native register values derived from the actual SP agree with
the pinned C adapter's private-arena STACK pointers across MOV widths, aliases,
high bytes and SP writes? Setup: source 770cc935b4, Native39f unchanged
(image mtime_ns 1794861164461525654, size 5,018,624), 2 GiB/four-CPU KVM
guest, four independent observer processes, same shared kprog observer build.
Native fixture LEAs seed non-SP inputs at offsets from the observed SP,
preserving flags. C inputs use matching private-arena pointers with STACK
tags. Per-form metadata retains exact MOV bytes and seed offsets.

| Forms | Comparisons | Mismatches | Step seconds |
| ---: | ---: | ---: | ---: |
| 144 | 4,608 | 0 | 9 |

The guest boots normally. The actual C read/write macros materialize aliases
and handle partial writes consistently with the processor for these inputs.
The previous scalar-input control is not replayed. These bounded observations
complement 862's universal coherent-entry numeric MOV theorem; concrete
source-entry certification, private-stack release, helper effects, authority
and whole-definition correspondence remain separate. All semantic labels stay
trusted; there is no image build, trusted retry, whole-configuration count or
normal-load verdict added by this control. All raw outputs remain in the tree.

### 2026-11-16: existing upstream stack lifetime controls

Question: do the pinned C adapter's stack release, byte preservation and
provenance invalidation agree with the already existing upstream controls?
Use the existing KVM observation transport and canonical shared tool build,
compiling the selected upstream sources concurrently. No new oracle or model
is introduced. Native39f remains fixed; the ordinary image/package is untouched.

864 fails before a guest starts, in three seconds, source 21a1f5817f.
The MOV-route fixture compiles; test_stack_output_lifetime_host.c references
X86_SIM_L_HELPER_WRITE_ARG_PTR, which the pinned current header no longer
defines. Preserve the link failure and raw build logs. This is an incompatible
upstream test, not a verifier rejection or execution verdict. Do not restore
a removed production check to make that fixture link. The existing
current-interface test_invocation_stack_host.c covers allocated/released and
below-SP bytes, alias boundaries and pointer-fact invalidation; use it with
the MOV-route fixture in the next scoped run. The failed output fixture stays
recorded as incompatible and contributes no pass. The separate existing
X86RemainingTokenO2 module is being checked for its universal release model;
its result is pending, as is any KVM lifetime result.

865 completes at 21:44:44 UTC, source e8809ee2b6, 234-second step,
actual 12 GiB budget and peak process-tree PSS 1,449,439,232 bytes.
The existing X86RemainingTokenO2 module and imports pass: 162 modules,
160 retained and two checked (X86Dispatcher 229.027 seconds,
X86RemainingTokenO2 3.869 seconds). Its existing universal stack-release
body/spec, byte/cell lifetime and allocated-memory coherence laws are checked.
The module prints four call/return theorem dependencies, retained verbatim;
it does not print the release laws' individual axiom dependencies, and this
report does not infer them from the other four. This is model evidence,
not a concrete C/BPF entry certificate.

866 completes at 21:42:25 UTC, source 0052f4caf4, five-second step.
The same Native39f observation guest boots normally and runs the two existing
C controls concurrently. The MOV-route program reports OK (23396 cases);
the invocation-stack program reports allocated, released, below-SP, boundary
and provenance cases PASS. Peak process-tree PSS is 297,609,216 bytes within
the actual 4 GiB budget. The planted fresh value bounds this oracle experiment;
it proves neither concrete PRNG surjectivity nor a universal C theorem.
These results complement the universal model above and 863's hardware
stack-tag comparison. All 864 failed-fixture raw output remains separate.
Native/prepared/image contents and the six measurement definitions stay fixed,
and all KOperation semantic labels remain trusted pending complete refinement.

### 2026-11-16: descriptor lifetime crash repair, job 867

Question: does retaining an immutable KOperation contract across proof-service
registration eliminate the observed descriptor-table lifetime failure?
VERIFIED's corrected 21:55 diagnosis places the old fault at the later
proof_helper_preserve_mask read: the descriptor address was valid, but its
loaded kop pointer was NULL. An earlier guard alone does not protect a table
entry that moves during subsequent krealloc/sort. Kernel035a7de11 copies the
static kop pointer and flags before registering services, then uses those
copies through proof expansion; the existing missing-contract error behavior
also handles a missing entry at the initial lookup.

Setup: source b013e4a4da, kernel035a7de11, one in-place Native replacement,
20 GiB requested/15 GiB admitted, peak process-tree PSS 13,700,814,848 bytes.
The new image is 5,014,528 bytes, built 22:08:05 UTC. No AOT image is built.

| Step | Result | Seconds |
| --- | --- | ---: |
| Kernel objects / Native replacement | pass / pass | 8 / 732 |
| Shared binding tools | pass | 1 |
| Ordinary clobber and compiled-instruction preservation | pass | 6 |
| Production KOperation binding fixture | 1 passed (58.04 test seconds) | 62 |
| Full MOV dispatcher / actual STACK aliases | 144 forms, 4608 comparisons, 0 mismatches | 289 |
| Original four-requested-worker batch-000 replay | resource control failed | 1803 |

The Native verification guests boot normally. Complete serial and kernel
logs contain no Oops/BUG/lower_kop_proof_regions report in the replay, whereas
859 had two Oops. The batch writes all 2016 planned rows: 1234 verified,
684 rejected, 55 budget exceeded and 43 pipeline bugs. It records 26 guest
OOM events and loader rc 1, so this remains a failed resource control rather
than a clean census. All unknown/resource outcomes stay distinct from verifier
refusals. Four requested loaders and the original 6144 MiB/60 CPU-second
settings are retained; isolated single-object controls do not replace this
larger in-flight reproduction. This is scoped crash-repair evidence, not a
claim that every NULL/table-lifetime condition or configuration is proved.

The dispatcher fixture now observes the adapter's own flags and XMM0 as well
as register values, including provenance-copy and SP-rebinding routes.
Its 289-second step exposes costly repeated full-dispatch macro expansion
in the observation build; the next source change shares that adapter body
across forms and verifies the affected fixture. This changes only proof
fixture construction. All KOperation semantic labels remain trusted, the old
39f R12 table keeps its own identity, and the six measurement definitions
stay fixed. Raw batch/per-entry diagnostics remain at the recorded run path.

### 2026-11-16: shared full-dispatch observation body, job 869

Question: can the full C dispatcher cover the same operand matrix with one
compiled adapter body, eliminating the repeated expansion seen in 867?
Setup: source38ac8d03bc, same Native035a7 image and observed-SP STACK-alias
inputs, existing four-process/two-GiB-guest observation control. A shared
noinline function takes destination, source, width and workstream operands; 144
small wrappers select the same processor encodings. Flags and XMM0 remain
seeded and observed. Product code and the kernel are untouched.

| Job | Adapter expansions | Forms | Comparisons | Mismatches | Step seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| 867 | 144 | 144 | 4608 | 0 | 289 |
| 869 | 1 | 144 | 4608 | 0 | 6 |

869 completes at 22:52:30 UTC. Peak process-tree PSS is 249,849,856 bytes
inside the actual 4 GiB job budget. The verification guest boots normally.
These are observation-build/run wall times, not isolated instruction timings
or a paper performance result. The same bounded C/hardware comparisons hold;
this supplies no new entry certificate, whole-definition proof or normal-load
verdict. All KOperation semantic labels remain trusted. No Native/prepared
writer, full census or earlier scalar-only control is repeated.

867 classification reconciliation (VERIFIED, 23:22 UTC): the retained
completeness.json counts loader tiers, while objects/verifications.json
contains the diagnostic collector's statuses. The loader tiers above stay
recorded as such. The raw status histogram is 1234 verified, 634 rejected,
56 incomplete, 37 load_infrastructure and 55 budget_exceeded, totaling 2016.
Both agree on verified and budget counts. The CSV row now uses those raw
statuses for its rejected/incomplete/infrastructure columns; the separate
completeness artifact retains the original loader-tier counters. This changes
no measurement definition or run verdict.

### 2026-11-16: shared adapter compiled as ordinary BPF

Question: does the same full MOV adapter agree with the processor when
executed as ordinary BPF, using the fixture's explicitly observed source SP?
Setup: source7c3e72b591, same Native035a7, canonical shared observation build.
Host and BPF sources share the generated adapter body. One ordinary socket
BPF load will serve four forked workers with distinct map keys; each record
carries its observed numeric base. No shared BPF base variable, trusted retry
or production input capability is introduced. Fixed fresh fixture values
and a supplied numeric coordinate do not constitute an entry certificate.

870 fails before a guest starts: its BPF object compiles, but the host loader
and the pinned simulator helper header both declare enum libbpf_tristate.
The two-second job remains a failed construction step, not a verifier refusal
or execution result. Preserve both build logs and memory record. The fix
namespaces only the helper enum in the host observation translation unit;
the BPF helper declarations and compiled kernel remain unchanged. The model
load log buffer also retains storage for the object's full lifetime.

871 (source d593fa0a9d, same Native035a7) compiles both sources and boots the
verification guest, then fails its ordinary BPF model load. The retained
verifier log ends with "cannot return stack pointer to the caller" at the
out-of-line void sim_dispatch exit, after 2959 processed instructions; libbpf
reports -ENOSPC with the verbose log buffer. No comparison cases execute.
The 17-second job peaks at 351453184 bytes PSS within 4 GiB. The next fixture
repair should give this adapter an explicit scalar result consumed by the
BPF entry, rather than altering ordinary verifier rules or retrying trusted.
Full raw load/serial/kernel logs remain in the header-fixed run directory.
This is fixture admission evidence only; all semantic labels remain trusted.

2026-11-17 coordination: the owner reports 868 at about 20 units/minute,
estimated completion November 18 02:30 UTC. Keep Native035a7 fixed. Its
6144 MiB / 3 workers / 60 CPU-second census differs from the historical
10819 result at 4096 MiB / 2 workers / no CPU budget, so a count delta cannot
be assigned to kernel changes alone. Census settings are frozen; CONFIGS
owns default changes. The earlier 145-row 39f R12 subset has 113 verified,
17 rejected and 15 budget outcomes, with zero terminating R12 diagnostics;
it does not establish the current full register_initialization class count.

872 (source5a02abe2b9, Native035a7) fixes the void return and reaches the next
ordinary-verifier refusal: "math between fp pointer and register with unbounded
min value is not allowed", after 3341 instructions. Both compilations and guest
boot pass; no comparison executes. Ten seconds, 4 GiB, PSS408369152, no excess.
This dynamic operand model is not admitted; preserve its refusal separately.

Next bounded fixture uses the identical 144 operand tuples as the existing
CPU/C matrix, supplied as compile-time arguments to the same inline C adapter
in the BPF source. This does not establish admission for arbitrary map-supplied
operand indices, widths or workstream shifts. Sixteen generated source shards compile
in parallel into the existing shared build. Each BPF program is normally loaded
once, and the objects reuse one observation map; four forked workers select
the program for their matrix tuple and retain distinct map keys. Host adapter
construction stays shared and out of line. No tuple is omitted, input runtime
check added, verifier rule relaxed, or trusted load attempted. Native/prepared,
census settings and semantic labels stay unchanged. Measurement definitions
are unchanged.

874 succeeds on source a62cfc2cbc and unchanged Native035a7. The verification
guest boots, 16 generated objects load all 144 BPF programs with flags=0
(no trusted flag or retry), and each has JIT code. Their translated sizes
range from 75 to 87 instructions after constant-operand specialization.
Four workers complete 4608 comparisons: zero C/CPU and zero BPF/CPU mismatches.
The original 144 MOV forms, high-byte lanes, full/partial register aliases,
SP, arithmetic flags and modeled XMM0 remain in the matrix. Each worker's
two input families produce 72 CSV rows and 1152 cases. Pipeline wall time
is 11 seconds, actual 8 GiB job budget, PSS peak1134676992, no budget excess.

The compiler partially evaluates the C adapter for fixed operands and the
fixture's STACK-tagged entry representation. This is bounded evidence about
those compiled programs and observed inputs, not admission of the arbitrary
operand model that 872 refused, a universal C/BPF correspondence proof,
or an original kernel-definition verdict. The supplied numeric source SP,
fixed fresh values and modeled private stack do not close the production
entry/frame/helper/object-authority obligations. All5688 KOperation semantic
definition labels remain trusted. The normal-load program table, form matrix,
four decoded worker CSVs, receipt and queue/memory records are published.
All generated BPF sources, objects, compile commands and guest logs remain
under the raw run directory. No base/prepared/census settings changed.

875 (source0f22d15fee) tests the same BPF path with the existing scalar input
representation. Both compilations and guest boot pass, but the ninth object's
load returns ENOSPC with exactly1048575 captured log bytes, filling the fixed
1 MiB verbose buffer. Its tail reports91418 processed instructions without
a semantic rejection. Earlier objects supply72 normal-load program-info rows;
the complete144-program fixture has not loaded or executed. Eighteen seconds,
7 GiB admitted from8 declared, PSS1041819648, no budget excess. This is a
failed logging/transport step, not proof that the scalar model is refused.

The fixture now requests normal loading without an initial verbose trace,
using libbpf's documented-in-code default retry for diagnostics on failure
(kernel/tools/lib/bpf/libbpf.c retry_load). Ordinary program flags, input
values and verifier semantics stay unchanged. The custom log buffer still
captures failure diagnostics. Retry only the affected scalar-input matrix;
874's STACK-tagged comparison remains passed and is not repeated.

876 succeeds on source76f0bce073, unchanged Native035a7. All144 scalar-input
fixture programs load with flags0 and JIT, translated sizes18–348 instructions.
Four workers complete4608 varying scalar-input CPU/C/BPF comparisons, zero
C/CPU or BPF/CPU differences. Each worker records72 rows/1152 cases. The
20-second pipeline stays within the actual3 GiB admitted limit (8 declared),
PSS972622848. The normal load with default logging succeeds, supporting the
875 log-buffer diagnosis without relaxing verifier or input constraints.

Together874 and876 cover9216 bounded cases across STACK-tagged and scalar
input representations through the existing144-form MOV matrix. These are
two separate representation controls, not9216 definitions, universal states
or new whole-kernel admissions. The arbitrary-operand model872 remains
refused. Production entry, private-frame/helper effects, ownership and
instruction-to-compiled-definition correspondence remain open; all5688
semantic definition labels stay trusted. Full raw compiler sources/objects,
commands and guest logs remain in each run directory; receipts, normal-load
program tables and worker CSVs are published. Native/prepared and census
settings stay fixed throughout.

### 2026-11-17: register MOV byte decoding and numeric entry composition

Question: do the processor fixture's actual register-MOV encodings decode
through the single canonical x86 decoder to the instruction used in the
existing coherent numeric-register MOV theorem? Setup: tracked15th patch
on pinned kprog1c76020b9c6a12b4fd6a5e4fa75ef23ebf34d722, existing shared formal
build, no Native/prepared/image writer. The theorem quantifies all16x16
register pairs at8/16/32/64bits and8x8 legacy byte codes including high bytes;
the composed result retains the full architectural frame and empty ISA trace.
It supplies no concrete C/BPF entry, private/helper or authority certificate.

877 aborts with std::bad_alloc: 49 dependency modules retained, updated
NativeLinkRelocation failed209.085s, pipeline210s. Actual7 GiB from8 declared,
sampled PSS5628750848, aggregate-excess flag false. No completed proof or
axiom result is claimed. The tactic expanded the general decoder simplifier
for1088 concrete byte cases. The next tracked patch keeps every statement
and case but uses definitional reduction (rfl) after constant-field splitting,
so it checks the same canonical decoder without large simplifier proof
terms. Outcome pending; all semantic definition labels remain trusted.

878 uses much less memory (PSS1375545344 within7 GiB), but fails151s:
plain rfl cannot reduce the concrete decoder cases, and the two composed
record expressions have a newline/layout syntax error. The printed sorryAx
sets are error recovery, not checked theorems. All49 dependencies remain
retained; the changed module fails. Preserve the full compressed error log.

Lean's own Init/Data/Nat/Div/Basic.lean declares Nat.div irreducible. Its
Init/Tactics.lean defines rfl' as smartUnfolding=false with_unfolding_all rfl.
The next17th tracked patch uses that standard tactic on the same constant
cases, retaining the canonical decoder and all statements. The composed
record fields use the already-established single-line field separation.
No source definition, case coverage, trust assumption or input contract is
changed. Outcome pending; semantic labels remain trusted.

879 (sourcee326128827) eliminates the record syntax errors and reaches
Lean's maximum recursion depth in all five constant-encoding decode lemmas.
Pipeline63s, actual3 GiB (8 declared), PSS1136555008, no budget excess.
The new combined theorems still contain error-recovery sorryAx and are not
proof results. All49 dependency modules remain retained. The next18th patch
locally gives those five reductions maxRecDepth8192; it changes no theorem,
case domain, decoder or trust assumption. Existing heartbeat bounds remain.
This is proof elaboration budgeting only, not a kernel verifier/runtime limit.

880 ends after1938s at the proof heartbeat limits: all five decoding lemmas
time out in whnf, and dependent declarations report missing constants.
Actual3 GiB, sampled PSS1114742784, no budget excess. Printed self-named
dependencies/axioms are failed elaboration artifacts, not checked proofs.
The expanded-depth brute-force kernel reduction route is too slow; no further
heartbeat/depth increase is made.

The next19th tracked patch changes proof construction to two symbolic field
lemmas in the existing canonical Reference.X86 module: REX/ModRM register mode,
and no-REX legacy byte mode. Nat bounds establish register addressing directly;
the canonical parser still supplies every instruction/operand/PC. The existing
four width lemmas and legacy lemma instantiate those symbolic fields with
arithmetic relations, retaining their original public statements and complete
encoding domain. No decoder implementation, ISA rule, runtime/verifier check,
input restriction or semantic-label change is introduced. Module parallelism
and conservative Lean scheduling are retained for the focused check.

2026-11-17 maintainer steering: MOV proof work is shelved. Its realized
definition-level increment is0, with no supported nonzero increment or
delivery date before November20 12:00 UTC. No further MOV check is queued.
884, already submitted before this steering, is the final check:255s,
Reference.X86 fails syntax/simplifier-step errors; dependent declarations are
not proof results. Actual3 GiB/PSS1134217216, no aggregate excess. Preserve
its evidence and source changes; no definition label was promoted.

Work returns to register initialization/R12 and the shared class-batch runner.
Owner census873 is still running on Native035a7. Its completed rows will be
reused through the existing assembly_group collector for three explicit
cohorts: current register refusals, historical1770 entry programs, and the
previous145 terminating-R12 entries. No successful load is replayed and
unmatched historical identities remain explicit. The earlier39f 145-entry
result was113verified/17other rejected/15budget/0terminatingR12;145 was the
pre-fix count, not a current residual. VERIFIED already queued pointer881,
memory-bounds882 and offset-bounds883 after873 at frozen6144/3/60 settings.

Current completed batches reveal non-R12 register classes for diagnosis:
variadic entry registers are unread at the first spills; a separate R0 case
returns from a compiled void panic forwarder into an exit with R0 uninitialized.
These are source ABI/unreachable-exit issues, not evidence to reintroduce a
synthetic R12 constant. Full-census and definition counts await873 and the
measurement owner. No new verifier rule or base change is made.

### 2026-11-17: register-class unreachable-return repair

Question: does a terminal KOperation on one branch prevent materialization
of an unrelated ordinary source-unreachable exit, leaving a pointer-return
caller with unreadable R0? Current873 logs show precisely this continuation
through the compiled panic forwarder. The existing pass excluded pointer
results and protected entire functions. The generic relaxation protects
actual terminal blocks and forwarder call sites, and permits null results
for ordinary unreachable pointer-return paths. It adds no runtime check,
changes no defined return path or source call, and keeps terminals intact.

888 tests source11caab17a4 through the existing compiler-import fixture:
the mixed live return retains the original pointer, the ordinary unreachable
path gains null, the actual KOperation terminal remains unreachable and
noreturn, and a second normalization is idle. The existing import cases
finish with zero errors. Pipeline10s, actual3 GiB from8 declared,
PSS450172928, no excess. This is host LLVM construction evidence only,
not a new guest, runtime execution or definition admission. The subsequent
real KVM comparison selects the entire873 R0 !read_ok register class
automatically and runs only after the census and all class readers.
Native035a7 and prepared inputs remain fixed until those readers finish.

### 2026-11-17: completed register cohorts from census873

Question: what remains of the historical register/R12 cohorts on the current
census? Jobs892–894 recover the read-only collectors whose original dependencies
failed after873 ended. All rows were already produced by real normal-load KVM
guests on kernel035a7de11875633b2ab5a865237db641808d599f,6144MiB/3loads/60CPU
seconds/2048batch. The collectors start no guests and change no prepared inputs.
873 finished all17 batches/31690 rows but returned failure for infrastructure.
Its original row tables and batch plans are retained in
raw/kops-census873-final-20261117 before the owner's same-folder retry891.

| Entry cohort | Selected | Matched | Verified | Other rejected | Budget | Incomplete | Infrastructure | R12 rejection |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Current register class | 144 | 144 | 0 | 143 | 0 | 0 | 0 | 1 |
| Historical register1770 | 1770 | 1752 | 736 | 913 | 36 | 66 | 1 | 0 |
| Previous R12 cohort145 | 145 | 145 | 113 | 17 | 7 | 8 | 0 | 0 |

The18 unmatched historical identities are retained explicitly, not guessed or
counted as verifier refusals. Entry cohorts are distinct from the measurement
definition join; VERIFIED publishes the headline through the common command.
The145 cohort has the same113 verified as the earlier39f subset, so this is
confirmation on035a7, not113 new admissions. Each generated entry table, cohort,
comparison, unmatched list, queue receipt and memory record is committed here.
Each collector completes in4s; these are data-collection times, not guest times.

Current register diagnostics: R0=50,R3=44,R4=19,R2=17,R5=9,R6=2,R8=1,R7=1,R12=1.
The remaining R12 entry is device_create,object-0_18572.o,batch009. Instruction1
spills R12 from a five-fixed-parameter variadic entry; the verifier initializes
only its logical fixed parameters. This is the generic native variadic
register-save ABI, not a proof-helper preserve-mask failure. The same entry
contract explains early R2–R5 spills. Next fix describes physical variadic
register transport while preserving the logical source ABI and code.

Owner891 has since rebuilt the sole Native (image size5010432,mtime_ns
1794894843944256681); its current results must not be labeled035a7. Failed
881–887/889/890 dependency jobs had no worker; actual class comparisons need
new dependencies after891 and its readers. R0 host control888 remains passed;
its real class gain awaits that comparison. Measurement definitions and frozen
census settings are unchanged.

### 2026-11-17: native variadic physical register contract

Question: can the normal verifier read the incoming words that the existing
SysV va_start prologue saves after the fixed C prefix? The BTF metadata now
describes those physical inputs as arbitrary unsigned scalar bits, honoring
the backend's existing optional count and32-bit width declaration. The source
C signature stays in ebpfos.source.value-abi. Actual LLVM arguments, calls and
instructions remain unchanged; no pointer capability or ordinary verifier
rule is added. Defined-function BTF input names accompany all physical slots.

| Focused host job | Result | Pipeline seconds |
| --- | --- | ---: |
| 895 | Failed LLVM type-array iterator subtraction; repaired0e58995a6b | 17 |
| 896 | Failed fixture noncanonical va_start overload; repairedc62b47ce91 | 17 |
| 897 | Passed existing fixture with2/5 named arguments and64/32-bit tails | 11 |

897 sourcec62b47ce91 verifies LLVM modules before/after normalization, original
logical type retention, unchanged instruction identities, idempotence, and
unaffected non-native/non-BPF inputs. The same existing compiler-import fixture
finishes25 cases/zero errors. Actual budget8GiB, sampled PSS470426624bytes.
These are host construction results, with no guest or admission increment.
The two initial failures and all queue/memory evidence remain committed.

The class reprepare path also now refreshes selected lowered.bc through the
existing ProviderLowering make writer before packaging: repackaging stale
lowered.bc had previously bypassed compiler repairs. Its new plan goes through
the same current-target KOperation binding/constant-pool finalizer as full
image inputs, and make refreshes current Native BTF/bindings without rebuilding
Native. This is needed after owner891 replaced Native. No new pipeline,
measurement definition, census parameter, image build or workload is introduced.
The next real comparison takes the full144 register class together, at the
frozen settings; any gain requires its completed normal-load verdict rows.

### 2026-11-17: completed physical-ABI/register class comparison

898 finishes all144 normal-load entry verdicts on the sole Native produced
by owner891, whose pipeline started on kernelc6acd9425e7214a1b87b20c874a5aae75701b7fa.
Captured image size5010432/mtime_ns1794894843944256681 stays unchanged across
the run. The baseline873 used035a7; this comparison includes that base change
and the R0/variadic compiler repairs, rather than isolating each causal effect.
Guest settings remain6144MiB/3loads/60CPU seconds/2048batch/600timeout. All17
retained batch labels complete,144 rows,0 missing,0 incomplete/infrastructure.
No workload boot or AOT image was built; these are real verifier/JIT loads.

| Outcome | Baseline873 | Focused898 |
| --- | ---: | ---: |
| Verified entries | 0 | 65 |
| Register initialization refusal | 144 | 54 |
| Other verifier refusal | 0 | 24 |
| Budget exceeded | 0 | 1 |
| R12 refusal (within register class) | 1 | 0 |

The remaining R12 entry device_create now verifies. Current residuals are
R0=22,R3=14,R2=9,R5=3,R6=2,R4=2,R8=1,R7=1. Other refusals are20 pointer
provenance,2 offset bounds and2 memory bounds. Among the original50 R0 entries,
18 verify,31 reject and1 exceeds budget. Among other original register entries,
47 verify. No prior successful entry was selected, so this focused result
does not establish a corpus-wide regression count or the headline definition
join. VERIFIED receives the generated per-entry verdicts for common measurement.

Pipeline compiler refresh11s plus class466s, queue wall478s; actual14GiB from
20 declared, sampled PSS2650030080bytes, no budget excess. Preparation, cohort,
comparison, entries/classes, completeness, queue/memory/times and receipts are
committed alongside this report. Raw guest transcripts stay in the run folder.
The Native/prepared writer is released after898; owner pointer/bounds repairs
can reuse the refreshed selected-stage and binding path. Next work diagnoses
the remaining register classes from actual logs, with no further MOV checks.

### 2026-11-17: ordinary source-noreturn registration gap

The remaining22 R0 refusals include a compiled panic forwarder calling vpanic
and returning to an unreadable caller exit. Its retained load IR still has
unreachable because the protection treated absent registration information
as proof of a verifier terminal. The actual types recipe has no native-set
registry. Ordinary source-noreturn attributes do not establish a verifier
terminal: retain the call and materialize only its undefined continuation.
The existing pass now protects marked KOperations and known registered
terminals while relaxing that unknown-registration case. No defined source
execution, actual terminal, verifier rule or runtime check changes.

899 source501f89e795 passes the existing host fixture with an added ordinary
external noreturn branch: its call survives, continuation returns null, live
return identity and KOperation terminal survive, and rerunning is idle. The
existing import fixture completes25 cases with zero errors, pipeline18s.
Host evidence only; the next real comparison takes all22 residual R0 entries.
The shared binding-tools target now explicitly refreshes abi.so and
subprograms.so along with the packager/backend before make refreshes roots,
so a focused repair cannot silently consume an old installed pass.

### 2026-11-17: residual R0 focused result

900 tests all22 R0 entries remaining after898 on the same captured Native
image5010432/mtime_ns1794894843944256681, kernelc6acd9425e7214a1b87b20c874a5aae75701b7fa
from owner891. The ordinary-noreturn protection relaxation is compiled through
the refreshed shared subprograms pass. Sourceb12026321b; frozen6144MiB/3loads/
60CPU seconds/2048batch/600timeout. All22 normal-load verdicts complete, with
zero missing, infrastructure, incomplete or budget outcomes.

| Outcome | Baseline898 selected entries | Focused900 |
| --- | ---: | ---: |
| Verified | 0 | 15 |
| R0 initialization refusal | 22 | 2 |
| Other verifier refusal | 0 | 5 |

The five other refusals are2 pointer provenance,1 offset bounds,1 memory
bounds and1 unsupported helper. In particular, an alloc_low_pages path now
reaches bpf_unspec helper0; that raw refusal remains a trusted label, not a
verified entry. skb_push/skb_put remain R0 refusals; their shared mechanism
needs diagnosis. The15 new focused passes are distinct from898's65 passes;
only VERIFIED/common measurement may publish their image-definition join.
A focused cohort of previously rejected entries gives no corpus regression
guarantee. No workload boot or new Native/AOT image was built.

Compiler refresh35s, class333s; actual13GiB from20 declared, sampled
PSS1581369344bytes, no aggregate excess. Generated entry/comparison/class
tables, preparation, completeness and queue/memory/times evidence are
committed here; all raw guests remain in the run folder. The prepared writer
is released after900. Next class is physical parameter projection after IPO;
KOperation/known registered terminal protection and frozen settings stay.

### 2026-11-17: hidden result-storage parameter description

Question: why do structure-return entries reach their first use of the last
fixed input with that register uninitialized? Native LLVM already supplies a
hidden sret pointer, but the logical C prototype omits it and the existing
parameter projection requires a source variable for every pointer. Describe
that actual physical slot from its sret attribute and retained logical result
with matching storage size. The BTF physical result is void; the original C
result and parameter list remain in source.value-abi. Instructions, calls and
LLVM argument types stay unchanged. An ordinary undescribed pointer acquires
no contract, and mismatched source/storage sizes remain unresolved.

901 fails only its fixture's use of an old subprogram object after the existing
void-result normalizer cloned that object. Repaird21978d5f3 reads the function's
current subprogram.902 then passes before/after void projection, complete
physical input names, source ABI retention, identical instruction objects,
LLVM verification and idempotence. Ordinary non-sret and mismatched-size cases
stay unchanged; the existing import fixture ends25 cases/zero errors. Host
pipeline20s, not a guest admission result;901 failure evidence is retained.

Read-only collector903 reuses898 and900 rows for the original54 residual
register entries. All54 are observed, with34 current register refusals after
replacing the22 R0 outcomes. It starts no guests and supplies only the next
focused baseline, so the15 previously published900 passes are not counted
again. The next normal-load comparison selects that remaining register class
automatically on the unchanged Native and frozen settings. Measurement
definitions remain unchanged; headline coverage belongs to common measurement.

### 2026-11-17: hidden result-storage focused result

904 completes34/34 real normal-load verdicts on the same Native captured
for898/900: kernelc6acd9425e7214a1b87b20c874a5aae75701b7fa from owner891, image
size5010432/mtime_ns1794894843944256681. Sourcebb85269d22 and frozen
6144MiB/3loads/60CPU seconds/2048batch/600timeout. All16 retained batch
labels finish, with0 missing, infrastructure, incomplete or budget outcomes.

| Outcome | Selected baseline | Focused904 |
| --- | ---: | ---: |
| Verified | 0 | 3 |
| Register initialization refusal | 34 | 26 |
| Offset bounds refusal | 0 | 4 |
| Pointer provenance refusal | 0 | 1 |

The three newly passing entries are build_open_how and the transmit/receive
net_dim IRQ-moderation helpers. Five other hidden-result entries now reach
deeper bounds/pointer refusals; those remain trusted labels, not passes.
The source hidden-result pointer is described correctly without rewriting
body instructions. Remaining register cases include IPO-promoted pointer
fields and a separate callee-preservation class; they need their own generic
source-ABI repair. This previously rejected focused cohort does not establish
whole-corpus regression results or headline coverage; common measurement
receives its generated per-entry verdicts. No workload boot or Native/AOT
image build was performed.

Compiler refresh40s plus class409s; actual12GiB from20 declared, sampled
PSS1370353664bytes, no excess. Generated comparison, per-entry/classes,
preparation, completeness, queue/memory/times and receipts are committed.
All raw guest evidence remains in the run folder. The prepared writer is
released after904; future focused loads continue on this one Native.

### 2026-11-17: retain complete-source physical parameter evidence

Normal extraction invokes units with native-pointer-results, without prepare.
The existing complete-caller parameter projector was inside the prepare-only
branch; the root's later package has already lost those callers. Thus real
LTO-promoted field registers kept the old enclosing-record prototype even
though PointerSourceDescriptions can describe their actual incoming loads.

Native-pointer extraction now parses the one module once before forking and
applies only the existing fragment/private-parameter metadata projectors per
root in its existing parallel worker. Actual source callers remain available
for exact field-load descriptions. No body, LLVM argument or call signature
is rewritten, and no new pointer inference or runtime/verifier check is added.
The shared focused tool refresh includes units, so make refreshes the one
canonical Source extraction before lowering only the selected failure class.
There is no second Source tree or private compile.

905 fails its fixture's missing inlinable-call debug location, before the
projection assertion. Fixture repair04d9d7868f supplies that location.906
then passes the existing analysis on complete caller field loads: exact
pointer types in their physical slots, original logical ABI retained,
identical body instructions/call operands, LLVM verification and idempotence.
A caller supplying an unknown int-to-pointer value keeps the projection
unresolved; it acquires no guessed pointer contract. Existing import fixture
ends25 cases/zero errors. Pipeline14s, actual8GiB/PSS443655168bytes.
These are host results only, with both failure/pass evidence retained.
The next real comparison selects all26 remaining register refusals from904
on the same Native/frozen settings. Coverage definitions remain unchanged.

### 2026-11-17: complete-caller focused result and route limit

907 completes26/26 real normal-load verdicts, all rejected at the same
register initialization diagnostics as904: zero new passes. All16 retained
batch labels finish, with0 missing, budget, incomplete or infrastructure
outcomes. Same captured Native kernelc6acd9425e7214a1b87b20c874a5aae75701b7fa,
image5010432/mtime_ns1794894843944256681, sourcec1a50661e5 and frozen
6144MiB/3loads/60CPU seconds/2048batch/600timeout.

| Outcome | Selected baseline | Focused907 |
| --- | ---: | ---: |
| Verified | 0 | 0 |
| Register initialization refusal | 26 | 26 |

The canonical extraction log confirms existing parameter projections ran,
including hidden-result entries, but none of this residual cohort received
a sufficient physical description. The complete-caller wiring and its host
fixture are not evidence of definition admission. Do not repeat this class
without a new observed cause. Next inspect the distinct undefined/callee
register cases and the source evidence missing from promoted fields.

Compiler64s plus class1490s includes the one canonical Source refresh. Actual
12GiB, sampled PSS12556874752bytes, below its12884901888byte limit. Summed RSS
reaches37.7GB because forked workers share source pages; it is not private
memory usage. Raw extraction/guest logs and the generated per-entry table,
comparison, preparation, completeness and queue/memory/times are retained.
No Native or AOT image was built; no workload boot, new semantic proof or
headline coverage gain is claimed. Native/Source/prepared are released.

### 2026-11-17: explicit undef PHIs and returning-operation continuations

Actual907 logs show four residual R6/R7/R8 reads whose registers were never
defined, rather than clobbered. Their retained LLVM has scalar/pointer PHIs
with explicit undef on initial edges. The existing undefined_operand module
now refines just those scalar PHI undef inputs to zero/null during the existing
late BPF ABI pass. LLVM permits any value for undef; defined inputs, poison
and wide values remain unchanged. This is compiler refinement before emission,
not an invented entry assumption or post-compilation register initialization.
No verifier rule, runtime check or ordinary call is added.

The two residual R0 entries have a returning return-address KOperation followed
by an ordinary source-noreturn call in the same block. The existing protection
marked any KOperation as terminal. It now uses the operation's actual noreturn
attribute; the canonical terminal producer explicitly retains that attribute.
Returning operation calls/results stay intact while the ordinary undefined
continuation is materialized. Known registered terminals remain protected.

908 source5b9b5a1859 passes the existing fixture: scalar/pointer undef PHIs
refine, defined/poison/wide inputs stay, the second invocation is idle, and
LLVM verifies. A returning marked operation and its result feeding the native
call survive continuation materialization; the real noreturn KOperation and
live return remain intact. Existing25 imports finish with zero errors.
Host pipeline20s only; new definition passes require the next focused real
load. Both repairs use shared existing modules; no new test node, Native
image, runtime helper/check, measurement definition or census setting changes.

### 2026-11-17: undefined-PHI/returning-operation focused result

909 sourcefa0dded77c completes26/26 real normal-load verdicts on unchanged
Native kernelc6acd9425e7214a1b87b20c874a5aae75701b7fa from owner891, captured
image5010432/mtime_ns1794894843944256681. Frozen6144MiB/3loads/60CPU
seconds/2048batch/600timeout; all16 retained labels complete, with0 missing,
budget, infrastructure or incomplete outcomes.

| Outcome | Selected baseline907 | Focused909 |
| --- | ---: | ---: |
| Verified | 0 | 3 |
| Register initialization refusal | 26 | 20 |
| Pointer provenance refusal | 0 | 2 |
| Other verifier refusal | 0 | 1 |

The new passes are futex_private_hash,skb_push andskb_put. Both ordinary
noreturn continuations after returning KOperations now pass; actual terminal
protection remains intact. All four undef-PHI register failures advance: one
passes, two reach pointer refusals, and futex_wake_op reports invalid func
unknown#976. Those three deeper failures remain trusted labels, not passes.
The remaining20 register refusals are the unresolved physical entry-parameter
class; no identical complete-caller replay is planned. Coverage definitions
are unchanged, and common measurement receives the per-entry test verdicts.
This focused rejected cohort supplies no whole-image regression guarantee.

Compiler61s plus class283s; actual12GiB from20 declared, sampled
PSS1370826752bytes, no excess. The previously completed extraction stayed
current; no repeated eager Source refresh inflated this focused run. Full
entry/comparison/classes, preparation, completeness and queue/memory/times
evidence are committed. Raw guests remain under the run folder. No workload
boot, Native or AOT image build occurred. Native/Source/prepared are released.

### 2026-11-17: source layout annotations blocking field descriptions

Read-only inspection of the one linked input finds actual callers for every
remaining register-refused entry. For example, path_mount loads both fields
of its declared const path object before calling the promoted interface.
The retained source record carries bpf:abi-align:8. pointerField rejects all
record annotations, so it discards this exact field evidence. The problem is
its treatment of physical layout metadata, not missing callers.

The callback-owner reader already distinguishes ABI alignment from semantic
qualifiers. Factor that existing interpretation into unit_types and reuse it
in pointer/fragment descriptions, keeping the annotations themselves. Valid
physical alignment tags permit reading the original source layout; semantic
or malformed tags keep their previous unresolved behavior. Trust, lifetime,
extent and permissions are not inferred from the alignment metadata.

910 source893b5a7183 passes the existing host fixture with plain and ABI8
records, source-fragment and actual caller-field types, retained original ABI,
identical body/call operands and idempotence. Mixed semantic annotations,
malformed ABI3 and unknown incoming leaves stay unresolved. Existing import
fixture ends25 cases/zero errors. Actual8GiB, PSS458375168bytes; host evidence
only, with no new guest passes until the focused class load.

An existing full units producer is still writing the canonical products:
make PIDs1377683/1374669, with output in /var/tmp/units2.log. It is outside
the queue and must finish before another Source writer. The next queued
pipeline waits for those observed exact producer processes with GNU tail,
retains their raw log, then refreshes shared tools/Source and loads only the
20 residual entries. The owner receives the resource dependency; the running
producer is left intact. No new lock, admission gate, Native image, compiler
check, test node or measurement-definition change is introduced.

### 2026-11-17: ABI-layout field-description focused result

911 finishes20/20 real normal-load entry verdicts, all15 retained batch labels
complete and0 missing/incomplete/infrastructure outcomes. Captured Native
remains kernelc6acd9425e7214a1b87b20c874a5aae75701b7fa from owner891, image
5010432/mtime_ns1794894843944256681, frozen6144MiB/3loads/60CPU seconds/
2048batch/600timeout. Requested sourcef09566c78d preceded the resource wait;
the actual tool-refresh log records mainbd5f9403e1/kernelc6acd9425.

| Outcome | Selected baseline909 | Focused911 |
| --- | ---: | ---: |
| Verified | 0 | 5 |
| Register initialization refusal | 20 | 6 |
| Memory bounds refusal | 0 | 3 |
| Pointer provenance refusal | 0 | 3 |
| Offset bounds refusal | 0 | 2 |
| CPU budget exceeded | 0 | 1 |

The five new passes are bpf_mprog_tuple_put,do_move_mount,sane_fdtable_size,
inet_lhash2_bucket_sk andskb_clone_fraglist. Eight entries advance to deeper
pointer/bounds refusals; aot_address_name exceeds60CPU seconds. These nine
are trusted labels, not additional passes. Six entry-register cases remain
and require source/lowered/package description comparison before another fix.
This confirms that ABI alignment annotations blocked real caller field types;
it does not establish whole-corpus regression results or headline coverage.
Common measurement receives all generated per-entry verdicts.

The pre-existing Source writer ended before the tools/class steps: resource
wait1917s, compiler refresh56s, class939s. Its10537byte raw log is retained at
raw/source-writer-register-layout-annotated-fields-20261117.log. Actual12GiB
from20 declared, sampled PSS12216187904bytes below12884901888 limit. Summed
RSS includes shared forked Source pages and is not private memory. Generated
entry/comparison/class/preparation/completeness, actual tools log and queue/
memory/times evidence are committed. No process was killed; Native/Source/
prepared are released. No Native/AOT image or workload boot was built.

The remaining six physical-entry mismatches are present in Source, lowered IR
and loaded IR alike. One observed caller passes a PHI leaf produced by an
ordinary allocator call with an existing whole-value C pointer debug binding.
The existing source-description reader retained the pointee object but ignored
that call result when tracing incoming argument values. Source3f97a364b9 retains
its exact full pointer DI description alongside the object binding and reuses
it for ordinary call results. It infers no type from allocator names or sizes,
and preserves source instructions, call operands and logical source ABI.

| Focused control | Result |
| --- | --- |
| Existing typed ordinary-call C description | Recovered physical pointer description |
| Missing or conflicting C descriptions | Unresolved |
| Inline assembly or marked KOperation result | Unresolved |
| Original annotation, hidden-result, variadic and continuation controls | Pass |
| Existing compiler import fixture | 25 cases, zero errors |

Actual host job915/trial1794911847997277712 completed at10:39:59 UTC in13s,
with8GiB budget and481898496-byte sampled PSS. Pipeline actual main2d0225d273,
kernel source4e83a3af00508e09bbbed8a8ad24f9d4067a3ec0. The original queued
host916 and owner census915 were removed before execution; their requests
remain raw, and the numeric IDs were reused. These controls claim no guest
admission gain. The sole Native image remains thec6ac build used by911;
subsequent focused loads must record the actual base if the owner replaces it.
Measurement definitions and frozen class-load settings are unchanged.

The completed917 census on Native4e83 contains seven register-initialization
entry refusals, collected by the common class mechanism in job928 without
another guest. All six remaining911 entries are present; one additional entry
now belongs to the same failure class. This replaces the historical six-entry
selection for the queued source fix with the complete current failure class.

| Current917 register diagnostic | Entries |
| --- | ---: |
| R3 not initialized | 3 |
| R2 not initialized | 2 |
| R4 not initialized | 1 |
| R5 not initialized | 1 |
| R12 not initialized | 0 |

All seven collected rows are rejected; no entry is missing. These are scoped
entry-program diagnostics, not the common measurement's headline definition
count. Collector928 took5s with no new load. Native4e83 is the same base for
this baseline and the queued compiler comparison; the full census used four
load workers while the focused loader retains its three-worker setting.

Original921 never ran because readers918-920 failed before starting a guest:
their declared20GiB budgets were clipped to7GiB. VERIFIED recovered them as
sequential heavy jobs923-925 and recovered the register job as926, followed by
Native927. The queued926 command keeps its existing mechanism and frozen
settings; only its two input paths move to the seven-row current baseline.
The original request remains in the report beside the updated request.

The per-entry verdict-label table retains all seven definitions as trusted,
using the common collector's actual normal-load refusals. It changes no image
or compiled definition. VERIFIED receives these rows for the common definition
join; the table itself makes no whole-image coverage claim. The queued926
request was atomically updated after confirming it was still queued, had no
worker log and still matched the preserved original request. Only the two
cohort input paths changed; Native927 still depends on926.

Actual926 completed all seven normal-load verdicts on the same4e83 Native
as baseline917. All seven retain the same register-initialization refusal;
zero new entries are verified, and their labels remain trusted. The six batch
labels are complete with zero missing, infrastructure, incomplete or budget
rows. R12 refusals remain zero. This execution disproves the proposed source
repair's admission gain on the current class; the host fixture alone was
insufficient production evidence.

The tools refresh took49s and the focused class667s. Actual tools revision
73c21f85b5, checked-out kernel source8be76251, and measured Native4e83 are
recorded separately. The image identity stayed5014528bytes withmtime_ns
1794912945999830979. Sampled PSS12449052672bytes stayed below the actual15GiB
job budget; summed fork-shared RSS is not a private-memory charge. The queued
Native927 began only after926 completed. No identical class replay follows;
the next step must identify an additional cause in actual caller/type data.

The next concrete source cause is an allocation with both a caller-local
complete-record debug binding and inline list-helper first-member bindings.
In the actual caller, the complete record is256bits and its first embedded
list record128bits at offset zero. The old map marks these distinct, legitimate
views as a conflict, losing the later field pointer descriptions. Ordinary
call-result support alone could not recover those fields.

Sourceb4ae6d68fd visits caller-local bindings before inline bindings. An inline
view leaves the caller's original complete C description intact only when the
existing embeddedObject matcher establishes that exact zero-offset subobject.
Unrelated inline types and conflicting caller-local descriptions remain
unresolved. The original pointer DI and annotations remain; no source
instruction, call operand, compiled definition or runtime operation changes.

Host930 completed the existing15-mode fixture in10s on sourceb4ae6d68fd,
kernel source6f62d6e8f,4GiB budget and465930240-byte PSS. Added controls cover
exact embedded views, wrong member offset/type, conflicting caller-local views,
debug-order independence and the existing inline-only fallback. All original
controls and25 compiler import cases pass. This is host evidence; actual new
admission remains pending a focused seven-entry load after Native929.

Actual931 completed seven normal-load rows with all seven unchanged register
refusals and zero new verified entries. All labels remain trusted; R12 remains
zero. No row is missing, incomplete, infrastructure or over budget. The tools
refresh took58s and the class732s. Actual main940a9b6b74, Native6f62d6e8f with
image5014528bytes/mtime_ns1794938872965285383, and15GiB actual budget are
recorded; PSS12547694592bytes stayed within that budget. Baseline926 used4e83,
so this comparison also includes the declared Native change.

The full caller inventory reveals why the caller-local prefix repair remains
insufficient: another caller contains the complete record in one inline frame
and its list-head view in a deeper inline frame. Both were classified as
inline fallback and still conflict. The next repair must reconcile actual
ancestor inline activations, with unrelated or sibling views unresolved.
Before another guest, the existing product inventory mode will exercise the
complete Native module and show which source projections actually succeed.

Product inventory932 succeeded on the complete canonical Native module. The
current seven-entry cohort join shows add_tracer_options now projects its two
missing pointer inputs; the other six remain unresolved. This is evidence
that the actual all-caller source context, rather than only the synthetic
fixture, reaches the repair. It establishes no normal-load admission.

The existing19-mode fixture passed14s, shared tools refreshed50s, and product
inventory took25s. Actual9GiB budget/PSS2404231168bytes. Raw full inventory
remains in the store; the seven-row join and projection log are committed.
The reader had ignored --jobs=16 whenever inventory mode was set. Removing
that exclusion uses its existing fork/shard implementation; the existing
inventory fixture now requests two workers. A parallel product inventory
must retain the actual projection before the focused guest class proceeds.

Parallel inventory935 produced16 manifests containing exactly the same31,690
function inventory rows as the serial inventory. The real all-caller pointer
projection for add_tracer_options remains present with both missing slots
recovered. The other six current register entries remain unresolved at this
source step. Tools took55s and inventory25s; actual14GiB budget and
2382021632-byte PSS. These are source-analysis controls, not verifier verdicts.

VERIFIED started full census934 while this read-only inventory ran. Its
Native/package pipeline owns the current base and prepared inputs. No second
Source or prepared writer is submitted beside it. Once its actual source
refresh and guest rows exist, the seven-entry cohort will be collected from
that common run; a focused reprepare is needed only if that run omitted the
new source projections. The latest actual seven normal-load labels remain
trusted until a new guest result establishes otherwise.

Completed census934 supplies the next real seven-entry outcome: six retain
register-initialization refusals and add_tracer_options is incomplete after
its load worker ended with signal9. None is verified. All seven labels remain
trusted; the incomplete entry is neither a rejection nor a budget verdict.
Common collector937 matches all seven without another guest.

The ancestor repair is present throughout the actual product: the Source,
lowered and load IR each have four debug type entries for three physical
arguments. This removes metadata loss as the explanation for the incomplete
load. The list-head view belongs to the caller's allocation prefix; the third
physical input is a tracer_flags pointer. Source type projection is not a
completed verifier proof.

Common collector938 selects the whole current934 register class: eight
rejected entries, zero R12 refusals. It contains six historic entries plus
two newly reached register refusals. This is a scoped diagnostic cohort,
not the common measurement's headline definition count. The measured Native
is6f62d6e8f, image5014528bytes/mtime_ns1794941210014311661; the newer kernel
checkout belongs to the queued Native936 and does not relabel these rows.
Both collectors are read-only4GiB jobs. The next focused run keeps the frozen
loader settings and the complete historic seven-entry cohort to seek a
finished verdict for the worker-loss entry; it changes no benchmark budget.

Each collector took2s. Its cohort file records selection-command defaults, not a new guest experiment: the source934 batch command specifies6144MiB, four load workers and60CPU seconds. Those actual guest settings describe the collected rows. The focused recovery retains6144MiB/three workers/60CPU seconds and states the concurrency difference.

Frozen recovery940 completed all seven normal-load outcomes. Six retain their
register-initialization refusals; add_tracer_options reaches the60CPU-second
load budget. It is budget_exceeded, neither verified nor rejected. No entry
is missing, incomplete or infrastructure. All seven labels remain trusted;
new verified count is zero. The immediate934 comparison records that entry's
transition from incomplete worker loss to a definite budget stop.

Binding refresh took550s and focused loading132s. Actual13GiB budget and
3059465216-byte PSS stayed within the limit. Source definitions and compiler
code were reused; only existing Native bindings/pools were refreshed. Measured
Native9472e7947 has image5014528bytes/mtime_ns1794961183027164015. Baseline934
used6f62 and four load workers; recovery uses the frozen three-worker setting,
so this result does not isolate a single causal resource change. It does
resolve the prior missing verdict category without increasing its CPU budget.
No identical recovery is queued. Further work targets an observed source-ABI
cause in the remaining register class or the existing budget class, retaining
the frozen measurement definitions and label rules.

The remaining percpu_modalloc caller exposes a distinct source-description
conflict: module_section_image_alloc names the same allocation as both the
complete module_section_image and its zero-offset module member in one source
activation. The call already carries dereferenceable_or_null(1472), matching
the complete record. The old map discarded that complete description and
therefore could not type the subsequently loaded sechdrs pointer.

Source f1c87789b7 reuses that existing call-result extent plus the exact embedded
subobject matcher to reconcile these same-activation views in either order.
Insufficient extent, unrelated fields, sibling activations and absent evidence
remain unresolved. This changes source descriptions only; it adds no bound,
permission, executable instruction or runtime/verifier check.

| Job941 diagnostic | Result | Seconds |
| --- | --- | --- |
| Existing compiler fixture,24 modes | pass |16|
| Shared tools refresh | pass |54|
| Complete Native product inventory,16 shards | percpu_modalloc projects1 pointer |35|

Actual memory was15GiB, peak sampled PSS4683987968bytes. The full Native
inventory establishes that the real caller evidence now projects the missing
physical pointer; it supplies no guest acceptance or new verified definition.
All eight current register-class labels remain trusted pending focused loads.
Kernel source is9472e7947; Native is the existing939 image. Next the common
Source pipeline and whole current eight-entry class will run with the frozen
6144MiB/three-worker/60CPU settings. Measurement definitions stay unchanged.

Initial class job943 was stopped during units.mk memory scanning when owner
Native942 appeared in the other queue group. No extraction or guest had begun;
Source index retained its November17 18:58 timestamp and all listed job
processes were reaped. Its cancelled receipt is retained, with no verdict
claimed. The replacement is explicitly ordered after942 and will record its
actual new image identity;941's source projection used the prior9472 input.
Before any extraction,53 Source inventory/log/index files(62408642bytes) were
preserved in raw/kops-source-extraction-934-20261118, without bitcode copies.

Focused944 completed all8 normal-load outcomes in800s on the successful942
Native cdda6bfb9, image5014528bytes/mtime_ns1794965322322308965. All8 remain
rejected/trusted: register_initialization falls from8 to6, while2 entries
advance to offset_bounds(R8 unbounded memory access). They are percpu_modalloc
and its caller module_section_image_alloc; neither is verified. No entry is
missing, incomplete, budget_exceeded or infrastructure, and no R12 refusal
appears in this scoped cohort.

The missing percpu pointer description now reaches Source, lowered and load
IR: each has4 debug type entries for3 physical inputs. This is the observed
class change, not a new definition-level proof. Existing Source extraction
changed3763units after the new Native, so comparison with934 is explicitly
across bases6f62→cdda and full4 versus focused3 load workers. Source-only
causality and whole-configuration coverage are not inferred. Actual15GiB
budget, peak sampled PSS12589171712bytes, stayed within its limit.

All per-entry verdict labels and class transitions are published. Native and
prepared resources are released after944. VERIFIED receives the2 bounds
outcomes; next Source diagnosis covers the6 remaining register refusals.
Measurement definitions and frozen6144/3/60/2048/600 settings stay unchanged.

The remaining do_mount_setattr source projection failed at its second caller:
file.f_path is an anonymous union of a const path and its mutable __f_path.
Both views describe the same vfsmount and dentry pointer slots; the prior
field lookup skipped every union. Source5a59a3e96e recursively reuses the
existing lookup for every view and keeps a description only when all views
supply the same complete pointer type. It chooses no active member and adds
no pointer authority, executable operation or runtime/verifier check.

Job946, after successful Native945, passed the existing26-mode fixture in11s,
refreshed shared tools in51s and completed the product's full Native inventory
with16 shards in25s. Actual15GiB budget and sampled PSS2404921344bytes stayed
within the limit. The real do_mount_setattr now projects2 pointer inputs;
the automatic six-entry remaining register cohort has1 projected entry.
The conflicting pointer-view control remains unresolved. This establishes
source-layout recovery, with no guest verdict or new verified definition.

The next focused load covers all6 remaining register refusals from944.
Its new Native is945's28a07c914, while944 used cdda6bfb9; the base change will
be captioned. Frozen6144MiB/3workers/60CPU/2048batch/600timeout and measurement
definitions stay unchanged.

Focused947 completed all6 normal-load rows in872s. None verifies; all remain
trusted. Five retain register_initialization refusals and do_mount_setattr
advances to pointer_provenance at instruction73: R1 invalid memory access
through an untrusted nullable pointer. No row is missing, incomplete,
budget_exceeded or infrastructure, and this cohort has no R12 refusal.

The recovered do_mount signature now has4 debug type entries for3 physical
parameters in Source, lowered and load IR. The measured image is945's
28a07c914,5014528bytes/mtime_ns1794967526237030096; baseline944 used cdda6bfb9,
with the same focused three-worker setting. Extraction changed3744units
after that Native update, so these observations do not isolate Source-only
causality. Actual15GiB budget and sampled PSS12396042240bytes stayed within
the limit. All per-entry labels and transitions are published.

VERIFIED receives the new pointer-provenance outcome. Owner census949
started after947 and now holds Native, Source, prepared inputs and compiler
products. Further KOPS diagnosis is read-only during that run; the whole
configuration result remains the common measurement's responsibility.
Frozen6144/3/60/2048/600 settings and measurement definitions are unchanged.

Read-only diagnosis during949 identifies a concrete unhandled path in the
remaining register class. ext4_xattr_set_handle has7 physical arguments and
8 matching source signature entries. Its fifth argument is the whole
source variable value(const void pointer), described at that exact SSA
argument with an empty expression and source argument number5. Both actual
calls to ext4_xattr_value_same forward that argument directly.

The existing recovery skips public Argument values and also drops a whole
const void pointer when its pointee description is null. Thus it cannot use
this already described physical value. The saved evidence records the exact
signature, witness and both call sites. This is a source diagnosis, with no
new projection or proof executed. A candidate generic repair would reuse an
identified whole source formal only when its scope, physical slot and full
existing signature agree, sharing the existing parameterTypeMatches helper.
An opaque pointer would retain zero extent and gain no memory authority.
No implementation or additional guest is started during owner census949.
