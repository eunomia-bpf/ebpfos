# Rung-1 verifier rejection causes by cohort

## Question and setup

The maintainer corrected the baseline: the November 1 01:50 image predates
the rung-1 pass. The passing cohort is **Native49/AOT51**, measured by NUMS as
**2,042 verified C definitions out of 21,236**. The older image's 849 verified /
20,585 trusted / 461 native partition is historical and uses a different
counting cohort. It is not the passing-image rejection distribution.

The older-cohort table below retains the November 1 01:50 data. The earlier 841- and 191-function
class transitions in this report compare that older cohort with Native49;
they are not new gains over the passing image. Current-cohort distribution
and new generic fixes must start from the passing Native49/AOT51 records.
Exact old paths and joins remain in [config.json](config.json).

For the older cohort, both final tier pages are required: their recorded partition is 849 verified, 20,585 trusted and 461 native. The export manifest has 802 verified and 20,583 trusted entries because aliases can share one exported body. Each final trusted row is associated with its actual exported body and the owning entry load, including compiler-created subprograms. All 20,585 rows have a recorded root rejection; none is inferred from EACCES alone. A subprogram inherits its containing program load rejection; that is not an independently checked failure in the subprogram.

The shared stateless parser ignores optional native-contract diagnostics when a later terminal diagnostic exists. Verifier statistics delimit the log before stderr for subsequent loads. The baseline log level was 4; missing instruction indices remain unknown. Fresh exports make the unchanged original level-4 load first. Only after a rejection, a diagnostic retry requests level 5 for that rejected entry and retains the rotating instruction tail, original errno, root identity, terminal cause and class in every trusted manifest entry. The diagnostic retry never owns the tier verdict; entries with no detailed diagnostic retain their recorded level-4 evidence. Tier selection and the typed-store rule are unchanged.

## Passing cohort distribution (Native49/AOT51)

NUMS records 21,236 canonical C definitions: 2,042 verified and **19,194
trusted**. All 21,236 names join the passing export manifest with matching
tiers. Each trusted row then joins its exported entry slot, owning root,
recorded load errno and exactly one retained rejection. No association is
missing or ambiguous. These are the original passing-image loads, including
logs restored from its recorded export cache; no export or measurement is
rerun to make this table. Level-4 instruction positions remain unknown.

[results.csv](results.csv) now holds this passing-cohort table. The older
20,585-row table is preserved as [older-results.csv](older-results.csv).
NUMS C-definition identities are snapshotted under verify-inputs; the 37
retained diagnostic files and exact joins are named in config.json.

| Class | Count | Example function | Example message |
| --- | ---: | --- | --- |
| native_sequence | 4956 | `bpf_for_each_array_elem` | native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |
| native_call_contract | 4887 | `bpf_free_backedges` | native function bpf_free_verifier_state requires a complete memory contract |
| pointer_provenance | 3471 | `bpf_for_each_map_elem` | R1 invalid mem access 'scalar' |
| native_variadic_abi | 2638 | `bpf_fmt_stack_mask` | The function snprintf with variable args is unsupported. |
| btf_prototype | 1753 | `bpf_get_branch_snapshot` | failed to find BTF for kernel function |
| memory_bounds | 480 | `bpf_insn_array_adjust` | access beyond struct bpf_map at off 340 size 4 |
| no_diagnostic | 258 | `bpf_get_perf_event_read_value_proto` | no terminating verifier diagnostic |
| memory_write_authority | 146 | `bpf_free_kfunc_btf_tab` | pointer store: destination is not writable |
| offset_bounds | 131 | `bpf_mark_subprog_exc_cb` | value -1580547964928 makes untrusted_ptr_ pointer be out of bounds |
| btf_metadata | 105 | `bpf_loop` | callx requires a non-NULL trusted BTF function pointer |
| return_abi | 66 | `bpf_iter_num_next` | At subprogram exit R0 is not a scalar result (mem) |
| verifier_limit | 61 | `bpf_jit_fill_hole_with_zero` | BPF program is too large. Processed 32000001 insn |
| register_initialization | 61 | `bpf_log` | R3 !read_ok |
| loop_bound | 55 | `bpf_link_inc_not_zero` | infinite loop detected at insn 10 |
| call_structure | 48 | `bpf_native_classes` | recursive call from bpf_native_classes() to bpf_native_classes() |
| program_context | 42 | `bpf_raw_tp_link_attach` | program must be sleepable to call sleepable kfunc strncpy_from_user |
| native_argument_width | 15 | `emit_store_stack_imm64` | R3 native input has only its low 32 bits initialized |
| ownership | 10 | `fwnode_get_child_node_count` | R1 must be referenced or trusted |
| stack | 4 | `ip4_string` | invalid size of register spill |
| pointer_member_access | 4 | `match_device` | cannot access ptr member name with moff 0 in struct pnp_driver with off 0 size 1 |
| field_authority | 2 | `acpi_os_name_setup` | kernel global store lacks source authority: write:kernel_global:acpi_os_name:0:1 |
| memory_alignment | 1 | `fwnode_init_without_drv` | misaligned access off (0x0; 0xffffffffffffffff)+56 size 4 |

