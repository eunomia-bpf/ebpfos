# Mount function versions

Job 2957 publishes the changed clone_mnt as verified and preserves the
mount's unbindable state: its bind returns EINVAL, while the frozen AOT
image outside publication (2945) permits it. All six measured arms, including
the trusted component and loop setup observations, are retained below.

## Question

Case 5: does a published mount function version change a userspace mount
operation within its scope, beside trusted nginx, peer nginx and PostgreSQL?

## Setup

Frozen kernel c6426300d8, the existing images, four vCPUs, 4096 MiB guest
memory. Jobs 2916-2918 ran once on 2026-11-30. The two inside arms used the
existing timestamp_truncate fixed and frozen packages respectively. Those
packages carry the same frozen clone_mnt; the word fixed in job 2917's run
name refers to timestamp_truncate only. These three runs do not compare a
changed mount body. Full paths and all numeric rows are in results.csv.

## Results

| Job | Arm | unbindable rc | loop rc | nginx req/s / p99 ms | peer req/s / p99 ms | PG TPS / p99 ms | load1 max / queue ms |
|---|---|---:|---:|---|---|---|---|
| 2916 | native-out | 0 | 3 | 15613.23 / 7.65 | 16047.45 / 7.93 | 865.530706 / 76.469 | 3.12 / 17.0394 |
| 2917 | aot-census-view-fixed | 0 | 3 | 9719.53 / 25.64 | 11648.36 / 20.65 | 771.923344 / 92.203 | 7.45 / 17.36655 |
| 2918 | aot-census-view-frozen | 0 | 3 | 9793.79 / 9.45 | 11805.25 / 9.36 | 784.934304 / 81.253 | 4.09 / 15.60021 |
| 2945 | clone-mnt-aot-out | 0 | not run | 6507.42 / 271.93 | 7475.22 / 284.91 | 404.260535 / 222.982 | 6.18 / 43364.261504 |
| 2946 | clone-mnt-aot-view | 1 | not run | 9148.68 / 10.32 | 12216.27 / 8.49 | 833.602842 / 78.278 | 6.23 / 17.44955 |
| 2957 | clone-mnt-imports-aot-view | 1 | not run | 8969.37 / 36.73 | 11570.98 / 31.07 | 729.038963 / 91.764 | 3.33 / 16.15636 |

For jobs 2916-2918, unbindable_copy reports bindable, mount rc=0 and
errno=0 in all three arms. loop_cycle reports setup-failed no-device and rc=3 in all three;
the intended device-release observation was not reached. Both inside arms
report 1368 verified, 0 trusted, 1334 published/restored entries, and
publication/restoration errors 0. The outside arm has no publication.

## Component version

clone_mnt.c copies the frozen function and adds the one upstream statement
from 1ab8904ae61b, assigning T_UNBINDABLE from the old mount. clone_mnt is
published in publication-1622.csv. The existing tstamp/prepare.py supports
--function, --source, --recipe and --definition; it compiles this single
component without changing the frozen source or image. Its dry-run passed.
No changed clone_mnt component has been executed in these three runs.

## Limits and next step

The six service windows are individual concurrent runs, not paired causal
performance estimates. The loop program did not reach its functional path.
The uncommitted console probe from the preceding loop was removed before
execution. Jobs 2945-2946 select only unbindable_copy through the existing
runner; the loop program is not run in those two arms.
Vulnerability programs are not executed here; source/configuration checks
can record existing protections separately.

## clone_mnt component results

Component compilation job 2942 returned 0. The existing producer compiled
one function; publish.py replaced its row in the frozen-body timestamp
package, retaining 1368 rows. Host preparations completed at 11:32:38 and
11:32:40 UTC before jobs 2945 and 2946, which each ran once.

