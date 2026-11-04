# Remove forced conversion calls from the concurrent paired component

Raw: `results/rt-groups-inline-20261019-01/`. The earlier stricter baseline is
[fc1ef1fc5](groups-service-fresh-20261019-01-analysis.md),whose98,304 requests
pass after poisoning every output. This step changes one C source attribute:
the paired component's conversion helper is always_inline instead of noinline.
It keeps from_kgid_munged,invalid-GID/overflowgid handling,pair writes,odd tail
and ordered scalar retry on pair faults. The two algorithms remain original
scalar Linux getgroups and paired gather/copy. This is a source-version
optimization,not a compiler-wide performance rule or new linking exception.

The actual public source→verify→prepare command rebuilds the paired version
from its configured original kernel/groups.c Kbuild recipe and completely
admits its graph in KVM. The same common named task service then switches it
with the unchanged original scalar and incompatible writer. The old ed435a749
source/native image,compiler0d3c5f9ab with NULL64391e131,contracts,authority,
controller,poisoned-buffer application,workload phases and reader stay fixed.
The checkout kernel pin remains bb9c7a44d. No new registration,KOperation,
verifier/permission/budget change,per-function runtime branch or second runner.
[Executable inputs](../../archive/experiments/rt-live/groups-inline-20261019-01-data/identities.csv).

## Loaded code and remaining cost

The actual loaded x86 JIT removes all3 static calls to component_convert_gid:
two in the pair loop and one in the odd tail. For a successful4,097-GID query,
this removes4,097 helper calls while preserving all conversions. The previous
71-byte/21-instruction helper disappears. The bounded callback grows from
702bytes/191 instructions to783bytes/213 instructions because conversion checks
and overflowgid reads are now inline. This is a dynamic call reduction,not a
claim of smaller total callback text or a pure identity-helper removal.
The entry wrapper stays201bytes/51 instructions;two existing bounded group
functions and field-read helpers remain. Native __x64_sys_getgroups is127bytes/
40 instructions;groups_to_user has no separate native symbol in this image.
Existing native user-access wrappers remain25/26bytes plus Linux primitives.
[Loaded/native counts](../../archive/experiments/rt-live/groups-inline-20261019-01-data/code-counts.csv),
[every decoded instruction](../../archive/experiments/rt-live/groups-inline-20261019-01-data/instructions.csv),
[resolved compiled calls](../../archive/experiments/rt-live/groups-inline-20261019-01-data/calls.csv).
Raw code/ holds actual JIT slices,disassemblies and native-image dumps.
These snapshots expose remaining bounded-loop,field-read and native-boundary
work;they neither prove plain-call overhead nor measure isolated binding cost.

## Real concurrent workload

Two co-running process groups serve actual inventory/membership IPC requests
through pipes,sharing one observed immutable group_info. Every request
poisons its entire destination before the real getgroups syscall and validates
all4,097 returned IDs,count,digest and allow/deny decision. Both mixed
assignments,uniform scalar/paired choices,native restoration and a separately
loaded scalar-copy control use the common tools/rt.py plan. Uniform choices
apply to these two selected groups,not every task in the kernel.

Four workload KVM boots (separate native/compiled observed and probe-free cost
pairs) pass **98,304 requests,768 compatibility checks and48 native-equal
output comparisons**. All native/compiled windows overlap. Version1/2/3
counters remain distinct;18,558 compiled calls are attributed to selected
servers and216 warmup-child calls excluded. One shared nonzero group_info is
observed in both groups and both mixed directions.
[Summary](../../archive/experiments/rt-live/groups-inline-20261019-01-data/summary.csv),
[per-version calls](../../archive/experiments/rt-live/groups-inline-20261019-01-data/counts.csv),
[shared objects](../../archive/experiments/rt-live/groups-inline-20261019-01-data/objects.csv),
[overlap](../../archive/experiments/rt-live/groups-inline-20261019-01-data/overlap.csv).

Compatibility obligations remain explicit:unchanged native layouts,no good
version kernel-write authority,immutable group state retained by normal Linux
credential references,no added lock order or async component callback,clients
drained before their selection changes while the peer stays independently
selected. Count/negative/short/larger arrays,invalid address and255/256-GID
fault prefixes match native. The actual incompatible count writer still fails
verification;its require-all offer refuses and leaves selection/history intact.
All rollback journals finally drain. These bounded checks do not establish
mutable competing writers,layout migration,worker/IRQ routing,or an inverse
for already completed user copies.
[Checks](../../archive/experiments/rt-live/groups-inline-20261019-01-data/checks.csv),
[complete commands/refusals/rollback](../../archive/experiments/rt-live/groups-inline-20261019-01-data/commands.csv).

## Measured benefit and open acceptance

The observer-free pair measures complete IPC request latency including poison,
server work,response validation and transport. Joint batches include client
fork,logging and drain;outer initialization,warmups,compatibility,switch and
metadata export stay outside. These are whole application requests,not
isolated kernel-function/binding medians or tails.

