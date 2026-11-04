# One per-process memory component owns both mmap and munmap

Three separate native/compiled KVM guests pass **45 functional and36 graph
lifecycle checks**, with zero failures. Each compiled guest admits eight bodies
in **four immutable views of two exports**. The observed guest records **eight
expected/eight actual compiled calls:four mmap and four munmap** from three PIDs.
Two process groups select page-rounded and size-segregated mmap implementations
alongside unchanged-source munmap over one actual mm/VMA tree.
[Summary](../../../archive/experiments/rt-live/shared-mm/component-data/summary.csv), [routing](../../../archive/experiments/rt-live/shared-mm/component-data/routing.csv),
[admission](../../../archive/experiments/rt-live/shared-mm/component-data/admission.csv), [leases](../../../archive/experiments/rt-live/shared-mm/component-data/leases.csv).

## Generic cold component loading

The [task component loader](../task_components.h) reads a version's export set
from prepared metadata,loads each independently verified object with its field
authority,resolves actual native/compiled BTF prototypes,and opens one immutable
task view for the whole set. No function-specific loader branch or entry address
is supplied. The existing kernel checks every callable signature,source program,
entry context and syscall identity. This supports the existing task-view scope:
actual syscall exports,not arbitrary internal kernel functions or callbacks.
It is native bootstrap control code,not a fully compiled runtime.

The prior single-export demonstration is changed to use that same loader.
The runner's optional prepared component manifest supplies additional exports;
munmap's original final IR is emitted at O0/O2 and mapped to each of the four
versions. Existing mmap policies are freshly recomposed with the unchanged
LLVM pure-policy checker. Their eight executable sections stay byte-identical
to the previous fixed policies. Munmap is unchanged Linux-derived logic;
its eight section records are first measurements of these component copies,
not an instruction-reduction comparison. [Code](../../../archive/experiments/rt-live/shared-mm/component-data/code.csv).

At view construction,a negative control deliberately invalidates the second
compiled function ID after supplying a valid first export. All **eight actual
controls** (four per compiled guest) refuse with EPROTOTYPE/-91. A failed view
never yields a descriptor. The unused views' mmap and munmap graph IDs then
both disappear after all producers close,catching a leaked first-export lease.
This is failed-preparation cleanup,not rollback of published memory effects.
[Refusals](../../../archive/experiments/rt-live/shared-mm/component-data/view-refusals.csv).

## Shared-state and code ownership

Each CLONE_VM leader selects its entire two-export view in one cold request,
then closes every producer view and all inherited probe/program/other-manager
fds. Only its own request transport and backing file remain. The controller
closes its producer views too. Both unused versions retire;both selected
versions retain both export graphs. No per-call owner mutex is added.

Group0 creates a VMA and forks. After the group0 leader exits,the descendant
calls both selected mmap and munmap through its inherited view and exits.
Both group0 export IDs then disappear while both group1 exports remain live.
Group1 reads and protects/restores the creator's VMA,uses its own mmap/munmap
pair,then removes both persistent mappings. It restores native selection and
exits;both remaining export IDs disappear. The unchanged native mmap/unmap
locking and file/VMA ownership enforce these finite shared-state transitions.
[Individual checks](../../../archive/experiments/rt-live/shared-mm/component-data/checks.csv), [groups](../../../archive/experiments/rt-live/shared-mm/component-data/groups.csv),
[compatibility obligations](../../../archive/experiments/rt-live/shared-mm/component-data/compatibility.csv).

The uninstrumented compiled arm establishes task-only retention. In the observed
arm,both fentry links and their observer objects are detached before each
retirement check,and workers have closed inherited descriptor copies. Graph-ID
absence requires ENOENT,not an arbitrary failed lookup;it does not establish
physical code-page reclamation timing. The root controller also owns the common
mm. Stage rendezvous bounds the tested schedule;it is not a proof of arbitrary
interleavings. Munmap observations include the successful temporary-unmap
operations checked within the fork/survivor mapping rows and both explicit
persistent-unmap rows;the extractor derives expected function slots from actual
admission metadata,not fixed numeric slot assumptions.