The shared parser now also recognizes Boolean-return, partial native-argument
width, global-store span/authority and declared-field diagnostics. These
messages were previously hidden behind optional contract notes or classified
other. The existing focused tests were extended without adding a test; all
26 focused tests pass. Every row above retains its actual passing-load errno
and raw diagnostic source. The largest current class is native_sequence
(4,956); native-call contracts follow at 4,887. These counts determine the
next fix, rather than the older cohort's register-initialization distribution.

## Current generic fix: typed current-task reads

The largest passing-cohort class is native_sequence (4,956). Its source
inventory contains many GS reads, but an opcode spelling alone is insufficient
for verification. The existing stock current-task model already compares the
complete native helper body, decoded MC operands, storage symbol, effects and
complete task_struct pointer layout. It was reachable only through optional
NativeSet selection, and its per-TU lookup did not find the retained linked IR.
Late .ksyms binding also exposed synthetic loader debug types while the original
source descriptions were already retained in metadata.

The shared normal TypeRecovery path now consumes that existing proof. Helper
lookup follows the canonical image and its existing link.json native_ir when
the per-TU provider has been retired. It materializes only the helper body.
Source descriptions prefer the saved source witness, including an explicitly
empty witness. A bound source declaration must match the native BTF VAR and
complete pointer type; an owned native definition can provide the reference.
The complete MC/body/effect checks remain. Unsupported variants retain their
assembly for the compiler/verifier/JIT decision. The typed-store rule and tier
selection are unchanged; no source function receives an annotation.

The focused cold export uses four members of the current class, identical
Native49 IR/kernel/backend and a common captured compiler SDK. The before/after
compiler difference is this generic source/type/helper-discovery repair.

| Focused current-class set | Functions | Verified | Trusted | Native |
| --- | ---: | ---: | ---: | ---: |
| Before repair | 4 | 0 | 4 | 0 |
| After repair | 4 | 1 | 3 | 0 |

[current-sequence-focused.csv](current-sequence-focused.csv) retains individual
verdicts. bpf_get_current_pid_tgid verifies. Two pointer-return examples clear
the native-sequence failure and encounter a return_abi rejection; the raw-CPU
negative control retains native_sequence. The exported current-task code uses
the existing inlined helper operation, with no ordinary helper call or added
runtime check. These four results establish the repair; they are not a count
for all 4,956 class members or an update to NUMS's six numbers.

Focused validation passes 202 initializer/source-debug assertions, 37 pointer
proof/discovery controls, 11 scalar-reader controls, and real KVM execution:
256 compiled PID observations match, with 256 separate native observations.
The original-priority unit fails before the source-debug repair. Raw logs and
manifests are named in config.json. No new pytest/lit test was added.

The complete paired comparison now covers **all 4,956** current-class C
definitions, joined by exact original source ID/name across the linked module
and three non-LTO boot definitions. All compile and package in both arms.
Every selected name joins each final manifest: none is absent or ambiguous.
Both exports load on the same frozen Native49 kernel, use the same v6 backend,
and differ in the recorded compiler repair. The common compiler SDK is newer
than the historical passing export; the fresh before arm isolates that drift.

| Full current-class export | Functions | Verified | Trusted | Native |
| --- | ---: | ---: | ---: | ---: |
| Fresh before | 4,956 | 0 | 4,956 | 0 |
| Fresh after | 4,956 | 14 | 4,942 | 0 |

