# Updating existing process bindings, 2026-10-16

Process views now explicitly rebind existing diagnostic file-backed VMAs,
including VMAs already split by Linux. A parent can update and roll back its
bindings while a forked child keeps the old policy on inherited mappings.
Two BusyBox-launched groups exercise different version sequences in one guest,
sharing the same file/page-cache data and unchanged Linux fault handlers.

The native C diagnostic's `PP_FILE_REBIND` snapshots the prepared view at FD127,
allocates one new immutable operations table, takes the current mm's write
lock, and drains readers of every affected VMA before the first pointer store.
It then replaces all differing bindings and drops the old owners' references.
Forked children retain their old tables; no shared table is modified. Nothing
fallible follows the first store, and the changed-VMA count is returned directly
rather than through a fallible userspace response copy. Policy calls continue
through Linux's existing `vm_ops->may_split` slot.

Separate native/compiled four-CPU, 2-GB KVM guests each pass:

| Observation | Per guest |
|---|---:|
| Updates / same-view no-ops across two groups and five phases | 8 / 2 |
| Existing VMA bindings replaced, including rollback | 150 |
| Policy-result checks, including old child bindings | 128 |
| Rejected updates / subsequent unchanged-policy checks | 4 / 8 |
| Private COW parent/child pairs | 40 |
| Private / shared alias bytes checked across phases | 20,971,520 / 5,242,880 |
| Final backing-file bytes checked | 524,288 |
| Earlier object/file policy regression checks | 1,002 |

After all table/source handles close, both policy graphs remain alive with
mappings alone, then with child mappings alone. Both disappear after the final
child unmap. Full private snapshots and final backing-file reads confirm COW
isolation; the shared-file writes are visible across groups and generations.
Fresh interior split points ensure every policy check actually reaches Linux's
split-decision call, even after earlier allow phases fragment the mappings.

The same live compiled RT manager keeps the real `special_mapping_split` entry
linked throughout; entry-target readbacks, switch, restore and close pass.
Its publisher handles 18 requests: eight tables publish, ten refuse. The
entry/publisher roots verify at 176/21 processed instructions. Per-process
policy graphs verify at 6/8 instructions, two functions each, once per version;
updates reuse their verified code. These remain the original constant-denial
body and an intentional allow variant; neither dereferences its VMA argument.
Only the per-process view graphs demonstrate physical retirement; the two
separate RT entry graphs retain RT's older lifetime rules.

Compiled callback batch medians are **2.139 ns deny / 2.158 ns allow**, versus
**1.533 / 1.523 ns native**. Each version pools 640 windows of 1,024 calls
across both groups and all five phases. A dedicated, unsplit real VMA supplies
valid arguments after each rebind. Lookup and locking precede the timed loop.
These are callback-plus-loop window averages from one measured code copy per
version, not individual-call tails, a causal speedup or zero-cycle overhead.
The original 71-byte caller prefix remains byte-identical to the previous
image: rebinding adds no per-call version-selection instructions; ordinary
stock JIT prologues remain. [Costs](../../archive/experiments/pp-process-versions/rebind-data/costs.csv),
[phase distributions](../../archive/experiments/pp-process-versions/rebind-data/phase-costs.csv),
[caller comparison](../../archive/experiments/pp-process-versions/rebind-data/call-path.csv).

The update unit is one mm, so tasks sharing an mm update together. FD selection
is a separate caller action; this is not an atomic FD-selection/mapping or
multi-process transaction. The bounded test has no concurrent threads in one
mm and is not a general race proof. Native attachment/rebinding remains an
experimental carrier. RT publication and policy bodies execute as verified
eBPF; page-cache/COW algorithms remain native Linux. General direct calls,
anonymous/shmem or filesystem-specific operations, and adoption in RT's full
current workload remain open.

Raw image build: `results/pp-rebind-image-20261016-01/`. Paired execution:
`results/pp-rebind-20261016-01/`. The focused image appends two native C objects
to the retained RT aggregate using normal Linux native linking/BTF generation;
there is no whole-image eBPF batch or kernel/verifier/budget change. Identity
is Linux 7.1.8 #6, Clang/LLD18.1.3, CONFIG_NET=n, with the older pair-entry API
and historical 2,048-subprogram cap. One/two-function graphs do not establish
pristine upstream-budget admission. Exact image, objects, tool snapshot,
verifier/JIT output, compiler versions, commands and guest logs are compressed
in those roots; the unchanged matching SDK remains in
`results/pp-rt-image-20261016-04/native-sdk.tar.gz`.
[Outcomes](../../archive/experiments/pp-process-versions/rebind-data/outcomes.csv), [phases](../../archive/experiments/pp-process-versions/rebind-data/phases.csv),
[refusals](../../archive/experiments/pp-process-versions/rebind-data/refusals.csv), [lifetime](../../archive/experiments/pp-process-versions/rebind-data/lifetime.csv),
[RT journal](../../archive/experiments/pp-process-versions/rebind-data/rt-integration.csv), [requests](../../archive/experiments/pp-process-versions/rebind-data/requests.csv)
and [attempts](../../archive/experiments/pp-process-versions/rebind-data/attempts.csv) reproduce through `rebind_report.py`.

After evidence commit `52a1de4ad` reached origin/main, the owned build tree was
removed with no live cwd/file/mapping references. The
[retirement extract](../../archive/experiments/pp-process-versions/rebind-data/build-retirement.csv) records 475,545,600
allocated bytes of removed outputs. Exact image/raw evidence and borrowed
inputs remain; no `.build/pp-*` tree remains. Raw retirement record:
`results/pp-rebind-20261016-01/build-retirement.json.gz`.
