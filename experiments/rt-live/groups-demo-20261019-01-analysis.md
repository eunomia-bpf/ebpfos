# Two application clients of compatible resident group-list implementations

Raw: `results/rt-groups-demo-20261019-01/`. This extends the bounded immutable
case landed191e9edee. The shared source command rebuilds unmodified
`kernel/groups.c`,the paired-copy alternative and the deliberately incompatible
writer. The same retained ed435a749 source/image-imports71 supplies the native
oracle and compiled guest;the checkout remains pinned bb9c7a44d. Actual image,
source/build commands and raw failures are retained. Compiler0d3c5f9ab with
NULL guard64391e131,source declaration frontend a952a8dd1 and checked imports
bbecc1b13 are used. No kernel,verifier,budget or native contract changes.
This is one component,not a whole-image batch.

**Two process groups execute the scalar and paired implementations together
while sharing one actual group_info.** Native credential references retain
that unchanged immutable object. Each client runs real BusyBox id-G processes:
the inventory client validates the complete4,098-ID output,including primary
GID0;the authorization client checks both an allowed supplementary GID and an
absent GID. Every returned ID is checked. Both clients initialize4,097 odd
supplementary GIDs once before the controllers fork;they then read only.
These are two clients of one BusyBox applet,not two independently sourced
third-party applications. Jobs include fork,exec,pipe transport,wait and full
output validation. Process groups are pinned to guest CPUs1/2.
[Application](shared-groups/application.c),[plan command](../../archive/experiments/rt-live/shared-groups/README.md).

## Real counter collision repaired in the shared framework

The first successful workload pair exposes a measurement bug:the task service
labels every candidate version1,and the observer maps versions beyond2 onto
version1's slot. The earlier observed-final run therefore has merged counts;
it supplies no distinct-version execution attribution. The shared task service
now labels each function's resident candidates independently and reports that
version in active bindings. The removable observer assigns a distinct constant
map key to each name/version label,including third copies and native labels.
It retains deliberate aggregation only for the same label and refuses exhausted
measurement storage instead of aliasing counters. All work is cold;ordinary
calls get no new routing operations. This does not claim existing task routing
has zero overhead.23 host controls pass.

The final actual KVM pair attaches3 copies per controller:scalar,paired,and a
separately loaded scalar control. Slots0,16,1 are distinct. All3 copies have
positive calls when selected;no measured client or BusyBox child is attributed
to a wrong/inactive version. The common pipeline validates every actual
link/unlink/refusal/rollback receipt and drains exec children before changing
that session's selection. The application extractor joins direct child PIDs
and their reported process groups to the selected client's actual exec PID;
it does not silently count unselected children as selected.
[Attachments](../../archive/experiments/rt-live/groups-demo-20261019-01-data/attachments.csv),
[bindings/commands](../../archive/experiments/rt-live/groups-demo-20261019-01-data/commands.csv),
[attributed calls](../../archive/experiments/rt-live/groups-demo-20261019-01-data/counts.csv).

## Compatibility and functional result

Final observed-versions and observer-free cost-versions are two separate
native/compiled KVM pairs. They pass **48 byte-identical output comparisons,
6,528 complete BusyBox jobs and768 compatibility checks**. Both groups overlap
in every window. Mixed/opposite windows contain both real algorithms at once.
The observed run has **558 attributed compiled calls**,with216 warmup-child
calls excluded from attribution. Observed group_info identities from both
groups and both algorithms are the same nonzero address. User output arrays
remain separate;shared user-buffer races are not claimed.
[Jobs/processes and tails](../../archive/experiments/rt-live/groups-demo-20261019-01-data/distributions.csv),
[object observations](../../archive/experiments/rt-live/groups-demo-20261019-01-data/objects.csv),
[overlap](../../archive/experiments/rt-live/groups-demo-20261019-01-data/overlap.csv),
[checks](../../archive/experiments/rt-live/groups-demo-20261019-01-data/checks.csv).