[current-class-results.csv](current-class-results.csv) records the totals and
[current-sequence-transitions.csv](current-sequence-transitions.csv) retains
every function. Native-sequence rejection falls from 4,956 to **4,026**: 930
roots clear it, with **14 becoming verified** and 916 encountering later
barriers. Examples include arch_align_stack, gup_signal_pending,
randomize_stack_top, vma_is_stack_for_current and irqentry_enter. The remaining
causes are explicit in [current-sequence-after-causes.csv](current-sequence-after-causes.csv):
507 pointer-provenance, 271 native-call-contract, 52 field-authority and other
smaller classes follow the remaining 4,026 native-sequence rejections.
No function moves to native. This is a class-only result, not a new whole-image
pass or a change to NUMS's six numbers.

The complete run survived resource interruptions. An early attempt read an
unfinished extraction manifest and was discarded. Four later commands returned
124 during memory pressure; all four passed on retry and remain in the final
4,956. The November 2 19:17-23:57 build pause, a DNS/SSH interruption and a
subsequent Coder-agent disconnect are not counted as verifier failures. The
same Running Workspace Pod and PVC were preserved; checks continued through
its existing Kubernetes exec path via um760/g10 while startup completed.

A compact native-provider artifact removes repeated whole-image IR parsing:
existing llvm-extract/strip passes retain the same helper body and storage
binding. A control produces byte-identical transformed bitcode with full IR
and that provider. It changes neither the running image/BTF nor function
selection. Rebuildable owned outputs were retired under the maintainer's cleanup
authorization: 2,207,699,060 bytes initially and 1,499,691,864 bytes after the
invalid partial attempt. Analysis, CSVs, receipts, rejection logs and the
protected passing/rung-2 inputs were retained.

After publishing the comparison, 71,408 further owned regenerable files were
retired (31,407,772,346 logical bytes; hard links mean this is not physical
space reclaimed). The volume then had 68 GB free. The after lowered IR and
prepared load IR/BPF objects, test kernel vmlinux/bzImage, rejection logs,
reports and receipts remain. The small captured compiler SDK is retained under
/workspaces/verify-inputs/native-sequence-current/compiler-sources. Protected passing/rung-2 inputs were untouched.

### Symbolic helper addresses before image promotion

Fresh native-object inspection found an additional emission defect. Stock
helper inlining generated an ordinary MOV immediate for current_task (and
cpu_number), so AOT export froze its live address. Native49 current_task is at
0xffffffff81da5020, while the passing AOT51 symbol is at 0xffffffff8240c020.
A verified load on Native49 alone therefore cannot approve rebasing that
object into another image.

The kernel fixup now uses the existing symbolic LD_IMM64 encoding for these
kernel-owned address operands. Final pseudo conversion runs for every program,
including helper-only programs without maps or external BTF. The existing AOT
JIT then emits ordinary ELF relocations. No new verifier permission, store rule,
source annotation, ordinary helper call or runtime check is introduced.

[helper-address-results.csv](helper-address-results.csv) records the focused
KVM comparison: one verified program in each arm, successful execution before
and after export in both, and **0 to 2 correctly bound helper data symbols**.
The task relocation may use const_current_task, an actual alias of current_task;
the control discovers equivalent storage from the guest's kallsyms rather than
requiring one symbol spelling. Three focused host ELF tests pass; kernel style
validation reports zero errors/warnings. The existing KVM test is extended,
without adding a pytest/lit test. Its unrelated smoke program fails to load
with EINVAL on both kernels in this setup; the focused helper load, execution,
export and relocation checks pass separately.

The address repair is tested on a separately built current kernel with matching
configuration and shared-source drafts. It is not substituted into the frozen
Native49 cohort comparison. Old-Native49 class objects still carry the old
emitter's embedded helper addresses and must not be promoted as a newly linked
passing image; image production must use the fixed emitter. The current passing
record remains Native49/AOT51, 2,042 of 21,236 as measured by NUMS.

## Older cohort distribution (November 1 01:50; before the pass)

