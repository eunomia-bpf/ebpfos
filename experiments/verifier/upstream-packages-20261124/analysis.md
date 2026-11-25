# Whole-component normal verification and execution tiers

This experiment answers RQ2 and RQ5: how much of each actual upstream package
passes the stock verifier, and whether a replacement and rollback execute
those programs in the verified tier. It follows the Native and AOT retirement
regressions. Kernel, image, Native baseline and verifier budgets stay frozen.

The existing loader defaults to trusted loads for every publication, even
when the manifest says verified. The explicit experiment option
`image-link --load-verified-tiers` requests normal verification for manifest
verified/auto entries, keeping the existing trusted retry and its refusal
receipt. The shared network runner forwards it only when explicitly requested.
Normal loads use the same target binding and BTF stack path as verify-only;
trusted entries keep their prior path. No standalone checker runs in the
publication path, and no pipeline or image-build command selects this option.
This is a host loader mode for the coordinator08:02 experiment, not a new
admission gate. The actual kernel-returned execution_tier, context flags,
program IDs, publication and restoration receipts determine the result.

Native virtio mixed-tier guest1338/trial1795524351975732544 is submitted
after actual CLI/generated-shell dry-run0. Its first-census request set is
21 verified and80 trusted (78 refused,2 stopped proof attempts still open).
The unchanged whole-virtio11x30s/10-update HTTP/Redis arm holds program
references through guest shutdown and captures loader inventories. It
produces no components or image. This submission supplies no actual tier,
publication or restoration result; concurrent census work also precludes
an isolated performance comparison. The two unknown-only proof replays
remain separate and cannot overwrite a prior known verdict.

## Current inputs and limits

Native2470 and AOT2395 ext4 runtime bytes are restored from Git on will, each
842 entries. The earlier assertion that retained virtio-net had only metadata
was incorrect: its per-file Git transport includes the actual compressed
runtime objects. Job1289/trial1795513030836073198 restores101 entries and205
runtime files using the existing restoration tool, missing0 and transport
source-size differences0. It copies already-gzipped object bytes unchanged
and decompresses only files originally stored as plain text. image.tsv joins
entry metadata to those actual merged load objects; originals are retained.
No codegen, linking, producer or image build runs. The earlier unsupported
missing-runtime conclusion is replaced by this actual transport result.

retained-virtio-restore/ records every copy and remaining reference:59 unique
producer IRs and94 separate constant-pool intermediates are absent (195
entry-reference rows). They are not among the205 runtime files; they remain
missing for source/effect inspection rather than being silently discarded.
The runtime map points at merged load objects, not those unavailable producer
intermediates. Config/commands now point at the restored runtime transport.

The inputs-restored marker and both frozen boot executables have arrived.
Normal census execution follows the first Native/AOT held-version boots.
Native1303 is complete and AOT1306 is running; approved map_create versions
and capture bpftool are now available. The actual runtime census requires
no original-unit restoration and no full marker. No normal-verifier share
or mixed-tier guest success is claimed yet. Config.json records the
existing log15/6144MiB/4vCPU/4worker/60CPU-second/512-entry census settings.
Incomplete loads remain a separate population from stock verifier refusals.

| Step | Result |
|---|---|
| Data and run ordering | prepared |
| Explicit host loader mode | host build1273 rc0;144 controls1274 pass; guest validation pending |
| Normal-verifier counts and classes | ext4 Native45/130/661/6; AOT46/131/660/5; virtio Native21/78/0/2 and AOT21/78/0/2 verified/rejected/incomplete/infrastructure |
| Verified-tier replacement and rollback | Native virtio1338 passed:21 verified/80 trusted confirmed in kernel,96 entries/6 tables published and restored, errors0/0; ext4 pending |

Native unknown-only virtio1333 completes with two load-infrastructure
results again: child SIGKILL, no normal syscall verdict, exact kill source
absent and no retained kernel OOM. Virtio-native-retry-1333/ preserves the
two-entry replay separately. The full Native101-entry population remains
21 verified/78 rejected/2 open; no further identical replay is scheduled.

