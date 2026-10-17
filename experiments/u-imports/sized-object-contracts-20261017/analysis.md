# Sized native packets and separate object arguments

The complete saved scheduler ownership class has39 functions. A matched current-compiler comparison advances5, admits4 and loses0: `activate_task`, `enqueue_task`, `dequeue_task` and `deactivate_task` now pass independent original-body and complete-object verification. `balance_callbacks` passes its old lock/native-call stop and reaches an untrusted linked-list pointer store. These are source-derived original bodies on the scheduler cut, with outside callees remaining checked native imports; they are not an all-eBPF scheduler closure.

The generic compiler error was a prototype-wide exclusion: encountering any `__sz` parameter suppressed object-argument inference for every parameter. A sized packet is only the immediately preceding buffer. The compiler now retains that buffer's memory interface while composing the other arguments' actual matching-image native object requirements. Existing source/layout/NULL/address-space/lifetime conditions, explicit untrusted annotations and every global caller check remain. No cast promotes a loaded pointer. U implemented this shared argument mechanism directly, without waiting on another lane.

[Paired names and stops](paired.csv), [84 final scope/control loads](verdicts.csv) plus [6 logic-control loads](logic-controls.csv), [argument contracts](contracts.csv), [checks](checks.csv), [identities](inputs.csv), [counts](counts.csv).

| Scope | Before | After |
|---|---:|---:|
| Class functions compiled |39|39|
| Class originals / complete objects admitted |0|4|
| Existing admitted controls retained |6|6|
| Native ownership rejections remaining |39|33|
| Later list-store rejection |0|1|
| Earlier checked-caller refusal |0|1|

`do_set_cpus_allowed` now requires its `affinity_context` object at the global boundary. Its load-only caller has no matching native producer and its map correctly refuses before the body; this is neither an admission nor an advancement. No original kernel caller is replaced by that map. `__resched_curr`, fair/RT/deadline current-task loads, root domains, selected CPU storage and other native-result lifetimes retain their actual refusals. A field's declared pointer type is not a lifetime proof. The full remaining class is in the paired CSV, rather than being hidden by the four admissions.

Regressions ran first:97 existing native forwarding cases pass before and after. Ten new mixed object/packet cases fail on the old compiler and pass on the new one, including object arguments before/after one or two sized buffers, source NULL branches and mandatory accesses. Optional paths, field reloads, integer addresses, explicit untrusted inputs and sized record buffers acquire no trusted contract. Fixture source operations remain unchanged. Three saved admitted core originals (`update_rq_clock`, `set_task_cpu`, `task_rq_unlock`) pass six additional real KVM loads; three tracing stubs pass in the main comparison. All42 paired authority tables are byte-identical. No kernel, KOperation or verifier budget changes.

The42-function main scope has210→211 existing checked-use NULL tests: `do_set_cpus_allowed`4→3, `enqueue_task`3→4, `dequeue_task`3→4; other counts are equal. The extra tests each use the existing comparison, conditional branch and terminal failure. Execution frequency and per-call cost are unmeasured; no hot-path cost is claimed. New inferred/Linux/proposed field hints0/0/0, field-read promotions0, manual annotations+0/total1. The last whole-source metadata totals remain0/213/1; no new whole-image metadata or compilation batch was run. PoCs#1 and#3 remain open.

At this compiler checkpoint, **replaceable-in-place gain0; scheduler linked in place271/827, new0**. The four admitted originals have been offered to the standard in-place preparer:3 emit; `dequeue_task` has no native entry trace site. Actual linking is a separate next measurement, not credited here. No per-process or agent-evolution demonstration is added.

Raw evidence: `results/u-scheduler-ownership-20261017/`, including exact selected source bytes, paired compilation argv/logs, real KVM verifier/libbpf transcripts, final ELF objects, source/terminal authority and frozen before/after compiler sources/tools under `.build/u-scheduler-ownership-20261017/`. LLVM18.1.3/BPFv4 and the unchanged L1 admission image are identified in inputs.csv; L1 retains its inherited2048-subprogram limit (upstream256), with the1,000,000-instruction verifier limit unchanged. Diagnostic callers are load-only and not executed.

Two discarded setup attempts remain raw: an early probe started before the after-plugin existed, and the first16 guest loads omitted the driver's image environment and produced invalid map callers. Corrected PoC16 loads and the final84-load whole-class comparison use the matching image environment. The first runtime snapshot lacked the sibling Python pipeline module; reusing that non-idempotent preparation directory then refused existing symlinks. Those setup refusals are retained; a fresh complete snapshot produces the3 ready entries above. These are not compiler or native-entry regressions.
