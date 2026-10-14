# Inode/dentry owned-layout migration

The two originals selected in the [preceding step](dentry-group-analysis.md),
`d_flags_for_inode` and `pid_delete_dentry`, now switch with a changed owned
record layout. The old record is 1280 bytes; the new record adds an unsigned
64-bit field and moves its aligned state by 64 bytes, to 1344 bytes. Linux's
inode, dentry, PID and operations-table layouts stay unchanged inside that
record. The BTF versions are in [the migration plan](dentry-layout-migration.csv)
and [publication contracts](dentry-layout-contracts.csv).

The final separate native/eBPF four-vCPU KVM guests each complete **152
requests, 304 original function calls, eight held calls, eight layout switches,
24 successful copies, eight cancellations, eight partial-registration
rollbacks and 125 expected refusals, with zero failures**. Both guests run the
same acknowledged BusyBox mount/file workload. This moves private supplied
objects and entries; it does not replace the host Linux callbacks used by
BusyBox. Private BusyBox-path coverage stays sixteen originals, with **zero
live Linux routes replaced**. No additional WK admission is claimed.

## Generated migration and publication

The C++ BTF generator emits C compiled through the existing eBPF pipeline. Its
plan contains 104 pointer leaves, 70 scalar leaves and eleven pointer-free
numeric storage regions totaling 84 bytes. These counts include overlapping
empty-union alternatives; they are not counts of distinct live allocations.
There are nine readonly leaves and eight pointer-containing union positions,
with 33 alternative leaves constrained to empty values. The PID's zero-element
array ends exactly at its fixed BTF extent. No array element is invented or
copied. Nonempty flexible tails still require an extent policy.

An explicit `--empty-unions` policy permits only empty values when BTF supplies
no active-member description. Every addressable pointer alternative must be
NULL; numeric alternatives must be zero. Validation finishes before writes.
The generator does not turn overlapping alternatives into interchangeable
pointer targets. It leaves a union with any const alternative entirely
untouched and requires matching destination values. In particular it never
writes the dentry name's const view or clears its enclosing object. Retained
pointer-free numeric union storage still copies by representation, independently
of neighboring typed pointers. Populated pointer unions refuse migration.

Ordinary contained references are compared with actual typed subobject
addresses and rebuilt with typed assignments. Top-level const may be added to
an address, as C permits; const may not be dropped, and nested qualifiers and
pointer-domain tags remain part of the match. This repairs the real refusal
of the inode's pointer to its owned operations table. The four populated
references are `proc.pid`, `inode.i_op`, `dentry.d_inode` and, when the request
marks a live process, `pid.tasks[0].first`. Other callback fields remain NULL.
[All supported targets and offsets](dentry-layout-references.csv) are recorded;
no source pointer bits are copied through integers or byte arrays.

The existing compiled C runtime closes both supplied entries, refuses migration
while the old request is held between classification and deletion, and waits
for its actual return. A generated copy prepares the inactive record. Code,
layout contract and the two supplied registration cells publish in the same
epoch. Each trial also cancels one completed copy, executes the old version
again, then deliberately makes the second registration stale. The first
applied registration is reversed, both entries stay closed, current progress
survives, and a new transaction copies that progress before publication.
Removal reverses the two registrations. Storage stays resident.

Eight pointers into the other actual layout allocation refuse before writes.
Eight populated dentry pointer unions do likewise; their pointer targets are
valid objects in the other allocation, with no dereference during refusal.
Four nonzero added fields refuse reverse migration. Wrong candidates, tokens,
object ordinals and premature publication also refuse. The guests record 142
observations and 72 full-record comparisons for unchanged source or destination
bytes. These checks cover the supplied inventory and entries, not discovery of
all Linux aliases, locks, callback producers or layout users.

The original source entries retain independent global BTF contracts. Source
imports bind before common ABI lowering, preserving the packed-address calling
convention fixed in the preceding step. Component lowering uses canonical
callable BTF; the migration manager uses the owned-storage schema. The actual
object's storage versions must match the generated schema before packaging.
Both components' entire `.text` sections, including the originals, remain
byte-identical to the preceding group. The version-two syscall entry changes
owned-state offsets. Source admission stays at 735/708 processed instructions;
the migration manager admits at 78,953, under the unchanged million-instruction
limit. The source objects retain 411/412 instruction slots and ten function
records. No native import, KOperation, kernel change, verifier change or
whole-image run was added.

## Differential checks and measurements