| Class | Count | Example function | Example message |
| --- | ---: | --- | --- |
| register_initialization | 5669 | `bin2hex` | R3 !read_ok |
| native_sequence | 5079 | `bpf_map_put` | native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |
| native_variadic_abi | 2802 | `bpf_patch_insn_data` | The function bpf_verifier_log_write with variable args is unsupported. |
| program_context | 1957 | `bpf_prog_stream_init` | invalid bpf_context access off=80 size=8 |
| native_call_contract | 1841 | `bpf_map_area_alloc` | native function __bpf_map_area_alloc requires a complete memory contract |
| pointer_provenance | 1569 | `bpf_get_file_flag` | R1 32-bit pointer arithmetic prohibited |
| btf_prototype | 831 | `bpf_check_uarg_tail_zero` | Arg#0 type STRUCT in bpf_check_uarg_tail_zero() is not supported yet. |
| context_memory_contract | 617 | `bpf_free_kfunc_btf_tab` | eBPFOS component context range crosses a forbidden or differently-permissioned region |
| no_diagnostic | 62 | `bpf_stream_stage_printk` | no terminating verifier diagnostic |
| call_structure | 42 | `pci_bus_add_devices` | recursive call from pci_bus_add_devices() to pci_bus_add_devices() |
| scalar_argument | 35 | `int_sqrt` | R1 is not a scalar |
| memory_bounds | 32 | `bpf_iter_map_fill_link_info` | access beyond struct bpf_iter_aux_info at off 84 size 4 |
| field_authority | 11 | `bpf_link_cleanup` | pointer store: field authority missing for func#0 type=28559 off=24 size=8 |
| pointer_member_access | 9 | `xas_init_marks` | cannot access ptr member xa with moff 0 in struct xa_state with off 4 size 4 |
| memory_write_authority | 7 | `bpf_link_inc_not_zero` | BPF_ATOMIC stores into R1 ctx is not allowed |
| stack | 7 | `acpi_map_cpuid` | invalid size of register spill |
| btf_metadata | 4 | `parse_monolithic_mount_data` | callx requires a non-NULL function pointer loaded from a trusted BTF field |
| memory_alignment | 4 | `acpi_pci_choose_state` | misaligned context access off 0+149 size 2 |
| attachment | 4 | `__x64_sys_exit` | Attaching fexit/fsession/fmod_ret to __noreturn function '__x64_sys_exit' is rejected. |
| loop_bound | 2 | `__get_random_u32_below` | infinite loop detected at insn 12 |
| offset_bounds | 1 | `put_callchain_entry` | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22c00; 0x3ff) |

## Validation and limits

The final diagnostic implementation passes 55 focused host checks (export, cache, source obligations and diagnostic parsing; 55 unrelated checks deselected), then the real KVM cache control passes in 71.39 seconds. The four roots contain two accepted programs and two rejected programs. An accepted program has 140,002 instructions; requesting detailed logs during the deciding load can exhaust the buffer even though its proof succeeds. The final implementation retains the original stats-only load for the verdict and requests instruction logs only after a rejection. The long rejected control also has over 140,000 instructions, retains original verified_error -13, and preserves a failure instruction beyond 140,000 through CSV and cold/warm cache replay. Cold export emits all four objects; warm reordered export reuses them without another boot. No rejected body is executed.

Earlier recorded controls tested buffer growth and a 10,000-instruction rejected body. They are superseded by the rejection-only diagnostic retry and the final 140,000-instruction rejected control. The first frame fixture lacked compiler-derived trusted frame metadata and failed; the corrected fixture uses the existing LLVM stack-size metadata path. Raw results, including failed attempts, remain under `results/verify-2026-11-02/`; final checks are `original-verdict-unit.log` and `export-original-verdict-saturated-kvm.log`.

The table is a complete first-terminal-cause partition, not proof that removing that cause will verify every affected function. Original stats-only logs can lack any terminal diagnostic; those rows remain explicitly no_diagnostic. Raw association records are retained under `/workspaces/verify-inputs/rung1-recorded/`. This step runs no whole-image export or NUMS measurement.

## Entry mechanism

The register_initialization class comes first. A focused level-5 replay shows the old image entering ordinary C functions with R1=ctx and uninitialized later arguments. Main already contains the generic native C-entry contract implementation; The original-config build and matched version-transition controls below distinguish mechanism evidence from an isolated causal estimate. Native byte sequences remain trusted until their actual semantics are proved; do not remove that class by weakening verification.


## Earlier replay attempts

The baseline here is the maintainer's exact old artifact path, not the later
Native49/AOT51 cohort retained under VERIFIER-inputs. No newer cohort replaces
the table's baseline. A new main-kernel build matches the old source
configuration after preserving the old disabled entry-link feature.

The existing generic C-entry implementation is present on main already
(kernel 953da4cd2 and subsequent repairs). Three original roots replayed from
the retained pre-pool objects give one verified root and two later pointer
rejections, rather than their former register-initialization errors. This
confirms a mechanism; it is not a complete 5,669-function class result.

