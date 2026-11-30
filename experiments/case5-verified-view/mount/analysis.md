# Mount function versions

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

The five service windows are individual concurrent runs, not paired causal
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
clone_mnt remains blocked by the recorded -13 percpu-pointer rejection.
No image, kernel, verifier rule or verifier budget was changed.
