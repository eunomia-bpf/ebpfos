# TCP plan review, 2026-11-30

Fresh reviewer: tcp_plan_review. One review discussion; diagnostics inform
execution and do not select or remove results.

Initial response: native QEMU batching at5/10/20ms is a sound preflight,
distinct from netem delay/rate/loss. The execution uncertainty is actual
socket selection: --objects rejects task contexts and object binding uses
cgroup at the cold path. Connections precede publication. Confirm socket
epoch rebinding and candidate callback execution; do not substitute loader
receipts or cgroup membership for that observation. Frozen ownership-path
inspection continues while the independent RTT calibration runs.

Root action: calibration has no component publication and remains executable.
The component cohort needs executed socket-selection observations. Its
prepared entries remain preparation numbers, with no claimed execution.

Final initial review: frozen PLT task resume uses object0, rejected by
--objects. Package2973 has6 text entries and0 operations-table bytes.
The pinned source's only ebpfos_task_rule_request caller is io_uring.
Ordinary nginx/Redis socket traffic therefore has no demonstrated path to
these text versions. Resolve via existing whole-component/operations
machinery and actual socket-attributed callback observations before
interpreting service rates. A targeted follow-up inspects that existing
packaging path; RTT calibration remains independent. No extra baselines,
repetitions or image changes were requested.

Targeted follow-up correction and outcome: actual frozen config has
PTVIEW/AUTOBIND enabled and PLT disabled. The earlier PLT example is not
execution evidence for this image. Compiler discovery finds operations:cubictcp
with6 members and6 field bindings at .data+1213504. The existing
compiled_entry_records -> image.prepare API populates the complete table;
source_copies alone cannot derive missing bindings. Frozen Native socket
creation/assignment/init disassembly still does not show an operations-owner
resolver. Full table packaging and owner acquisition remain separate facts.
No additional manual hook, image change or performance replay was requested.

Second/final targeted follow-up (same reviewer): task/cgroup-view CUBIC
comparison is executable/useful under the revised scope. A stopped candidate
cong_avoid hit on an nginx socket proves that observation, not six-callback
coverage or immunity of Redis. Retain leakage/unknowns. Hardware observation
must be outside timed requests. Same bictcp layout supports bounded use,
not semantic equivalence. Keep all rates/errors/outcomes even without a
witness. BBR correctly waits for fresh initialization. No extra baseline,
kernel change or repetition requested.

## 19:25 BBR port route fresh review

Reviewer bbr_port_plan_review confirmed inet_csk_clone_lock copies the accepted local port as htons(ireq->ir_num), network-order targetbytes1f90 correct; bothNIC nginx8080matches,Redis6379outside. Fresh TCP state avoids reinterpreting initialized CUBIC data; original init remainder unchanged. Explicit algorithm reinitialization remains a possible caller, not requested here. Requires all9callbacks, unusedtablefieldsNULL andbuilt-in ownerNULL (not BPF_MODULE_OWNER);actual `.rodata` mapread must be verified after emission. constvolatile declaration alone is not proof. Whole-version retention must include Source storage allocation owner aswellas allcallableprograms. Use existing retained-command holder to VMshutdown. Actual BBR andoutsideCubic socket observations remain separate frompublication. Scope isport policy,notcgroup/creator isolation;fixedorder/sharedhost/newconnections allreported. No matrix defect or extra repeat required.

Implementation follow-up: reviewer verified16newclientsperphase,latecompletion issue-window assignment,per-SET WAIT andlast-successful-key merge,globalpub andwhole-version holderincludingcoldallocationprogram. Snapshotatmeasurement-done occursaftertiming;inspectJSONerrors+acceptedpeerrows,notlistenerCubicorrc0alone. Net125-line adapter growth mostlyphaseorchestration/observer/holderwiring plusoldblockindent;no lifecycle/testframework ornewkernelgate. Revieweridentifiedlegacytimeline/drainandaggregate late_completions semantics;freshbinsnowrebuiltfromrawdone stamps+actualspans,aggregateexplicitlylabelledandper-windowlatecountsadded.

2026-12-01 load-only callable follow-up (bbr_port_plan_review): the actual
9Source initializer names plus tcp_init make10loadroots;only tcp_init has
Native entry_bindings. Existing compiled_entry_records/image.prepare/image-link
marks the other9table-only anddoesnot replace CUBIC slots. Shared object and
Source storage are correct;actualJITinitializerresolution andholdercoverage
remain guest observations. Removed the9newentriesfromprivate_members so the
input catalog consistently describes8private helperbodies. No new kernel,
Native orlifetime mechanism was requested.
