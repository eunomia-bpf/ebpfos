# Application evolution through the shared named interface

The retained memory-policy proposal runs through `tools/rt.py measure` and the
public named service, with no private verifier, linker or per-call runtime.
Four real KVM boots complete **1,440 unchanged libsodium jobs**. In the probe-free
arm the explicitly unlocked crypto loop takes **39.4% less time** than matched
native work; the whole-job decision sees **35.8% improvement**,48/48 qualifying
paired wins. It nevertheless **rejects**:100 future jobs yield only0.639s projected
credit versus17.925s known cost. All100 actual priced future jobs execute natively.
The counted arm rejects independently and its100 future jobs also remain native.
[Decision](measurement-decisions.csv),[inner application contrasts](application-contrasts.csv),
[complete jobs](measurement-jobs.csv),[actual future selections](future-execution.csv).

Raw: `results/wk-framework-evolution-20261018T102848Z/`. The application client is unchanged
from the earlier real-library trials. The Linux-derived original and proposal
for hook-free `mm/vma.c:is_mergeable_anon_vma` are reused byte for byte, not freshly
compiled. The proposal defers merging under its existing exclusive-mm/low-map-count/
headroom guards. The explicit sodium_munlock mode remains a separate security
choice; this benefit does not apply to default-locked secret storage. This trial
uses global entry selection; chosen-process state compatibility remains open.
Native Linux is the hook-free baseline; sched_ext has no hook at this memory path.

The shared measurement client now accepts named original/proposal phase catalogs,
alternating their order across four rounds: native/original/native/proposal/native,
then the reverse. Twelve samples and one separately recorded warmup per phase
precede100 decision-controlled jobs per boot. The service preflights both bodies;
each later catalog re-offer actually verifies/materializes another candidate.
All52 commands complete. The reader recomputes the threshold, paired sample count,
cost sum, decision and every future selection. It keeps the native-only before/
after boots, whose identically labelled proposal windows give no repeatable gain.
[Shared implementation](../../../runtime/MEASUREMENT.md),[phase medians](measurement-phases.csv).

Costs stay separate. Current measured archive intake plus shared runtime/client
builds cost11.036s. The priced guest's predecision6.888s includes real preflight,
all profiling, workload checks and switches. Their sum17.925s is a known lower
bound: historical source/client/image preparation, current guest boot/transport
and the separate counted-preflight host wall are excluded. CLOCK_MONOTONIC_RAW
is used for all summed durations without subtracting absolute host/guest clocks.
The complete four-arm measurement plus current preparation occupies104.860s of observed host intervals,including native controls,counted preflight,priced boot andexports;this is benchmark round time,not a minimal deployment cost. [All observed stages](host-costs.csv) retain each duration.
The fixed100-job horizon,not hypothetical indefinite deployment,drives rejection.

Catalog re-offer/verify/link median50.783ms and restore-or-native-noop median28.683ms
in the priced guest are complete IPC/journal walls,not warm selection latency,
isolated patch pause or binding cost. Original inner application work is1.062×
faster-native-neighbor time; the proposal is0.606×. Ordinary function-call price
is not measured here; the existing matched PID-call studies remain separate.
The unchanged reference retains actual loaded-copy/order variability.

All5,898,240 measured secretbox/open pairs match,2,880 COW checks pass,4,320 expected
access faults occur,1,440 authentication failures are correctly rejected,and
all1,440 allocations free without a remaining user-page mapping or locked bytes.
Forty-two actual entry readbacks decode the expected jump and restored native
words. The separate observer records960,856 aggregate compiled entries with0
recursion misses;these include cold-controller activity and do not delimit each
application timer. [Functional data](crypto-cases.csv),[entry bytes](entry-bytes.csv),
[counts](call-counts.csv),[real loads](loads.csv).

Twenty root instances load,with real helper bodies retained. No placeholder callee
or unavailable dependency is substituted. A successful object and entry binding
are not a named universal own-body verdict: the actual concise logs independently
name only the volatile-read helper. The initial reader incorrectly required a
root safe-message; its failed extraction is preserved. The corrected
[per-subprogram table](per-subprogram.csv) reports0 independently attributed root
admissions and keeps complete-object load separate. This repair reruns no guest.
All-eBPF closure remains unmeasured; checked native imports remain.

The image is read in place: L1 Linux7.1.8 retained from the prior memory trial,
SHA256`e927876bb64a685f7b684c922f89fd8d961f6200a964e8a1b18d7b36836f996f`.
All guests use4 vCPUs/2048MiB and retain TSC before/after. The inherited2048
subprogram cap differs from upstream256;instruction budget1,000,000 is unchanged.
The cold controller and measurement client use Ubuntu Clang18.1.3,LLVM18 support
and the retained libbpf/authority SDK. No kernel,verifier,authority or budget changed.
[Contexts](contexts.csv),[consumed input hashes](inputs.csv).

This is a framework migration with one already-linked/witnessed component:
**whole-image headline change0**. It establishes one complete cost-aware rejection
through the shared interface,not a new proposal search,accepted PoC8,per-process
stateful evolution or isolated pause result. Ten focused host controls include the five added reader controls and automatic observer-arm isolation;they
refuse a wrong reverse order,unselected future jobs,false keep and wrong cost sum;
these controls are diagnostics. The [compressed archive inventory](archive-readback-01.csv) retains the consumed members,
including actual binaries,catalogs,derived objects and raw exports;no canonical
image,IR or BTF is copied. [Independent replay](independent-readback.csv) reproduces
all21 primary tables with0 compiler/KVM calls. [Retirement plan](retirement-plan.csv)
keeps this build and the older kernel-call raw intact until analysis/key CSVs
are pushed. The active census and retained canonical images stay in place.

After pushed analysis/key CSV readback,[retirement](retirement.csv) removes55,119,872 allocated regular-file bytes of this owned build andolder kernel-call raw payload. All primary tables replay after deletion. Latest two full scoped payloads areframework measurement/framework evolution;older scoped raw isZIP-only. Active census andcanonical inputs areuntouched.
