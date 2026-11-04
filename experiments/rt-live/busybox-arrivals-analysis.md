# Switch the next verified BusyBox arrivals

**281 functions linked in place together (+2):237 kernel/sched plus44 across11
other source modules;72 canonical BusyBox members/1,012 (+2).** The new bindings
are `get_next_ino` (fs:5→6) and `has_pid_permissions` (fs/proc:1→2). All279
preceding RT manifest rows and artifact triples remain exact. Scheduler count
stays237; no newer ready scheduler handoff was available at selection.
[Functions and cost columns](../../archive/experiments/rt-live/busybox-arrivals-data/functions.csv),
[modules](../../archive/experiments/rt-live/busybox-arrivals-data/modules.csv), [retained residents](../../archive/experiments/rt-live/busybox-arrivals-data/retained-residents.csv),
[intake](../../archive/experiments/rt-live/busybox-arrivals-data/ready-intake.csv).

WK's committed [latest completed BusyBox scope](../../archive/history/wk-runs/wk-busybox-open-scope-20261016T113039Z-result/analysis.md)
reports eleven new own-body admissions. Two names already reside in RT. Prepare
all remaining nine from the exact retained typed-source archive, using the
common image/storage/native-boundary/C-export/native-entry tools. Four emit
and pass host entry planning; five remain native with explicit host refusals.
Offer all four through one completion snapshot after the279 exact residents;
accept both newly verified candidates without waiting for another function,
a scheduler module or the pending WK image rerun. Own-body admission is not
reused as a full replacement-context verdict. The40 imported SCH providers
remain compiled-only, not additional verified entries.
[All nine candidates](../../archive/experiments/rt-live/busybox-arrivals-data/candidates.csv),
[host stops/owners](../../archive/experiments/rt-live/busybox-arrivals-data/host-refusals.csv).

Raw:`results/rt-busybox-arrivals-20261016-01/`. Three fresh four-vCPU/2GB KVM
boots run original native Linux separately, normal switching, and forced
workload failure on the same retained RT image. Both compiled arms independently
admit281, first publish279 residents then the two accepted arrivals together,
reach281 active together and restore281 through two journals. Two other offered
names fail loading; cold-link/controller errors0. All279 duplicate resident
observations preserve the prior bindings. **All4,484 entry-byte checks match**
selected direct targets, invalid/stale preparation preservation and native
restoration. [Arms](../../archive/experiments/rt-live/busybox-arrivals-data/arms.csv),
[switch points](../../archive/experiments/rt-live/busybox-arrivals-data/progress.csv), [journals](../../archive/experiments/rt-live/busybox-arrivals-data/journals.csv),
[entry checks](../../archive/experiments/rt-live/busybox-arrivals-data/entry-byte-parts.csv).

Native completes two BusyBox blocks; normal38 including two after the281-entry
publication; forced39 plus25 partial tail bytes. Every complete output body
equals separate native Linux; the partial tail gets no credit.
[Workload](../../archive/experiments/rt-live/busybox-arrivals-data/workload.csv). These are installed bindings and
canonical path membership, not observed function hits or individual return/state
equivalence. Per-function hits/differentials/current median/tail costs remain
unmeasured. Timing samples0; no new timing study or whole-image batch runs.

The five host refusals remain visible. `generic_permission`, `may_create_dentry`
and `setattr_should_drop_sgid` fail original logical argument-layout compatibility;
equal physical register counts do not discharge that check (U/V). `set_task_cpu`
cannot rebase source storage type5003 onto this retained image (U/V). `__mmdrop`
retains two executable undefined/poison controls and a missing compiled
mm_free_global_asid provider (U/P/SC). None is emitted or assigned runtime credit.
[Host stops](../../archive/experiments/rt-live/busybox-arrivals-data/host-refusals.csv); exact source/IR/audit/native
ABI/closure-selection receipts remain in raw prepare/ and inputs.zip.

