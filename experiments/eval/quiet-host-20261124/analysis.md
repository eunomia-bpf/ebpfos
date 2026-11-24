# Quiet stock/Native/AOT timing preparation (RQ6/RQ2)

Coordinator2026-11-24 17:02 requests matching quiet windows after case3.
The earlier1395 stock cohort is a first look: it overlaps AOT census1331
and retains its load1 peak14.8. Its measurements stay in stock-linux-20261124/
results-1395 and are not renamed quiet. Earlier pair-only preparation stays
in pair-preparation.json and its original dry-run captures.

## Cohort and shared runner

Config.json contains four actual commands for nginx,PostgreSQL,Redis and
libbpf. Each runs ten stock→Native→AOT cycles,30 arms per command,120 arms
over the table. No unrelated will job runs during these windows. The groups
holding stream discovery and retirement work stay paused, and only the
selected table job is started after the actual case3 qualifications and40
clean timed arms. No automatic queue gate or host-load threshold is added.

The existing applications.py and compilation.py implement the triple order;
the same execute/guest/pinning/observer paths stage and run every arm. The
old default Native/AOT pair mode and single-image mode remain available.
Workloads,2GiB/four vCPUs,CPU0–3 pinning,5s service warmup,30s wrk/pgbench
windows,one million Redis SET/GET requests,ten cycles and compiler-j4 remain
as before. The separate ext4 Native within-boot command remains eleven30s
segments/ten updates with held references; it is not included in the120-arm
three-kernel application table.

Every arm retains actual kernel path/size/mtime,command/export/serial/output,
pinning,host load stream,vCPU schedstat wait deltas,guest CPU counters,
metrics and system release/cmdline/modules/mitigations/read errors. System
description runs outside the workload window for all three kernels. A
failed read,failed arm or partial cycle stays in the raw record; a completed
triple's ratios never replace any arm's absolute values. Requested c642
config metadata is distinguished from actual stock release/boot path.

Applications record the direct value ratios AOT/stock,Native/stock,AOT/Native
for every metric and cycle,with their medians/minima/maxima. Thus a throughput
ratio above1 means greater throughput,a latency/wall-time ratio above1 means
longer time. The historical cost_ratio column retains its original meaning
for the Native/AOT pair; the three explicitly named value ratios carry the
requested comparison. The compiler reader similarly joins the three wall
times by cycle. All arms remain in raw/cycle directories and output CSVs.

## Separate stock input, unchanged c642 outputs

Job1407 returns0,reading the same pinned official Ubuntu mainline package
as1395 and retaining only its17,478,144B boot member as inputs/stock.vmlinuz.
The matching519,169B overlay.ko already exists under inputs/stock-modules;
only stock compilation arms load it, before their unchanged data-disk setup.
No stock source/build tree is created,no kernel/module is compiled,and the
Native/AOT c642 slots are not swapped. Stock-input-1407 records the actual
four input paths and the official package member. This follows the17:02
clarification: the stock binary is a baseline input,beside the one c642
Native/AOT built set. It supersedes the historical single-slot run plan for
future measurements. Earlier slot restoration receipts remain unchanged.

## Focused preparation evidence and limits

All four triple command previews return0,including application Bash syntax.
Host control1406 passes the existing measurement test node in3.807s,including
stock input staging without modifying the Native slot,stock-only module/
boot selection,the six-arm/two-cycle order fixture,and the three ratio
fields. No new test node is added. Misnamed invocation1405 fails before any
test runs; its error and corrected1406 result are both retained in controls/.
These host fixtures and previews establish no KVM timing result.

Current new triple guests0,image CC/LD/AR0/0/0,producer0. The old config
comparison and actual per-arm runtime state remain part of the stock
comparison's interpretation. No quietness or isolated compiler cost is
inferred from this preparation. Next: read actual case3 results,then execute
the120-arm table alone and publish all three requested ratios per metric.
Frozen settings,paper and design files stay unchanged.

Final source control1408 on244974a177 returns0 in3.373s after adding the
stock error-counter summary control. It repeats the same existing test node,
adds no node,and retains the earlier1406 pass and1405 invocation error.
All evidence is under controls/1408. Triple KVM arms remain0; this is host
preparation,not a result for any kernel or application.

## Two will lanes and the requested quiet marker

Coordinator19:32 assigns case2 agent loop,case5 and W2/W3 to USECASE.
VERIFY keeps case3 timed arms,item26 triples,retirement,W1 and item21.
The planned timed commands now pass --quiet-lock with the shared path
/workspaces/.agent-state/coordinator/quiet.lock. The common CLI wrapper
creates the marker exclusively on entry,records its owner PID/program,
and removes it on normal return,exception or handled SIGTERM. Dry-run/help
creates no marker. The guest compilation payload remains independent of
host tools and does not acquire another marker. No image pipeline or
queue dispatch policy changes.

Host node1424 passes in3.740s,testing normal/exception removal and dry-run
absence; four triple command/shell previews return0. Actual timed guests
remain0. The case3 complete-command preview records missing
raw/final-real-components/loop/candidate/files.json while producer1400
still runs; no placeholder package supplies that missing input.

Before actual timing,finish already active functional guests and heavy host
work,then own the marker for the whole timed invocation. USECASE starts no
new guest/heavy host work during VERIFY's quiet window. A SIGKILL cannot
run cleanup; an orphaned marker's PID identifies the stopped owner for
manual recovery. No host-load threshold or new compiled-function gate is
introduced. Workload parameters and the frozen paper remain unchanged.

Priority after case3 is USECASE's case2 agent loop,then this item26 table,
as specified19:15 and the19:32 task split. Release the marker after case3
and publish its actual result/handoff before starting the triple table.
VERIFY's remaining functional repetitions or source preparation may run
outside another lane's timed window. No case2 or case5 guest is duplicated.
