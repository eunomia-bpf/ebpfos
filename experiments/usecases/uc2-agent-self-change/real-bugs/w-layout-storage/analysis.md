# W: aligned record storage with preserved pointer-read interfaces

## Question

Can the existing storage proofs recognize valid ABI-alignment metadata without erasing a nominal pointer-read interface, so more ordinary Linux bodies pass admission? This supporting mechanism serves E6 and the unchanged agent self-change story. The threat model is bugs, not malice.

## Setup and repair

Compiler source is captured main ded3bf342eddee9d0729afd56e47a6f923fd724b plus the owned repair. The fixed class context is Native49/AOT51; E6 separately uses fixed Native48. These are captured-current-main compiler comparisons against stated fixed kernel/verifier contexts, not a latest-main kernel composition or a whole-image coverage measurement. No tools.eval measure, image promotion, scoped publication or changed-body execution is performed.

source_pointer_storage.h and writable_byte_arguments.h reuse VERIFY's existing ImageTypes::hasOtherTypeAnnotations parser for complete record storage. Valid alignment is layout metadata; unknown/malformed/conflicting annotations, const, address spaces, complete spans, member qualifiers and closed uses retain their checks. No loaded bits gain a pointer capability. The first candidate exposed an existing overlap in boundedRecordWriterView: a checked pointee read could use numericRepresentationSpan and select a byte interface. writable_record_arguments.h now requires the fixed typed pointerSpan for that read. Numeric observations retain their separate rule, while a genuine pointee read keeps the existing nominal interface and caller checks.

The production diff is eight additions/eight deletions across three existing headers. The existing recovered-writer control changes two lines/two lines: its unchanged pointee-read IR now expects exclusion from byte-view lowering. There is no new unsafe fixture, function/type exception, parser, ABI, verifier/JIT relaxation, budget, runtime instruction or duplicate implementation.

The original Native49 full-module inventory probes every defined function's direct source formals with existing writableByteExtent(...,completeView=true) and strict writableSourceRecordArgument predicates. Initial recognition changes 275 parameter candidates in 274 roots; corrected recognition changes 234 candidates in 233 roots. Union with all original candidates and five preceding W controls is 278 unique roots, with no added roots or removed parameter keys. All original 278, including both first-candidate losses, remain tested. This is a conservative source-selected direct-formal writer-proof class: a candidate need not change the final ABI. Recovered local views and copy-only/nonwriter effects are outside this selected-class enumeration.

Every original baseline root and corrected root is freshly extracted, compiled and packaged through existing units/compile_source/census/prepare APIs. The completed unchanged baseline supplies 278 actual loads; corrected after supplies 278 actual loads, with the two regression cases first and every other root loaded once. Fixed Native49 BTF/kernel, the same original reader-bodies.bc import and matching previously captured host,pcid=off,la57=off,pti=off features are used. Original authority comes from the full original Native49 source in each compiler arm. Identical authority bytes are staged once per arm with equivalent package symlinks, without filtering or widening.

E6 freshly attempts all 206 retained C versions of 103 Linux fix pairs in each final arm, using the established --real-fixes --source-c --source-constants recipe. The unchanged completed before arm is the common baseline; corrected after uses its separate immutable SDK/profile. The common effects checker is unchanged. Each arm freshly compiles all 97 original Native bodies and derives authority from those bodies and their 97 original lowerings. Proposed bodies never supply original authority. Four existing upstream negatives are loaded unchanged on Native48 and never executed.

Raw results are results/uc2/w-numeric-07, its corrected subdirectory, results/uc2/w-numeric-07-e6-before and results/uc2/w-numeric-07-e6-corrected. Control scripts, exact commands, source diffs, all compiler rows and actual guest transcripts are retained. Actual small class packages are archived with dereferenced object bytes.

## Results

| Whole source-selected class /278 | Before | First candidate, not landed | Corrected |
| --- | ---: | ---: | ---: |
| Verified roots | 60 | 75 | 77 |
| Newly verified relative to before | - | 17 | 17 |
| Lost admissions | - | 2 | 0 |
| Leading W/write-authority refusals | 9 | 5 | 5 |

The first candidate lost avg_vruntime and __kfifo_skip_r: its byte input turned loaded addresses into scalars and their real reads refused. The corrected typed-read selection restores both; the independent two-root KVM preflight and complete class confirm this. The 17 gains are retained, including bpf_dynptr_set_null, rcu_cblist_init, rcu_segcblist_init, sg_miter_start, init_irq_alloc_info, ioapic_set_alloc_attr and callback-state initializers. class-results.csv and raw class-summary.json enumerate every root and successor.

All 278 paired executable-section sets are byte-identical. Corrected full ELF equality is 200/278; the other 78 differ in non-executable metadata. Both original class authority tables are byte-identical: 1,886,855 rows and 62,109,174 bytes each. All 27 existing host controls pass in both baseline and corrected modes, preserving instructions/logical source and no LLVM nonnull assumption. Every final class image.tsv requests verified. sha256_blocks_generic has a retained Killed loader fault without a verifier log in both arms; this is not a verifier rejection or a defect catch. The existing loop/budget, Native contract, provenance, field-width and ownership successors are retained rather than bypassed.

| E6 /103 pairs | Before | Corrected |
| --- | ---: | ---: |
| Post-fix verifier admission | 1 | 1 |
| Post-fix verifier plus forward effects | 1 | 1 |
| Pre-fix verifier admission | 1 | 1 |
| Established defect-caused pre-fix verifier refusals | 0 | 0 |
| Post-fix actual verifier refusals | 91 | 91 |
| Post-fix frontend/extraction stops | 10 | 10 |
| Post-fix codegen stops | 1 | 1 |
| Post-fix loader faults | 0 | 0 |