The first full class replay did not complete: retained compiled.o files
precede the production constant-pool re-emission, and the new native image
does not supply their old private extern names. No such load failure is
classified native or credited as a verifier rejection. The selected lowered LLVM was restored from the retained archive through the existing shared census and prepare_image_inputs path. These attempts remain historical; the completed matched replay below supplies the final class result. The three-root packaging
control has completed a fresh KVM export through that path.


## Matched version-transition replay

The later Native49 image has matching prepared compiler inputs already retained
by the NUMS workstream. A physical copy of the 5,488 register-class root inputs and
constant pools is owned here under `/workspaces/verify-inputs/matched-register/`.
No shared owner inputs were edited. Existing source-identity tooling maps all
5,488 C roots by normalized source file, source function and compilation unit;
199 declaration lines moved and three verifier-internal helper prototypes
changed. This is a version-transition replay, not an isolated same-image causal
comparison or a replacement of the old six numbers. New compiler-created helper
rows require their actual exported identities; a verified root cannot by itself
credit an absent helper.

The first 2,048-root batch of `matched-register-2048` reached the existing
1,200-second guest timeout without a completion marker. It produced no
manifest and receives no verified credit. A previous 4,096-MiB attempt was
interrupted after an incorrect inference from quiet serial output. Read-only
QMP evidence actually showed a vCPU formatting kernel logs; the interruption
cannot establish a boot fault or a memory-size A/B result. The remaining large batches completed; the first batch was replayed through the same existing census exporter in 64-root groups and also completed. The one-root 2,048-MiB control completed, which
establishes only that control's load path.


## First completed register-class focused replay

The fixed first 64 roots in the original register-class plan were selected
before loading and exported cold through the final shared driver. They move
from 0 verified / 64 trusted to **12 verified / 52 trusted**, with no native
fallback. The actual manifest has 69 rows (12 verified / 57 trusted) because
it also exports compiler-created helpers. Root counts and manifest counts
are kept separate. The 12 newly verified roots are ordinary no-op entry
functions plus `dmi_setup`, `perf_misc_flags` and
`e820__register_nosave_regions`; the selection was the unchanged plan prefix,
not a list of known successes. Per-root old and new causes are in
[register-prefix64.csv](register-prefix64.csv).

The fresh KVM guest takes 13.22 seconds and yields all 64 load records and
69 exported manifest rows. Source/runtime changes already present on main
supply the generic C-entry repair; this workstream adds no duplicate per-function
rule or annotation. This version-transition result establishes a real
movement within the largest class, but does not isolate the contribution
of one prior kernel commit or estimate all 5,669 old function rows. The whole-class results below are now complete. Detailed output is retained in
`results/verify-2026-11-02/matched-register-prefix64/` and
`/workspaces/verify-inputs/matched-register/prefix64-export/`.

Superseded legacy reconstruction inputs have been retired after preserving
the original archive, mappings and successful three-root control. Three
control source symlinks were materialized before deletion; active process
arguments were checked. The receipt is
`results/verify-2026-11-02/input-retirement.json`. No shared workstream inputs were
deleted.


## Next fixable class: program context

The two larger remaining classes are not erased: native x86 sequences still
require their actual semantics to be verified, and native variadic calls need
an actual ABI/effect contract. Neither gets a privileged acceptance rule.
The next class addressed by the existing generic C-entry mechanism is
`program_context` (1,957 old function rows / 1,918 roots). All 1,918 C roots
have a unique normalized declaration match in the retained matched inputs.

The fixed first 64 roots in their unchanged prepared plan move from
0 verified / 64 trusted to **5 verified / 59 trusted**, with no native fallback.
The actual export has 68 manifest rows (5 verified / 63 trusted, including
helpers). The 13.67-second cold KVM export verifies `context_equiv`,
`filemap_check_errors`, `perf_mmap_pfn_mkwrite`,
`perf_event__id_header_size` and `perf_event_itrace_started`.
[context-prefix64.csv](context-prefix64.csv) records every root's before and
after cause. This is the same explicit version-transition control as the
register cohort, not an isolated causal estimate or a full-class count.
Raw results are `results/verify-2026-11-02/matched-context-prefix64/`;
owned inputs and actual objects are `/workspaces/verify-inputs/matched-context/`.


The focused replay exposed a detailed indirect-call diagnostic omitted by the
terminal parser: `callx requires a non-NULL trusted BTF function pointer`.
The shared parser now records that actual cause and instruction 6 for
`perf_log_throttle` instead of no_diagnostic. Both existing retained- and
trusted-pointer wordings classify as BTF metadata, ahead of the broad
BTF-prototype pattern. All 25 focused host checks pass; recollecting the two
actual cold KVM exports preserves their tiers/counts and confirms the corrected
instruction and cause without booting again. A subsequent full raw-log reparse corrects one baseline diagnostic, recorded below. The failed first test expectation is retained in raw
history; the final receipt is `callx-diagnostic-unit.log`.