Two emitted candidates reject before instruction analysis in the non-sleepable
native replacement context: `flush_tlb_one_user` needs existing
bpf_ebpfos_kop_invlpg, actual image ID38913; `try_release_thread_stack_to_cache`
needs existing bpf_ebpfos_kop_percpu_area_cmpxchg64, ID38967. Both first and second
copies reject in both compiled arms, with0 processed instructions and the
unchanged1,000,000 limit. This is two logical failed candidates per arm, not
four successful or partially admitted replacements. Their native versions stay.
P owns existing instruction/context registration; this step builds no new
KOperation and substitutes no new native body. [Load refusals](../../archive/experiments/rt-live/busybox-arrivals-data/load-refusals.csv),
[actual BTF names](../../archive/experiments/rt-live/busybox-arrivals-data/instruction-refusal-names.csv).
Raw kvm/{compiled,failure}/*-first.verifier.gz and *-second.verifier.gz retain
these actual failures, distinct from the five earlier host stops.

Static code readback covers both new bodies and whole native caller dumps,
with13 aligned caller edges and577 decoded JIT/native/execution-image
instructions. get_next_ino is64 JIT instructions/254B versus native20/85B;
has_pid_permissions is49/165B versus20/55B. Annotated rows retain extra frame/
landing padding, saves, null-use guards, guarded reads, per-CPU instruction
operand/status transport, and direct native ABI exports. The permission root
calls the retained14-byte/three-instruction in_group_p ABI export; original
native calls in_group_p directly. Its ptrace_may_access path uses a call and
result copies where native has a tail jump. get_next_ino retains the native
source's per-CPU preemption updates and conditional atomic counter operation;
these are source behavior, not framework-added counters. Read guards and these
body/code-generation differences remain. No instruction-removal, few-nanosecond
or speedup claim follows from activation. Static caller relations are not
observed stacks. [Body extents](../../archive/experiments/rt-live/busybox-arrivals-data/code-counts.csv),
[each instruction](../../archive/experiments/rt-live/busybox-arrivals-data/instruction-attribution.csv),
[transfers](../../archive/experiments/rt-live/busybox-arrivals-data/calls.csv), [callers](../../archive/experiments/rt-live/busybox-arrivals-data/native-callers.csv).
The binding itself is the existing5-byte native-entry JMP, resolved once; the
framework adds no per-call manager/program-run wrapper, lock, atomic, lookup,
ticket, counter or version check. Existing immutable compiled internal calls
retain their bindings until callers are re-emitted.

One host report-label reader split at /kernel/ instead of the actual
kernel-src source-root component. This removed a real kernel/ path segment and
left other labels absolute. Correct labels from the exact retained DIFile
filenames and existing module-prefix groups before any guest. No source IR,
object, field table or entry address changes; initial labels and the corrected
manifest remain in raw and inputs.zip. [Diagnostic](../../archive/experiments/rt-live/busybox-arrivals-data/setup-diagnostics.csv).

The actual execution image remains
`results/rt-rebind-20261016-01/execution-image/`: frozen Linux7.1.8 build6 native
aggregate with1edf428f2 entry preparation and its prior frozen function-contract
header. Source emission is LLVM18.1.3/BPFv4, cold manager BPFv3; the historical
2048 subprogram cap is unchanged, not pristine upstream256 evidence. Source
inputs come from WK113039's exact archive and matching copied e2653f5d6c3e ELF;
common compiler binaries are frozen from SCH581e444ce's compiler archive. Runtime
orchestration sources are from committed1e6a48520; common compiler binaries
remain the earlier SCH archive. Concurrent uncommitted component.py and compiler
drafts are excluded. No product compiler, kernel, verifier, JIT,
budget, native-registration or KOperation rule changes. Original native Linux
runs separately with activation off.

Runqueue/task and other source layouts/state remain in place. Stock ftrace
batch text writes precede the stop-machine publication point; not all writes
occur stopped. Old graphs remain retained for suspended frames. Full stack
drain, physical reclamation, effect undo and layout migration remain open.

Canonical manifest:`results/rt-busybox-arrivals-20261016-01/current-functions.json.gz`
retains279 previous triples and adds two stable triples under artifacts/.
Exact selected typed sources, all nine preparation intermediates, rejected
objects,40 rebased unverified providers, source producer ELF, runtime/tools and
recipes are archived in inputs.zip; compiler sources remain in the committed
SCH archive. Promoted capacity283 controller/manager live under
`.build/rt-whole-scheduler-20261016-01/arrivals/busybox-arrivals/`. Capacity is an
offer bound, not the281 active count. Full current KVM, actual refusal controls,
code/caller dumps and canonical triples remain. Finished owned scratch and
cited prior superseded positive verifier/transport bulk retire only after this
analysis and extracts are pushed, with an inventory before deletion. Two RT
build roots remain.

After feature `c35d435fc` and extracts were pushed, removed finished
busybox-arrivals scratch:2,214 files/461,706,450 logical bytes, plus cited prior
admitted279 positive verifier/transport bulk:1,124 files/7,732,449 logical bytes.
The [summary](../../archive/experiments/rt-live/busybox-arrivals-data/retirement.csv) totals3,338 files/469,438,899
logical bytes. The complete per-file inventory was durable before deletion.
All281 stable artifact triples, promoted tools, actual image, exact source/tools/
producer/failed-object archive and full current KVM evidence remain. The fresh
prior update_deadline acceptance logs, older update_deadline refusal logs, and
missing-export before-bug/arrival controls are excluded from pruning. Two RT
roots remain; no execution, count or cost result changes.

After the successor [cold-entry check](period-arrival-analysis.md) and extracts
were pushed as `f30d3c45c`, removed this run's superseded positive verifier/
transport bulk:1,128 files/7,770,178 logical bytes. Complete pre-deletion inventory
and [extract](../../archive/experiments/rt-live/period-arrival-data/retirement.csv) are retained with the successor.
All nine candidate-specific acceptance/refusal logs, canonical artifacts,
source/producer/tools archive, workload/entry journals and selected code remain.
No result changes.
