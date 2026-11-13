# Native-sequence opcode proofs, 2026-11-13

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