Virtio-aot-first/ retains1315's actual101-entry result and both stopped
attempts: virtnet_destroy_page_pools and virtnet_get_strings. As in Native,
their child status is SIGKILL with no syscall outcome or exact kill-source
record; no guest OOM appears in this kernel log. They remain open separately
from the78 stock refusals. Virtio-aot-retry20.json records the actual dry-run0
for these two entries, using the same per-load settings and original bytes.

The existing census-tier preparation now accepts supplemental census files
for absent/unknown exact object/program/function keys. It preserves every
prior fully known verdict and keeps ambiguous groups trusted. This lets a
small unknown-only replay supplement the original population without
overwriting its raw counts. Existing144 host controls1334 pass, including
preservation of a known refusal against a supplemental accepted row. Data
preparation1335 returns0 for the first Native virtio census, requesting21
verified and80 trusted entries. These are requests; the actual loader and
kernel receipts are still required for execution-tier claims.

ext4-native-first/analysis.md retains the first normal Native result and its
two failed guest causes:600s inactivity without final export for batch000,
and actual guest OOM kills in batch001. The667 open entries will be replayed
in smaller guest partitions through the same existing census, keeping all
per-load settings and the original records. This first45/842 confirmed share
is a lower bound; incomplete/infrastructure entries remain separate from
ordinary verifier refusals.

Native-only retry1329/trial1795521923910752908 is queued after1315, selecting
exactly667 unknown entries with --retry-census and --batch-size20. Its dry
run returns0; the existing focused census test1328 passes. No new verdict is
claimed at submission. native-retry20.json retains the exact unchanged
per-load arguments and the explicit guest-partition change.

ext4-aot-first/ retains the corresponding46 verified/131 rejected/660
incomplete/5 infrastructure result. Its two guest failures again retain
600s inactivity and guest OOM evidence. The665 unknown AOT entries use the
same isolated replay, with no inference that46 versus45 is a kernel-mode
effect; the retained Native/AOT packages have different entry ABI bindings.

After actual four-command dry-runs returned0,1312–1315 are queued in the
recorded order behind AOT1306. queued-runs.json gives exact trial/dependency
paths. They use unchanged log15/6144MiB/4vCPU/4load-worker/60CPU-second
settings and the existing memory/core guest-width calculation; each job
declares16GiB. No census verdict is available at submission. Each invocation
is verify-only with image CC/LD/AR0/0/0, and publishes no component.

## Virtio stored-address retirement inventory (RQ2/RQ5)

While the full Native retirement prerequisite runtime bytes are restored,
1290/1291 run the existing standalone callback_release survey on the actual
101 virtio-net objects. It reads59 unique ELF address-sink records,0 object
errors:20 direct memory stores,33 call arguments,3 stack stores and3
unresolved materializations. These are static sites, not executed callbacks.
Retained operations.tsv supplies48 table-field bindings across six tables.
The reviewed automatic stored-site output has80 rows; generic synchronous
call arguments are not all promoted to persistent registrations.

Manual source review adds one independently justified site for
virtnet_rx_dim_work: the object materializes it in virtnet_probe at instruction
1072, with BTF candidate source line6208. The frozen C API accepts it as
argument6 of net_dim_init_irq_moder, stores it in irq_moder.rx_dim_work,
then net_dim_setting installs it in receive_queue.dim.work.func. The simple
five-register ELF sink walk leaves this materialization unresolved; that
raw limit is preserved. stored-sites-reviewed.csv contains the80 automatic
rows plus this labelled source-handoff row,81 known sites/76 names. This
includes an integer identity address use, not76 observed invoked callbacks.
No59-IR census or complete escape-analysis claim is made.

The Source review and common contracts are data in callback-fields.json;
all code remains in the existing top-level standalone verifier. Important
object lifetimes are:

| Stored class | Required before code-owner references can end |
|---|---|
|Config/rx-mode work and DIM callback factory|Remove future scheduling and factory uses; cancel/drain work while code stays held; a live netdev can recreate work later|
|NAPI poll and watchdog timer|Stop producers/IRQs and NAPI polling, drain scheduled polls/timers, and remove live poll slots before reclaiming|
|Virtqueue callback descriptors/slots|Temporary vqs_info descriptors feed persistent queue callbacks; disable notification, synchronize in-flight IRQ users and delete unreachable queues before final release|
|IRQ affinity notify/release/work|Unregister the notifier, cancel/drain its work and account for its final kref release callback|
|Page-pool delayed release|Outstanding RX pages can keep retry work alive after queue/device teardown; keep code through last page return and final retry completion|
|devres release/free|Keep callbacks until device resource teardown and all release/free invocations finish|
|RCU/irq_work/once or generic work|Stop new enqueues/requeues and use the corresponding barrier/drain after the last producer; an ordinary module ref is not a BPF program lease|
|Operations-table fields|Withdraw affected fields and wait for readers/in-flight users; independently account for pointers copied into long-lived objects|