The [26 checks](dentry-layout-differential.csv) compare complete separate guest
histories and independently reconstruct every normalized byte of each normal
1280-byte state using actual BTF offsets. They check all eight mode patterns,
seven classification results, live/dead deletion, cache updates and cumulative
call/batch counts. Deliberately corrupted inputs are retained and compared
exactly through refusal and cancellation, rather than interpreted as normal
source inputs. Pointer normalization checks actual target relationships; the
compiled allocation base is recovered from the dentry's inode anchor, as in
the preceding step. This does not independently validate that anchor's absolute
kernel address. Other bytes and unused pointer fields remain checked.

A separate two-guest code-only regression matches all four preceding dentry
histories, both contracts and all three objects' executable sections. Final
host diagnostics retain the existing generator suite and add 128 successful
copies and 512 refusals covering empty unions, const-address rebasing,
qualifier removal, readonly mismatch, outside references, nonzero enum values
and anonymous numeric storage. The default policy still refuses the new
union case. These are host diagnostics, not additional KVM admissions.
The final tool also reproduces the previous fair, timer and placement generated
C byte for byte.

One stronger host case exposed a general generator error: descending into an
anonymous numeric aggregate and then deleting its unnamed container could
delete the sole representation leaf. The initial tool fails the checkpoint
assertion; the final walk preserves the named storage. The final generated
*dentry* C and plan remain byte-identical to the actual inputs used in both
passing KVM guests. The final tool, source and stronger tests are retained
separately; the entire final runner was not rerun after this host-only repair.

Medians from [the timings](dentry-layout-timings.csv):

| Operation | Native | Compiled |
|---|---:|---:|
| Final generated copy | 1.765 µs | 8.980 µs |
| Publication | 2.090 µs | 11.806 µs |
| Final drain/copy/retry through publication | 149.540 µs | 844.104 µs |
| Entire closed interval, including negative controls | 868.038 µs | 3522.374 µs |
| Ordinary two-function test call | 1.246 µs | 2.560 µs |
| Component preparation | 29.368 ms | 10.255 ms |
| Old descriptor close | 77.137 µs | 87.757 µs |

Preparation includes loading and verification. Test calls include fixture
updates and the native or BPF test-run interface. Closed intervals include
observations, poisoned inactive metadata and deliberate rollback work. These
measurements neither isolate switch overhead nor establish zero ordinary-call
cost or performance close to native. The workload's native Linux trace is
recorded separately from private component execution.

## Retained evidence and failures

Raw output remains compressed under these untracked roots. The
[attempt extract](dentry-layout-attempts.csv) distinguishes host stops, failed
loads and executed requests; [results](dentry-layout-results.csv),
[verifier counts](dentry-layout-verifier.csv), [program IDs](dentry-layout-programs.csv)
and [native workload traces](dentry-layout-trace.csv) retain the key observations.
Every CSV is below 1 MB; complete control observations are split into three
files. Canonical IR, BTF and kernel images were read in place, never copied.

- `results/rt-dentry-layout-20261014-01/`: host preparation reaches contract
  packaging, which refuses absent owned-record BTF. Component C now provides
  real storage definitions reused from the manager's maps. No KVM guest ran.
  Initial host development also retained refusals on enum leaves, const
  pointer views and the PID's anonymous struct before adding the conservative
  structural cases described above.
- `results/rt-dentry-layout-20261014-02/`: one native guest executes eighteen
  requests. Copies refuse because top-level const prevents recognizing the
  operations-table subobject; no layout publication succeeds. The refusal
  preserves the active version. This is repaired by the qualified address
  match, not an unchecked cast or pointer-byte copy.
- `results/rt-dentry-layout-20261014-03/`: native completes all 152 requests
  without failure. The compiled manager load returns `ENOSPC`; its level-two
  verifier log fills exactly 16,777,215 bytes and ends with the 78,953-work
  success statistics. The next attempt lowers only manager log verbosity;
  all three executable objects remain identical. No compiled source request
  is attributed to this failed manager load.
- `results/rt-dentry-layout-20261014-04/`: both final KVM guests pass. Manager
  logging is level one; all nine component logs per guest remain level two
  and retain both independently checked original entries. The initial
  controller snapshot and the actual lower-verbosity compilation input are
  separately retained. Final host diagnostics and the byte-identical
  generator comparison are supplementary evidence. The source closure of
  27 local C++ files and both actual compiler binary suites are archived.
- `results/rt-dentry-layout-regression-20261014-01/`: both code-only regression
  guests pass and reproduce the preceding dentry group.

The WK component compiler and the older verified runtime compiler remain the
separate frozen suites recorded in `context.json.gz`; the newer runtime
ledger-bound failure remains an independent compiler issue. The image is the
same L1 BusyBox open-boundary kernel, SHA-256
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`.
These experiments
leave complete live Linux routing, object and alias discovery, source effect
registration, populated-union migration and physical code/storage retirement
open.