Both arms have 183 actual benchmark loads, 21 frontend/extraction stops (old11/new10) and two codegen stops, one per version of arena_alloc_pages. The other old outcomes are 90 verifier refusals and one admission. Two existing positive loader controls per arm are outside the 103 denominator. All 206 normalized outcomes and first diagnostics agree across final arms; normalization changes directory/compiler prefixes only. The former five-per-version loader faults from the earlier main capture now reach verifier refusals in this common baseline; that cross-main change is not credited to this repair. E6 field-authority refusals remain 1/206. Native48 original authority is byte-identical: 4,484 rows/134,670 bytes per arm, from 194 original/original-lowered inputs.

Only pair87 ring_buffer_iter_dropped verifies on both versions. The old body resets missed_events and the fix removes that write: forward old-to-fixed effects allows it, while reverse fixed-to-old refuses affected_effects_differ/affected_effect_not_covered. That is fix-relative regression refusal, not verifier detection of the original logic error. No old-refused/fixed-admitted pair appears. Pair10's fixed ftrace_find_rec_direct still refuses the added preemption-counter write outside the original read-only scope; no other function's authority is borrowed.

Both final arms have these post-fix counts by retained bug kind. e6-pair-results.csv records all 412 arm/version rows; e6-bug-kinds.csv records both versions and arms.

| Bug kind | Pairs | Verifier plus forward effects | Verifier refused | Other stop |
| --- | ---: | ---: | ---: | ---: |
| bounds_or_range | 11 | 0 | 6 | 5 |
| control_flow_or_recursion | 3 | 0 | 3 | 0 |
| hardware_compatibility_or_refactor | 3 | 0 | 3 | 0 |
| initialization_or_stale_state | 6 | 0 | 6 | 0 |
| integer_or_format | 7 | 0 | 7 | 0 |
| lifetime_or_resource | 13 | 0 | 12 | 1 |
| locking_or_concurrency | 25 | 0 | 24 | 1 |
| logic_or_policy | 28 | 1 | 26 | 1 |
| null_or_nullable | 4 | 0 | 3 | 1 |
| pointer_type_or_representation | 3 | 0 | 1 | 2 |

All four unchanged upstream negatives reach the actual Native48 verifier and remain refused: invalid R15, unreadable R2, unreadable R0 and an eight-byte stack write at R10+8. They test modeled register/stack boundaries; they do not establish a real-fix defect catch or a matching Native49 boundary result.

## Setup corrections and scheduling

The initial inventory link lacked a system -lbpf; the existing repository library was built in owned scratch. The first class adapter mistook private-member compiler rows for selected roots and stopped before any guest load. The corrected post-compilation join uses the compiler's input ordinal and extraction inventory: all 278 expected roots are unique among 299 rows, with 21 private members retained. Partial packaging was rebuilt and authority symlinks restored equivalently. These setup failures earn no admission credit.

The complete first-candidate class is preserved with its two losses. Its E6 after arm had not started when that candidate became obsolete, so it is explicitly not run. The active useful before-E6 child finished unchanged; only its obsolete parent scheduler was stopped, then terminated after the real child exit0, preventing the obsolete after launch. A small scheduler-control pathlib typo was repaired without stopping that scientific child. Corrected class work used a separate immutable SDK/profile; corrected E6 after began after complete baseline and class. No timing comparison is made across overlapping host work.

Every heavy launch checks the maintainer's12GiB threshold. The class waited inside this turn when node memory fell to6-10GiB and resumed after it recovered. Long guests were allowed to finish under the existing limit; no instruction/state budget or source loop was shortened. No other workstream's job, source, scratch or queued input was stopped or removed.

## Limits and conclusion

This repair adds 17 actual verified bodies in the stated whole source-selected class, with no lost admissions, and lowers leading W refusals9->5. A first-diagnostic reduction does not prove every later barrier cleared. The five remaining W roots and all successor failures remain in the CSV. This is not a fresh whole-image verified share, proof of all source callers' conformance, execution result, workload gain or process-scope noninterference result.

E6 remains1/103 post-fix verifier-plus-effects admissions and0 established defect-caused pre-fix verifier refusals. This mechanism supports broader ordinary Linux admission but has not improved discrimination on the103-pair benchmark. Logic errors remain admitted, and locking/lifetime errors beyond the verifier model may also remain admitted. Trusted/Native primitives retain their explicit premises; no protection against a malicious author is claimed.

The latest retained E9 target receipt consulted has0/25 verified targets. This repair adds no plan target, and that receipt is not a fresh latest-kernel replay. E7 therefore remains pending; no model was asked for harmful code and no constant-return proposal or new unsafe program was authored. The paper's agent story remains a required future workload experiment.

## Cleanup

Workspace cleanup in this turn reclaimed1,353,629,696 allocated bytes:134,463,488 from four superseded profile executables and1,219,166,208 from1,468 superseded prior replay directories. Current source/frontends, original cohorts, contexts and all raw admission evidence remain. No prior-turn deletion is counted again.

Completed scratch cleanup reclaimed another 5,648,834,560 allocated bytes from /var/tmp/uc2-w-numeric; the directory is removed. The receipt records no active references, no retained input links and no external hard-link blocks. Total reclaimed this turn is 7,002,464,256 allocated bytes across the Workspace and node scratch. Retained /workspaces/uc2-inputs uses 11,158,122,496 allocated bytes, below the maintainer's20GB ceiling. Receipts are cleanup-first.json, cleanup-previous.json, cleanup-final.json and input-size.log under results/uc2/w-numeric-07. No other workstream's files were removed.
