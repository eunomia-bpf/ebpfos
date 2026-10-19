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
[Executable inputs](groups-inline-20261019-01-data/identities.csv).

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
[Loaded/native counts](groups-inline-20261019-01-data/code-counts.csv),
[every decoded instruction](groups-inline-20261019-01-data/instructions.csv),
[resolved compiled calls](groups-inline-20261019-01-data/calls.csv).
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
[Summary](groups-inline-20261019-01-data/summary.csv),
[per-version calls](groups-inline-20261019-01-data/counts.csv),
[shared objects](groups-inline-20261019-01-data/objects.csv),
[overlap](groups-inline-20261019-01-data/overlap.csv).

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
[Checks](groups-inline-20261019-01-data/checks.csv),
[complete commands/refusals/rollback](groups-inline-20261019-01-data/commands.csv).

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
[Distributions](groups-inline-20261019-01-data/distributions.csv),
[ratios](groups-inline-20261019-01-data/contrasts.csv),
[joint intervals](groups-inline-20261019-01-data/batch-contrasts.csv).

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
