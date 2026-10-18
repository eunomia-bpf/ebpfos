# Existing instruction registrations stop replacement loading

Raw: `results/rt-runtime-refusal-20261018-01/`.

The scoped historical runtime-refusal class contains60 functions whose earlier
load failed on a missing native registration. Retargeting their original source
against the larger current native-catalog image yields59 compilations,58 complete
source admissions and49 prepared entries. Nine admitted functions have no entry
trace site;one compiler assembly requirement and one unbounded per-CPU pointer
arithmetic refusal remain. All60 outcomes are retained in the
[preparation table](runtime-refusal-20261018-01-data/preparation.csv).

A shared `tools/rt.py batch --interface named --guest-jobs 2` run boots the
native and replacement guests separately. Every one of the49 replacement
program loads fails before activation:the verifier reports that its instruction
kfunc BTF ID is not registered as a KOperation. Source admission used SYSCALL;
replacement admission uses TRACING/BPF_TRACE_REPLACE. The shared syscall-only
registration filter rejects that context,even though the existing descriptor
and current-image ID are present. The source and replacement bytecode retain
the same current-image instruction ID;this is not a stale-ID repair.
[Raw diagnostic extracts](runtime-refusal-20261018-01-data/load-diagnostics.csv),
[all runtime outcomes](runtime-refusal-20261018-01-data/runtime-outcomes.csv).

Zero entries activate. With no transaction in the journal,the generated rollback
commands return `no_transaction`;the shared run correctly fails its protocol
check. Matching workload output through native fallback is not execution credit.
There is no linked-count or throughput gain from this run.
[Commands](runtime-refusal-20261018-01-data/commands.csv).

Kernel commit `67bd856e7` extends the common registration filter only for existing
instruction descriptor members and the proof-service IDs returned by those
existing descriptors. The additional domain is a non-sleepable component
TRACING/BPF_TRACE_REPLACE load. Other services remain syscall-only;other tracing
attachments,non-component programs,sleepable programs and missing metadata remain
refused. The ordinary verifier,proof expansion and cold native-entry closure
checks still run. No new KOperation,verifier analysis,budget,interpreter,JIT or
code cache is introduced. Fifteen host controls include the actual kernel filter;
configured wrmsr,rdmsr andpercpu_arithmetic compilation passes. These are host
controls only;the updated image's KVM integration is pending.
[Controls](runtime-refusal-20261018-01-data/context-controls.csv),
[builds](runtime-refusal-20261018-01-data/kernel-builds.csv).

The91 remaining historical pointer-result runtime refusals are a separate
unsupported replacement ABI. No pointer is hidden in a scalar return to bypass
that restriction. Missing native entries remain separate from own-entry links;
a linked caller alone does not establish execution or retention of an inlined
callee body. PoCs5/6 remain unaccepted.