Representation and field invariants are unchanged. Both good versions have
zero kernel field-write authority;the incompatible ngroups writer has eight subspan
records for its one ngroups field store and fails actual current-image verification with destination-not-writable.
Offering it under require_all returns-ECANCELED in both sessions,preserving
the selected candidate and journal. Normal credential ownership retains the
shared object,reads introduce no lock order,helpers are synchronous,and every
selected client drains before its own switch. Peer work can retain its separate
version. Scalar and paired fault-prefix behavior matches native at both255
and256 valid GIDs before the protected page. Rollback restores code selection;
it does not invert already completed user copies. Layout migration,mutable
writer compatibility,worker/IRQ routing and physical code reclamation remain
outside this demonstration. [Admission and refusal](../../archive/experiments/rt-live/groups-demo-20261019-01-data/source-admission.csv).

## Application benefit is not established

Uniform scalar,uniform paired,both mixed assignments,three native-restoration
windows and an identical scalar loaded copy run through the same named task
interface. Uniform here means the same choice for both selected process groups;
it is not a kernel-wide entry replacement. Ordinary cost-versions has no
observer/sample objects. CLOCK_MONOTONIC_RAW brackets full BusyBox jobs;the
phase batch excludes client initialization,compatibility checks,warmups,
switch commands and final metadata export. These are application intervals,
not isolated syscall/binding prices or a complete evolution-round timer.

The mixed assignment's median matched-native job ratios are **1.03939** for
the inventory client and **0.99864** for authorization across two chronological
windows. It does not beat either uniform choice. Individual windows and native
shams vary substantially;even apparent uniform-policy gains cannot be called
causal algorithm benefits from this run. All per-job samples,p95/p99/max tails,
matched native windows and scalar-copy controls remain in the extracts.
The measured workload is dominated by BusyBox process creation/output work;
a small getgroups-loop difference is not an application speedup.
[All matched ratios](../../archive/experiments/rt-live/groups-demo-20261019-01-data/contrasts.csv),
[full distributions](../../archive/experiments/rt-live/groups-demo-20261019-01-data/distributions.csv).

**New linked names0.** The original getgroups entry was already linked.
No per-call median/tail is measured here. The functional demonstration and
version-attribution repair pass;the requested application-benefit/conflicting-
policy acceptance remains open,and this does not close full mutable PoC6.
The next workload should measure a persistent application's credential work
rather than treating a syscall-loop result as a BusyBox benefit.

## Retained unsuccessful attempts and resource scope

The initial groups applet needs a group-name database absent from the minimal
guest. Its real unknown-ID diagnostics and failed workload launch are retained.
The owned diagnostic guests are stopped;no execution/differential credit follows.
The repaired clients use numeric id-G output in fresh guests. Earlier
observed-final has merged version counters and remains diagnostic;the later
observed-versions/cost-versions runs above contain the repaired observer and
complete source/control records. There is no native fallback success claim.

The public application-plan helper only generates data for tools/rt.py run;
it duplicates no loader or guest runner. Its actual command/catalog/workload
payloads are checked equal to the executed final plan. The two existing RT
build roots remain below3GiB (2.4GiB/877MiB at publication). This step retains
its raw evidence until publication;preceding pushed retirement200,039,929 bytes
is recorded by71238d612. Failed guest staging will be retired after this report
and extract are pushed.

After857aa1dc7 is confirmed pushed,retire12,768 duplicate committed CSV/staging
entries totaling1,728,036,495 bytes from this workstream’s frozen build snapshot and
failed guest staging. Keep original serial logs,all active code/image/source
inputs,and the raw application evidence. Both RT roots are746MiB/877MiB.
[Retirement summary](../../archive/experiments/rt-live/groups-demo-20261019-01-data/build-retirement.csv);full
inventory is raw build-retirement.json.gz. No new execution is claimed.