Outside the view (2945), unbindable_copy returned 0 and printed bindable,
mount rc=0, errno=0. Inside the changed view (2946), it returned 1 and printed
refused, mount rc=-1, errno=22 (EINVAL). This test uses exit 1 to identify the
fixed behavior; it is not a setup failure. The copied mount retains
T_UNBINDABLE with the published component.

The changed clone_mnt was not verified: verified_error=-13, with the
verifier reporting R1 type=scalar where a percpu pointer was expected.
It loaded with tier=trusted and execution_tier=trusted, load_error=0,
and was published and restored. The receipt reports 1367 verified,
1 trusted, 0 native, 1334 linked/restored entries, and publication/restoration
errors 0. The retained clone_mnt row in jobs 2917-2918 was verified; the
new component's functional result does not establish verified execution.
No verifier rule or budget was changed. Arena-based compat components
provide isolation, not verification; this trusted result supplies no
verifier-strict safety claim.

Both new arms report launch, container overlay/root/server/file checks,
publication and database-integrity rc=0; HTTP connect/read/write/timeout
and response errors are all 0. The service and host numbers for every run
are retained in the table and results.csv. In particular, 2945's four-vCPU
runqueue total is 43364.261504 ms over 32.091648585 s, versus 17.44955 ms
over 30.568506082 s in 2946. These separate windows do not isolate a
performance effect of the function change.

## Loop setup observation

Jobs 2916-2918 each report loop_cycle setup-failed no-device, rc=3.
The frozen inputs/kernel.config enables CONFIG_BLK_DEV_LOOP=y and
CONFIG_BLK_DEV_LOOP_MIN_COUNT=8. The output therefore does not establish
that loop support or a device is absent.

The runner writes /x/.dev after mounting a new tmpfs on /x inside its
unshared mount namespace, while the parent waits for /x/.dev in its own
namespace. That file is on different mounts for the writer and observer.
The parent cannot receive that readiness marker through this path, so
no-device is a setup observation, not the program's device-release result.
This source observation does not establish how far the child reached.
The three original result rows and raw output remain unchanged.

## Source protection observations

These are source/configuration observations against frozen kernel
c6426300d8, not runtime vulnerability verdicts. No vulnerability reproducer
or positive-control guest was executed in this continuation (0 programs,
0 runtime positive controls).

| Case | Existing source observation | Runtime comparison |
|---|---|---|
| CVE-2023-0386 copy-up | fs/overlayfs/copy_up.c:1152-1154 checks uid/gid mappings and returns -EOVERFLOW; EXT4_FS_SECURITY and TMPFS_XATTR are unset in the frozen configuration | not executed |
| CVE-2022-0847 pipe | fs/splice.c:223 initializes the splice buffer flags to 0 | not executed |
| CVE-2016-5195 COW | mm/gup.c:587-608 restricts forced write following, requiring an exclusive anonymous page; follow_page_pte applies can_follow_write_pte for FOLL_WRITE | not executed |

These observations alone cannot establish the behavior of all paths or a
frozen-kernel positive control. A further functional comparison needs a
working mount-lifecycle test, and verifier-strict execution of the changed
clone_mnt in job 2946 is limited by the recorded -13 percpu-pointer
rejection; the later imported-callee preparation and job 2957 are below.
No image, kernel, verifier rule or verifier budget was changed.


## Component call-boundary observations

Host-only inspection of job 2942's retained products locates a difference
between the newly compiled component and the original published object.
The retained object is inputs/prepared/0_14995/bound.o; the changed object
is raw/case5-mount-20261130/prepare-clone-mnt/package/object-0.o under the
same configuration tree. llvm-readelf reports component/clone_mnt sizes
952 bytes (retained) and 2040 bytes (changed), or 119 and 255 eight-byte
instruction slots. llvm-objdump shows a direct alloc_vfsmnt call in the
retained component and an inlined allocation path in the changed one.

The following counts come from clone_mnt definitions read with llvm-dis-18
from component/ and component/original/ under that preparation directory.
The original side was generated by the existing original=True preparation;
it is a host compilation of unchanged source, not another guest arm.