There are **zero new timing samples**. The ordinary source bodies and activation
mechanism are unchanged. Existing per-task syscall-table pointer loading and
indexed indirect dispatch remain;zero total entry overhead is not established.
No kernel,verifier semantics,JIT,budget,KOperation or ordinary-call selector
changes. This adds generic cold preparation and a larger component's ownership
checks,not a new per-call gate.

## Regression and limits

Three additional fresh native/compiled guests pass the preceding single-export
case:45 functional/18 lifecycle checks,four actual observed compiled calls.
The reader also reproduces all seven historical lease tables byte-for-byte
from the prior compact observations. [Regression](../../../archive/experiments/rt-live/shared-mm/component-data/regression.csv),
[fresh single-export results](../../../archive/experiments/rt-live/shared-mm/component-data/single/summary.csv).
All six guests pass,with90 functional/54 lifecycle checks total;the component
and regression call counts are kept separate.

Scoped source inspection found admitted flock/epoll_wait candidates were actual
configuration-disabled ENOSYS bodies. They were excluded as sleeping-call
experiments and earn no new execution credit.
[Actual final-IR diagnostics](../../../archive/experiments/rt-live/shared-mm/component-data/candidate-diagnostics.csv).
A sleeping selected frame,kernel workers/interrupts,arbitrary internal-function
routing,automatic invariant inference,two stateful allocator/scheduler algorithms,
autonomous agent evolution and complete compiled runtime remain open. The hint
algorithms are manually proposed policies over Linux's allocator;munmap keeps
its original algorithm. Layouts are unchanged,so no migration is claimed.
PoC5's two-layout joint state/effect rollback is not enlarged by this PoC6 step.

Whole-image linked-in-place remains **2,305 together** at this step's start;
these are versions of two already counted functions. An independent bounded
32-offer arrival cut is active and receives its own KVM count after validation.
No whole-image compilation or verification batch is run by RT.

Raw: `results/rt-mm-component-20261017-01/kvm/` and `single/kvm/` underneath
that result directory. All six use4 vCPUs/2GiB,TSC selected and read back before
and after. Native Linux is booted separately. Actual
[component image hashes/versions](../../../archive/experiments/rt-live/shared-mm/component-data/images.csv) and
[regression image hashes/versions](../../../archive/experiments/rt-live/shared-mm/component-data/single/images.csv),not the
later repository kernel gitlink,identify execution. LLVM18.1.3,the inherited
2,048-subprogram ceiling and1,000,000 processed-instruction limit stay unchanged;
this is L1 admission,not upstream-stock whole-kernel verification.

[Exact archives](../../../archive/experiments/rt-live/shared-mm/component-data/archives.csv) retain compiler include dependencies,
original/changed IR and obligations,prepared metadata,all bodies/probes/controllers,
commands/build logs,and all six real guest observations. Both archives pass full
CRC readback. Shared images,SDK and preceding source replays remain retained
inputs. Completed scratch/raw copies retire after these extracts are pushed;
two reusable RT build roots remain below3GiB.

After `63e746749` was pushed, [retirement](../../../archive/experiments/rt-live/shared-mm/component-data/retirement.csv) removed 276 completed files / 15,597,568 allocated bytes across four owned build/raw paths. Raw directory citations above are now historical. All6,918 current canonical references, both manifests, both image pairs and two exact replay archives remain hash-identical. Fifteen functional CSVs reproduce byte-for-byte from extracted six-guest observations. [Readback](../../../archive/experiments/rt-live/shared-mm/component-data/retirement-checks.csv). No live reader referenced the removed paths;no foreign path was removed. Two reusable RT roots remain below3GiB,with the independent bounded arrival run still active.
