# Fresh per-process policies reach both running SQLite workers

The shared named pipeline now delivers newly linked component views to persistent
application workers after launch. Each worker uses its own runtime owner and
private pipe/pidfd transfer, trials and rolls back both fresh views while retaining
a file alias, then runs the unchanged packaged SQLite CLI under the selected
policy. The producer unlinks, commits and retires all eight candidate roots before
releasing the query batches. The workload root also closes its owner before those
batches. Ordinary component calls acquire no operation from this change.

Both fixed32-block, probe-free comparisons beat all three tested uniform
placements. With the peer policy held constant, scans prefer eager population
and lookups prefer original behavior. The mixed pair's median completion improves
**4.88% and5.37% over the fastest tested uniform choice, original**.

| Repetition | Mixed | Uniform original | Native selection | Uniform eager | Mixed/original paired95% interval | Wins | Worst mixed/original window |
|---|---:|---:|---:|---:|---:|---:|---:|
|1|42.259ms|44.426ms|46.877ms|210.516ms|0.9243–0.9852|22/32|3.36x|
|2|40.196ms|42.479ms|43.462ms|198.012ms|0.9325–0.9591|30/32|2.04x|

All six mixed/native/original/eager paired intervals are below parity. Reverse
placement remains in the complete tables. No tail trimming, universal optimality
or no-loss claim is made. These are application windows, including CLI creation,
loader, queries, validation and wait; they exclude compilation/loading and cold
selection. They do not measure per-call binding overhead. Chronological placement
and unrelated host guests remain potential sources of variation.
[Comparisons](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/comparisons.csv),
[all windows](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/pairs.csv),
[application tails](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/application-distributions.csv).

For the policy-conflict control, keep lookup-original fixed and compare scan-eager
in mixed placement with scan-original in uniform-original placement. Scan median
falls5.66%/5.45%, with paired intervals below parity. Keep scan-eager fixed and
compare lookup-original in mixed placement with lookup-eager in uniform-eager
placement: lookup median falls92.73%/93.49%, again with paired intervals below
parity. This tests the two declared policies in this shared workload, not every
possible adaptive implementation. [Held-peer comparisons](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/policy-conflict.csv).

**Two existing export names; new linked names0.** The frozen committed72c8ca0cd
ledger contains3,696 linked names and is unchanged by this step. Per-call cost
remains unmeasured. Full PoCs5/6 remain unaccepted: original/eager population
policies still call the native lower VM writer, and this read-only experiment
does not supply independent compiled mutable algorithms, layout migration or
joint shared-write inversion. [Summary](../../archive/experiments/rt-live/live-delegation-20261019-01-data/summary.csv),
[headline](../../archive/experiments/rt-live/live-delegation-20261019-01-data/headline.csv),
[explicit compatibility limits](../../archive/experiments/rt-live/live-delegation-20261019-01-data/compatibility.csv).

## Actual routing and shared-state checks

The six accepted KVM boots are three separate-native/compiled pairs: one observed
one-block pair and two fixed32-block pairs without probes. Together they pass
**1,300 CLI batches,70,200 query results,192 compatibility checks,108 VMA/unmap
checks,192 failed-open/retry checks and12 stdout/database-hash comparisons**.
All650 paired windows have positive measured application overlap. Both groups
retain the same67,268,608-byte read-only inode; every result and the before/after
whole database hash agree with native. Each stable worker PID imports two fresh
views and trials/restores them at its idle boundary. A retained shared-file alias
matches its original bytes before, during and after both trials.
[Checks and counts](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/acceptance.csv),
[worker trials](../../archive/experiments/rt-live/live-delegation-20261019-01-data/worker-trials.csv),
[delegation records](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/delegations.csv).

The observed compiled guest records **1,208 workload entries**, including
**1,136 CLI calls through fresh versions3/4**, with both exports witnessed under
both versions in both process groups. The CLI calls happen after producer
retirement and the final release message. Application policy labels1/2 remain
original/eager; imported view slots3/4 and actual observer versions3/4 are separate
records. New graphs are loaded after the actual worker-launch receipt, and the
named offer receipts identify their candidate bindings independently of the
application's labels. Old versions1/2 only supply setup/compatibility work here.
The unobserved guests do not earn a fabricated per-call count.
[Actual entries](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/entry-attribution.csv),
[named receipts](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/live/named-commands.csv),
[offers](../../archive/experiments/rt-live/live-delegation-20261019-01-data/offers.csv).

Every final compiled guest retires eight resident candidates, drains its complete
owned process tree, and reads ENOENT for all eight root program IDs. The observed
arm explicitly detaches its eight removable probes after join. Task-only leases
supply retention in the two probe-free guests. Program-ID exhaustion observes
reference release rather than physical JIT-page reclamation.
[Lifetime readback](../../archive/experiments/rt-live/live-delegation-20261019-01-data/lifetimes.csv).

## Generic cooperative transfer