| Stage | Changed root IR lines | Original root IR lines | alloc_vfsmnt calls per root, changed / original | pcpu_alloc_noprof calls per root, changed / original |
|---|---:|---:|---|---|
| source.bc | 205 | 201 | 1 / 1 | 0 / 0 |
| extracted/35.bc | 205 | 201 | 1 / 1 | 0 / 0 |
| compiled/35/lowered.bc | 399 | 391 | 0 / 0 | 1 / 1 |

Both frontend modules represent alloc_vfsmnt, setup_mnt and free_vfsmnt as
internal fastcc definitions. All three names are present in the frozen
inputs/native-callable-symbols.txt. The extractor retains these three
bodies alongside clone_mnt: batch_units.cpp's retainLocalFunction retains
a definition with a non-C calling convention even if its name is callable
in the image. The optimization in the existing lowering pipeline then
inlines their bodies. Thus the changed package's allocation path differs
from the retained component before the one added mount-flag assignment is
reached. The unchanged-source host preparation exhibits the same import
and inlining pattern; this is not specific to the added assignment.

This is a shared-producer handoff: runtime/link/source_proposal.py prepares
the frontend through source_type_command with only the selected root's
function-type witness, then the ordinary units/lowering stages retain the
private calling conventions described above. The relevant shared paths
are runtime/native/native_entries.py, runtime/link/source_proposal.py and
tools/componentizer/whole_kernel/batch_units.cpp. Changes outside VIEW's
owned paths go through the coordinator. This observation identifies the
call-boundary difference; it does not establish that preserving a different
boundary would make the new body pass verification. The newly compiled
original body has not been submitted to the guest verifier.

No compiler, verifier, runtime, kernel, image or test program was modified
in this inspection. No new guest arm ran during that inspection; the five rows then recorded
in results.csv and
job 2946's verified_error=-13, 1367 verified / 1 trusted remain the runtime
results. Restoring consistent source-to-image calling contracts belongs in
the shared producer; no per-function compiler flag or verifier relaxation
was added here.


## Existing producer continuation

The shared single-source producer tools.eval.composition.source already
provides --import-callee for an unchanged image callee. VIEW can reuse this
public entry without editing the shared producer. The earlier shared-path
handoff therefore does not prevent another component preparation through
that existing interface.

The next preparation retains the same clone_mnt.c definition and imports
alloc_vfsmnt, setup_mnt and free_vfsmnt from the frozen image as declarations.
These are exactly the three fastcc local bodies identified above; all three
names are already in native-callable-symbols.txt, and the retained verified
clone_mnt object calls them. The purpose is to compile the selected source
body with those existing image call boundaries. It is not a verifier rule,
budget, bytecode rewrite, new runtime hook or change to a callee body.
The ordinary compiler, verifier and linker still decide the new product.
No verifier acceptance or performance result is asserted by this plan.

The committed producer invocation is:

```sh
python3 -m tools.eval.composition.source \
  --tree /workspaces/store/trees/edit-loop-native \
  --out /workspaces/store/trees/edit-loop-native/raw/case5-mount-20261130/prepare-clone-mnt-imports \
  --function clone_mnt --source fs/namespace.c --recipe fs/.namespace.o.cmd \
  --definitions experiments/case5-verified-view/mount \
  --import-callee alloc_vfsmnt --import-callee setup_mnt --import-callee free_vfsmnt
```

This preparation uses the existing producer's native_entry_abi mode.
Previous packages and all raw guest outputs remain at their recorded paths.
A host dry run precedes any subsequent guest submission. The new component
will require its own measured arm; job 2946's trusted publication remains
its own result regardless of what that arm reports.