virtqueue_resize/reset recycle callbacks in the reviewed frozen implementation
are called synchronously inside those functions. Their argument records stay
in address-sites.csv, with no new persistent slot inferred merely from an
argument. Likewise not every generic/helper address resolves to private BPF
code: exact ownership still requires loader/JIT relocation observations.
Whole-version retention is the conservative authorized rule while coverage
and target ownership remain partial.

1292/1293 reuse the existing holder's retention-plan function and join actual
transaction object/program-ID pairs with the historical2353/2354 live
inventories. Each image has101 candidate programs (the outer map_create
owner is excluded),101 object bindings and81 known sites with0 unmapped
objects. Per image, the retained observations sum2,968,980 bytes_jited and
1,486,848 bytes_memlock. Keep these two reported fields separate: neither
their sum nor two separate guests is an actual physical retention increment.
The plans create no holder, and historical IDs are never reused in a new VM.

1294(AOT)/1295(Native) invoke the existing obligations checker on those
descriptions and their actual retained pre-unlink state. Each81-site coverage
table is open: no matching independent holder PID/FD/fdinfo record covers
the version through retirement. The live pids/program snapshots establish
resident graphs, not a post-rollback holder lease. Full retirement also lacks
complete Source escape coverage, old-object/queued/running callback closure
and a coherent retirement snapshot. All10 whole obligations per description
remain open in these retained evidence runs. This is a missing-evidence
result, not162 callback faults, a new admission rule or a fresh will binding
measurement. The direct per-site reasons, retained plans and full reports
are in retained-virtio-restore/; original2353/2354 captures stay unchanged.

All1290–1295 jobs return0, CC/LD/AR0/0/0, no guest/producer. For any future
publication of this package, acquire one program-FD lease per actual graph
before detach and retain all101 graphs while old slots remain reachable,
using the existing experiment holder. Do not release on logical rollback,
controller exit, a delay or one flush. This finite inventory and reference
review is complete; normal-verifier execution still follows both actual
retirement regressions.

Only selected component versions and host/workload tools may be built;
image CC/LD/AR remain0/0/0. Report host compilation separately. Retain program
references and the callback witness for the ext4 replacement arm. A verified
label does not supply the loader-side composition or escaped-address drain
premises, which remain independent report-only obligations.

Host1273 rebuilds only image-link (one C object/link plus existing userspace libbpf make); image CC/LD/AR0/0/0, host compilation nonzero.1274 passes144 controls, including default/explicit command forwarding and shell syntax. These are preparation results and establish no kernel verification or publication outcome.

The existing tools.aot.prepare now offers --files PACKAGE/files.json --census CENSUS/diagnostics.json --output TIERED_PACKAGE. It changes only plan tier requests, preserving every runtime file and all binding columns. The full object/program/target tuple supplies census correspondence; aliases of the same program request verified only when all have recorded verified rows. Refused, incomplete and absent records remain individually reported in tier-requests.csv and request trusted loading. This is data preparation, not an extra verifier or refusal. The explicit loader mode still asks the stock verifier again and records any trusted retry.

Host control1275 stopped at the existing10s child wait while its100 fdatasync calls used the shared persistent volume during restoration. Its ready record and partial writes remain in results/loader-obligations/census-tier-controls-20261124. The regenerable host-only file fixture now uses node scratch; ready/write/completion evidence remains under results. The guest I/O phase and all frozen settings are unchanged. This is a host control I/O timeout, not a guest/verifier verdict.

Node-scratch repeat1276 also reached its10s host wait after42 completed fdatasync calls. Host controls now exercise one round of ten original inodes/writes, which covers the FD/barrier behavior without rerunning the100-I/O guest workload. The actual guest default remains ten rounds/100 triggers and its11x30s segments are unchanged. Raw failed controls1275/1276 remain; neither is a kernel or verifier verdict.