A complete reparse of all 20,585 original rows with the corrected shared
parser changes exactly one cause: `parse_monolithic_mount_data` has a later
terminal `callx requires a non-NULL function pointer loaded from a trusted BTF
field`; its earlier optional UNKNOWN-reference warning is not the rejection.
The published table therefore corrects btf_prototype 832 to **831** and
btf_metadata 3 to **4**. All other 20,584 rows and all three original tiers
are unchanged. The earlier statement that the table was unchanged was
premature; `results/verify-2026-11-02/baseline-reparse.json` records the exact
correction. Validation banners also cannot be rejection text, and a new body
that fails before its first instruction cannot inherit the previous body's
instruction index. The expanded 26 focused checks pass, and these cases were
observed in actual class loads, without changing any load verdict.


## Complete register-class replay

All **5,488 roots / 5,669 original function rows** have now completed fresh
loads and identity-matched exports. Function rows move from **0 verified /
5,669 trusted** to **841 verified / 4,828 trusted**. Root programs independently
move from 0 / 5,488 to **818 verified / 4,670 trusted**. There are no native
transfers, unmatched rows or pending roots. Compiler-created helpers are
credited only when their actual exported function appears under the matched
owning root; no helper is credited merely because its root verified.

[class-results.csv](class-results.csv) contains the before/after totals and
[register-transitions.csv](register-transitions.csv) partitions the remaining
rejections: 1,856 native-call-contract, 1,524 pointer-provenance and 701
BTF-prototype rows are the largest successors. Five rows still reject for
register initialization. Cause removal is therefore not confused with safety
acceptance: only the 841 actual verified rows receive verified credit.

The two successful original large guests cover 3,440 roots; 32 complete
64-root guests cover the first 2,048 roots after its initial timeout. Every
completed batch has loads, exported objects, a manifest, timing and command
receipts. Recollection with the final parser uses those actual load outputs
and performs no new load. The detailed join is retained at
`results/verify-2026-11-02/register_initialization-transitions.csv.gz`; batch
receipts are listed in the adjacent JSON and [config.json](config.json).

This validates the existing generic entry-contract repair already present
on main. This workstream does not add a duplicate semantic rule. Source identity
is preserved by the normalized declaration join, but source/runtime versions
changed and three verifier-internal helper prototypes changed; this is not
isolated causal credit for a single patch. No all-image verified share or
NUMS number is inferred from the class result.


## Complete context-class replay

All **1,918 roots / 1,957 original function rows** have completed fresh cold
loads and identity-matched exports. Function rows move from **0 verified /
1,957 trusted** to **191 verified / 1,766 trusted**. Root programs move from
0 / 1,918 to **185 verified / 1,733 trusted**. There are no native transfers,
unmatched rows or pending roots. Thirty complete guests supply the receipts;
the final parser recollects their actual outputs without another boot.
[context-transitions.csv](context-transitions.csv) records every successor
class. Pointer provenance (731) and native-call contracts (595) dominate;
15 original rows still reject for program context.

| Original class | Original function rows | Before verified | After verified | After trusted | Native or unmatched |
| --- | ---: | ---: | ---: | ---: | ---: |
| register_initialization | 5,669 | 0 | 841 | 4,828 | 0 |
| program_context | 1,957 | 0 | 191 | 1,766 | 0 |

The two disjoint original classes account for **1,032 newly verified function
identities** in this version-transition replay. This does not update an
all-image count: original verified functions, other trusted classes, aliases
and source/runtime changes outside these cohorts have not been remeasured.
The NUMS workstream retains ownership of the six image numbers. The typed-store
rule and tier decision are unchanged, and no function-specific rule or
annotation was introduced to obtain these counts.

The remaining generic work is native memory/effect contract derivation and
pointer/range reasoning. Across these two replayed cohorts, 2,451 remaining
function rows reject for native-call contracts and 2,255 for pointer provenance.
Native x86 sequences and variadic ABI failures remain trusted until their
semantics/contracts are actually proved. No class is removed by relabeling
functions native. Raw context joins and receipts are named in config.json;
all successful class inputs remain owned under verify-inputs.