Preparation job 2955 returned 0 with 1 component entry. Its
component/clone_mnt section is 896 bytes (112 eight-byte slots). Disassembly
has one direct call relocation each for alloc_vfsmnt, setup_mnt and
free_vfsmnt, and zero for pcpu_alloc_noprof. The existing publish.py replaced
only clone_mnt in the retained frozen-body timestamp package; the new
view-clone-mnt-imports package still has 1368 rows. These are host artifact
observations, not verifier or guest results.

The host dry run for case5-clone-mnt-imports-20261130-aot-view passed before
its guest submission. The planned arm uses 4096 MiB, four vCPUs, only
unbindable_copy and the existing trusted service windows. It changes the
component's source import boundaries from job 2946's preparation; its C
replacement definition is unchanged. No new outside arm is planned: job
2945 already records the frozen AOT image outside publication. Their
separate service windows remain individual observations.


## Imported-callee guest result

KVM job 2957 returned 0. Raw output is retained under
raw/usecase-applications/case5-clone-mnt-imports-20261130-aot-view in the
existing configuration tree. unbindable_copy returned 1 and printed
refused, mount rc=-1, errno=22 (EINVAL). Its exit 1 identifies the fixed
behavior. The unchanged outside AOT arm 2945 returned 0, bindable,
mount rc=0 and errno=0. No outside arm was replayed.

The publication record identifies clone_mnt from tstamp-clone_mnt.o.gz
with tier=verified, execution_tier=verified, load_error=0,
verified_error=0 and no rejection. Its kernel rule was published and
restored. The receipt reports 1368 verified, 0 trusted, 0 native,
1334 linked and restored entries, and publication/restoration errors 0.
This establishes verified execution for this component in the measured
arm; job 2946 remains a separate trusted execution result.

nginx reports 8969.37 req/s with p99 36.73 ms; peer reports 11570.98 req/s
with p99 31.07 ms; PostgreSQL reports 729.038963 TPS with p99 91.764 ms.
HTTP connect/read/write/timeout and response errors are all 0. Launch,
container overlay/root/server/file checks, publication and database
integrity all return 0. Host load1 max is 3.33, with four-vCPU runqueue
wait totaling 16.15636 ms across 30.061074893 s and 27 samples.

The functional difference follows the published source version. These
separate service windows do not isolate its performance effect. No image,
kernel, verifier semantics, budgets or runtime checks were changed. The
remaining loop setup issue and source-only vulnerability observations
above remain separate from this completed verified functional comparison.

### Upstream mntns_unbindable selftest, 2026-11-30

The completed315-source index contains1205 commits with selftest changes.
A source-name scan of their288 retained patch files finds111 matching test
sections in101 commits; these are lexical candidates, including libc names
and comments, not evidence of kernel execution. Inspection identifies
0bab6b6d7760, which adds the complete227-line mntns_unbindable_test.c with
six assertions for the mount-namespace semantics changed by1ab8904ae61b.
It checks initial bind refusal, bind/rbind/open_tree refusal after namespace
copying, mountinfo visibility and refusal after two copies. These are normal
root mount operations in private test namespaces.

The source is retained unchanged from its upstream added-file hunk, using
the frozen kselftest harness. The existing case5 builder/stager accepts this
program through its existing mount group and selftest-case selector. The
changed clone_mnt component and1368-row verified view from2957 are reused;
there is no component, kernel or image rebuild. This is a new supplied
upstream program, not a replay of the earlier three-command program.
Build and both guest-arm results remain pending at this preparation step.

Userspace build3064 (exact trial1796059190813313860) returns0 and ELF
inspection0, producing40864 bytes. Both unchanged-service application-arm
host dry runs pass syntax and package resolution. The inside dry run uses
the retained view-clone-mnt-imports package; the outside publishes nothing.
The earlier20-row table contains4 measured program pairs/3 different exits;
the new upstream program has no runtime claim until its guest outputs exist.

Actual KVM requests3065 outside (trial1796059254985960379) and3066 inside
(trial1796059256022035457) select VIEW,4096MiB guests, the six-assertion
upstream program and unchanged services. Available host memory is28GiB
before submission. No component is recompiled. Guest output, actual tiers,
publication and services are pending; earlier results remain in their rows.