Focused host1277 passes145/145, including census object/program/target correspondence, unchanged runtime maps/binding columns, ten kept inodes and the post-loader barrier. This final host population replaces the earlier144 controls; repeated runs are not extra behaviors. No kernel normal-load or replacement/rollback result has arrived.

The explicit verified request also clears any pre-existing trusted bit in program flags before the stock load; all other flags stay unchanged. Tiered file maps retain references to the original optional entries/catalog metadata for later capture, alongside all original runtime inputs. Source metadata and runtime object bytes are reused, not recompiled or copied into another build.

After the final flag/metadata change,1278 builds the host loader successfully and1279 passes the same145 controls. Four exact census commands pass argument dry-run; virtio maps are explicitly absent in those previews. No image target runs and no new verified share or guest execution is claimed.

## Virtio normal-load comparison closed with named open rows

AOT unknown-only1337 ends with the same two stopped proofs as Native1333.
Virtio-final-counts.csv records each original101-entry package as21 verified,
78 rejected and2 open (confirmed20.79%). Both virtnet_destroy_page_pools and
virtnet_get_strings lack a normal syscall verdict and the exact per-child
SIGKILL-source record. There is no guest OOM/panic/soft-lockup observation
for either replay. No further identical replay is scheduled. Native actual
publication1338 supplies the required one mixed-tier replacement/rollback;
this does not claim an AOT publication. The ext4 unknown-only results and
corresponding ext4 verified-tier execution remain outstanding.

## Native ext4 small-guest replay and mixed-tier run

[ext4-native-retry-1329/analysis.md](ext4-native-retry-1329/analysis.md)
reports the completed667-entry replay and the original842-entry join:
106 verified/405 refused/310 incomplete/21 infrastructure, confirmed12.59%
verified and331 open. Twelve timeout guests and12 exported OOM guests remain
separate. Every open row names its missing direct result, terminating
diagnostic, or child termination-source join. No further identical retry is
scheduled here. AOT1331 is still running and retains its separate population.
Data-only1385 prepares106 verified/736 trusted requests; actual ext4 mixed-tier
replacement1386 is running with original workload and held references.
Its actual execution-tier and full outcome are pending.

## Actual ext4 verified-tier result

[ext4-native-tiered-1386/analysis.md](ext4-native-tiered-1386/analysis.md)
now confirms106 verified/736 trusted in both loader and kernel,normal/trusted
flags1024/3072,800 entries and36 tables published/restored with0 errors,
23 successful builds and application checks0. All842 fresh holder references
match;100 complete post-loader callbacks include9 writer-time correlations.
This closes the requested Native ext4 actual mixed-tier publication step;
AOT unknown-only census remains separate and incomplete proofs stay open.

## AOT ext4 census completed

[ext4-aot-retry-1331/analysis.md](ext4-aot-retry-1331/analysis.md) closes the
665-entry replay: joined842 has99 verified/375 ordinary refusals/353
incomplete/15 infrastructure, confirmed11.76% and368 explicitly open.
All368 missing records,15 console timeouts and8 exported OOM batches with
28 kills remain named, with full diagnostics/raws. Ext4-final-counts.csv
records both whole-package joins and the separately observed Native1386
publication. Earlier running/pending statements above describe preparation;
1331 and1386 are now completed. No additional identical replay or AOT
publication is claimed. Image CC/LD/AR0/0/0, producer0, RQ2/RQ5.

## AOT verified-first publication preparation, November25

Following coordinator23:45,1556 previews and1558 writes the existing
AOT census-derived tier map:99 verified requests and743 trusted requests
for842 programs.375 ordinary refusals and368 still-open normal proofs
remain separately recorded. No source/IR/object is rebuilt.1559 previews
the original eleven30-second segments/ten policy updates,with matching
AOT syscall map_create prerequisite,whole-version holder and callback
witness; shell syntax returns0. New userspace meminfo observations do not
change settings. The guest command is in ext4-aot-tiered-run.json and
will be submitted after case3's timed40-arm cohort has a queue ID. No AOT
verified-tier publication/execution result is claimed from this preparation.