Uniform paired matched-native request median ratios are**0.81917/0.80513**,
about18.1%/19.5% shorter. With different algorithms active,the paired inventory
client is0.81839 (18.2% shorter),while scalar authorization is1.30382 (30.4%
longer). Reversing their assignments gives1.32015/0.79365,including a20.6%
paired-service improvement. Uniform paired joint completion is0.80698/0.77198,
about19.3%/22.8% shorter. **Mixed joint completion still loses:1.27868/1.28314**;
reversed1.27074/1.09748. Native-sham joint ratios1.00321/0.61176/0.95649 retain
substantial chronology/tail variation. All request medians,p95,p99,maxima,
matched ratios and individual joint intervals are retained,without subtraction.
[Distributions](../../archive/experiments/rt-live/groups-inline-20261019-01-data/distributions.csv),
[ratios](../../archive/experiments/rt-live/groups-inline-20261019-01-data/contrasts.csv),
[joint intervals](../../archive/experiments/rt-live/groups-inline-20261019-01-data/batch-contrasts.csv).

This run supplies an observed per-service benefit while a genuinely different
peer version shares state,plus a uniform-paired whole-batch benefit. It does
not establish conflicting best policies or mixed beats every uniform choice;
both clients query full arrays. Full usefulness2 andmutable PoC6 stay open.
The unchanged scalar regression remains a product cost. Across-run speed
changes cannot be attributed solely to the removed calls:loaded addresses and
chronology differ. No global speed guarantee or zero overhead is claimed.
**New linked names0**;one existing own-entry name with two algorithms andthree
resident copies. Complete pipe/allocation units remain unaccepted.

Re-extract through application_analyze.py --raw results/rt-groups-inline-20261019-01
--observed observed --cost cost --out results/rt-groups-inline-20261019-01/extract.
All request rows remain raw;the committed CSVs keep key tables and all quantiles
below1MB each. Disk:two RT roots below3GiB;no new raw retired before publication.
The preceding2,230-file/18,505,823-logical-byte retirement is pushed f7eb6250b.

## Independent cost-pair repeat

After25da4486c is pushed,the identical plan/component/controller/application
is loaded into two more separate native/compiled KVM boots,cost-repeat. The
same strict reader reuses the original observed pair only for its version and
shared-object witness. It does not establish another observed-call population.
Six distinct workload boots now pass **147,456 requests,1,152 compatibility
checks and72 native-equal output comparisons**;the18,558 witnessed compiled
calls are counted once. [Unique-run accounting](../../archive/experiments/rt-live/groups-inline-20261019-01-data/unique-runs.csv).
The complete source-verification KVM receipt remains separate from these
application-boot counts.

Repeat uniform-paired request median ratios are0.85868/0.85736 (14.1%/14.3%
shorter). Under simultaneous different implementations,the paired inventory
service is0.83593 and,with assignments reversed,paired authorization0.82232
(16.4%/17.8% shorter). Scalar peer ratios remain1.33626/1.28492. Uniform-paired
joint completion is0.85334/0.87097 (14.7%/12.9% shorter). Thus the paired-service
benefit appears again,including while scalar is active on the shared object.
This is bounded repeat evidence,not a production performance guarantee.
[Repeat distributions](../../archive/experiments/rt-live/groups-inline-20261019-01-data/repeat/distributions.csv),
[repeat ratios](../../archive/experiments/rt-live/groups-inline-20261019-01-data/repeat/contrasts.csv),
[all joint intervals](../../archive/experiments/rt-live/groups-inline-20261019-01-data/repeat/batch-contrasts.csv).

Mixed repeat joint ratios reverse direction:0.69786/1.30766;opposite
0.71462/1.29686. The favorable first ratios accompany native joint windows
of163.48/159.35ms,versus native86–88ms in the later matching assignments.
Keep those outliers andboth directions. The actual compiled mixed windows
remain113–115ms,versus74ms for uniform paired;this establishes no mixed-policy
win over the uniform choice. Native shams0.99063/0.85354/0.95811 also retain
variation. Both clients still favor the same algorithm. Full usefulness2,
mutable PoC6 andcomplete pipe/allocation replacement remain open,new names0.

Disk:after25da4486c andfc1ef1fc5 are confirmed pushed,retire19 duplicate expanded
jobs CSVs totaling17,588,121 logical bytes. Original compressed per-arm request
rows andall current component/source/controller inputs remain;the common reader
can regenerate these derived extracts. Do not treat a repeated extraction as
another guest or observation. [Retirement](../../archive/experiments/rt-live/groups-inline-20261019-01-data/sample-retirement.csv);
full path/hash inventory is raw sample-retirement.json.gz. Two RT roots remain
below3GiB each.

After710c00f54 is pushed,retire the repeat's9 duplicate expanded
sample parts/8,453,409 logical bytes as well. The cumulative
receipt is28 files/26,041,530 logical bytes,with original
compressed request rows still retained. Correct the RT row's initial20-file
wording to the actual receipt count19 plus these9. No execution or timing is
added by this retention step.