The same1205 selftest commits contain6 message-reference links to indexed
commits changing a published source file. Inspection distinguishes changed
bodies from file overlap:2640e6419594 changes ipv4_default_advmss,056069eb2b66
changes __range_close,7c0ec6288b49 changes netlink_native_seq_show, and
cda2962b6e2b changes neighbour-table allocation/namespace helpers. None is
one of that source file's retained published function bodies. The other2
links concern the already-recorded Landlock configuration prerequisite and
scheduler/selftest configuration. b4aac29a21d9 deletes both referenced
packetdrill files rather than adding an executable test. These links add
zero measured pairs and do not turn lexical matches into execution evidence.

Outside3065 finishes runner rc0, upstream program rc1, with1 pass/5 fail,
0 skips/errors. The initial refuses_bind assertion passes. The assertions
refuses_bind_after_clone, refuses_rbind_after_clone,
refuses_open_tree_after_clone, mountinfo_after_clone and
refuses_bind_after_two_clones fail. The raw transcript reports CHILD_ALLOWED
for each post-copy observation. This is a4-vCPU/4096MiB KVM guest with no
publication. All launch/container/root/overlay/files/server, database
integrity and three HTTP-integrity return codes are0; HTTP error counters0.

| Outside3065 service | Rate | p99 ms |
|---|---:|---:|
| nginx |7030.88 requests/s|48.33|
| peer |7369.33 requests/s|48.37|
| PostgreSQL |348.945644 TPS|258.885|

Outside host load1 maximum4.14, vCPU runqueue wait34140.583503ms,
window31.643160824s/29samples. Inside3066 is still pending at this
observation; the outside numbers alone do not establish a changed-component
comparison or an isolated service-performance effect.

Inside3066 finishes runner rc0 and program rc0,6 pass/0 fail/0 skip/0 error.
The actual clone_mnt load is verified, verified_error0/load_error0, BTF76511,
target-binding0, published and restored. The view records1368 verified,
0 trusted/0 native,1334 entries linked/restored, publication/restoration
errors0/0,0 refused and0 pipeline bugs. This is the retained2957 component;
no component or image is rebuilt for the new upstream program.

| Upstream assertion | Outside3065 | Inside3066 |
|---|---|---|
|refuses_bind|pass|pass|
|refuses_bind_after_clone|fail|pass|
|refuses_rbind_after_clone|fail|pass|
|refuses_open_tree_after_clone|fail|pass|
|mountinfo_after_clone|fail|pass|
|refuses_bind_after_two_clones|fail|pass|

| Service | Outside rate | Inside rate | Outside p99 ms | Inside p99 ms |
|---|---:|---:|---:|---:|
| nginx requests/s |7030.88|10172.57|48.33|9.39|
| peer requests/s |7369.33|12292.61|48.37|8.49|
| PostgreSQL TPS |348.945644|800.280003|258.885|81.674|

Inside host load1 maximum3.44, vCPU runqueue wait29.385010ms,
window30.562207586s/28samples. Both guests have4vCPUs/4096MiB. Inside
HTTP error counters and launch/container/root/overlay/files/server/database
and three HTTP integrity return codes are0; dmesg has0 BUG/WARNING/Oops/panic
headers. Outside load1/runqueue remain4.14/34140.583503ms. These differently
loaded windows establish the recorded functional result, without an isolated
causal service-throughput claim.

The20-row table now has5 measured program pairs,4 with different exit codes.
Three differing program pairs execute their changed body verified, including
two distinct programs for the same clone_mnt fix; the BTF pair executes its
changed identifier body trusted. The differing verified programs therefore
cover2 unique changed functions (timestamp_truncate and clone_mnt), not3
independent fixes. Every earlier run and preparation failure remains recorded.