`rt_cooperative_delegate_begin` duplicates the offered descriptor before sending
its number on a private pipe. That separate source lease stays live through
acknowledgement. `rt_cooperative_import` uses the existing Linux pidfd_getfd
permission check, appends the received CLOEXEC capability, and acknowledges its
local slot. Import does not select code or establish compatibility; ordinary
begin still invokes the L1 view/context checks. A native view carries no fd.
`rt_cooperative_delegate_finish` accepts the expected slot and releases the source
lease only after a valid acknowledgement. A missing, short or wrong-index reply
retains it. On failure, stop using that channel; explicit release is allowed only
after the caller drains its receiver. This is a supplied cold ownership contract,
not automatic remote quiescence or a proof of arbitrary lifetime safety.

Private channels have one serialized sender/receiver. Copied owners and pending
trials refuse before message consumption. One host control retires the original
source and reuses its fd for a different file while the outgoing lease still
refers to the intended bytes. Other controls retain leases on bad replies, check
native and malformed offers, fork-owner refusal, pending receive and EPIPE without
SIGPIPE. **79 distinct host controls pass and one historical-manager case skips**.
The changed descriptor-reuse case and its six companion controls pass again after
that refinement; these are80 distinct cases, not87. Actual positive pidfd/view
transfer is established by KVM rather than inferred from host diagnostics.
[Controls](../../archive/experiments/rt-live/live-delegation-20261019-01-data/controls.csv).

There is one loader/switch entry, `tools/rt.py run`; the existing SQLite plan
emits the ordinary named commands. This adds no per-function runtime handling,
private verifier/JIT/code cache, kernel patch, native declaration, KOperation,
verifier semantic/budget change or whole-image batch. Candidate source graphs are
reused, then independently loaded/verified on the actual image. The shared
runtime client and application are rebuilt; this is not a new compiler-rule or
policy-compilation experiment.

## Retained diagnostics and identity

Raw: `results/rt-live-delegation-20261019-01/`. Eight KVM boots are retained:
six accepted boots above and an initial two-boot socket diagnostic. Native exits4
in setup before workers; the compiled launch cannot acknowledge worker readiness.
The first implementation required AF_UNIX sockets, while the inherited full native
configuration has CONFIG_NET disabled. The fixed pipe version runs the same
setup/workload without changing the image. The socket diagnosis follows from that
configuration, exit point and code comparison; its raw syscall errno was not
recorded. Both initial binaries and source are retained in socket-attempt.zip;
that pair receives no execution or benefit credit.
[Every boot](../../archive/experiments/rt-live/live-delegation-20261019-01-data/boots.csv).

Before those boots, a host build lacked sqlite3.h. The matching retained3.45.1
header and library repair the build without installing packages. The application
uses static libbpf/ELF/compression libraries and the retained dynamic SQLite/libm/
libc libraries, launched through the staged loader; the unchanged CLI uses the
same loader. An input-hash setup also initially rejected the plan-owned sample
file outside the build root; relative plan names repair that before KVM. Both
setup diagnostics remain. Only the retained socket attempt and final fixed
applications are execution inputs; the missing-header command built no application.

The reused image remains kernel28f4a530b0, Linux7.1.8, LLVM18.1.3,
FILE_LOCKING=y, SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
Its inherited2,048-subprogram ceiling versus upstream256 is unchanged. The control
plane source snapshot is72c8ca0cd with owned overlays; compiler/kernel/input
identity and source snapshots remain in the raw archives. Before-launch hashes
match across all final application runs. [Inputs](../../archive/experiments/rt-live/live-delegation-20261019-01-data/price/inputs.csv).

Use the existing `plan.py --live-offers --sqlite-cli PATH --catalog-index INDEX`,
with one observed block and two fixed32-block plans, through `tools/rt.py run`.
A dynamically linked application needs the recorded loader prefix in its ordinary
argv/native command data and matching staged libraries. Extract without new guests:

```sh
python3 experiments/rt-live/live-delegation/analyze.py \
  --raw results/rt-live-delegation-20261019-01 \
  --out archive/experiments/rt-live/live-delegation-20261019-01-data
```

The33 core CSVs total242,136 bytes; each is below1MB. Native protocol rows
are marked separately: the twelve actual compiled delegations are not added to
the twelve native baseline protocol rows as execution credit.

Landed evidence: `a04382c38`. After push, retired 3,882 own
regular files/1 symlinks (136,467,572 logical bytes).
All33 core CSVs reproduce byte-for-byte from member-SHA/CRC-checked outputs.zip
before and after deletion, with zero new compiler/KVM calls. Both input/output
archives remain. Two RT roots remain, each below3GB. The largest inactive RT
output archive, prior memory-versions outputs.zip (2,177,255
bytes), was also retired after58 core CSVs reproduced exactly. Its analysis,
extract and inputs.zip remain;complete old output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/live-delegation-20261019-01-data/retirement.csv).

On subsequent late-offer repair `4799e7234`, this run's pushed
outputs.zip (4,775,160 bytes), the largest inactive RT
output archive, was retired after33 core CSVs reproduced byte-for-byte. The
analysis,extract and inputs.zip remain;earlier full-output replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/late-offer-20261019-01-data/retirement.csv).
