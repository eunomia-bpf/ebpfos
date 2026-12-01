# Selected-export context closure: 338 functions linked together

**Functions linked in place:338 (+16), including239 kernel/sched and99 other
functions. Canonical BusyBox membership:129/1,012 (+16).** All16 arrivals are
actual context refusals from the preceding completed BusyBox intake; this step
adds no scheduler name. [Class before/after](../../archive/experiments/rt-live/context8459-data/class-before-after.csv),
[modules](../../archive/experiments/rt-live/context8459-data/modules.csv), [all functions and cost cells](../../archive/experiments/rt-live/context8459-data/functions.csv).
Per-call medians/tails, individual execution hits and per-function differentials
remain unmeasured. New timing samples:0, following the maintainer's stop.

One generic L1 rule fixes this entire runtime-owned class. Previously,
entry_context scanned every loaded subprogram, including __wk_load_component.
All16 admitted graphs contain bpf_find_vma there, although the selected source
export does not reach that diagnostic entry. Cold linking now resolves the
export with the existing complete native callable contract first, then follows
Linux jit_subprogs' retained subprogram indices in pseudo calls and function
addresses. Every address-taken callback joins the closure, even if not called
on a particular path. A bounded queue visits each loaded function once.
[Actual unchanged graphs and diagnostic calls](../../archive/experiments/rt-live/context8459-data/context-calls.csv).

Every reached function still requires JIT code and no private stack. The helper
allowlist is unchanged; stock timed-may-goto fixups keep their original frame
slots, timeout and escape semantics. Unresolved tail/register calls and hidden
or exception paths refuse conservatively. Native kfuncs and already-existing
KOperations retain their existing checks. This consumes immutable relocation
metadata from a successfully stock-verified graph; it adds no verifier analysis,
bytecode rewrite, interpreter, JIT, code cache, budget or helper permission.
Queue allocation and traversal finish during cold linking. There is no
per-function setup or runtime invocation hook.

Seven synthetic cold controls run on the preceding and repaired kernels.
Before:all7 refuse at-95. After:3 independent exports open inactive journals,
while4 reachable-helper cases still refuse at-95:direct call, ordinary callee,
stock-inlined loop callback and retained function-address callback. The last
pair uses unknown loop flags so stock loop inlining cannot erase that edge.
Positive controls close their inactive descriptors cleanly. None of these
synthetic randomize_page bodies is published or counted as a replacement.
[Control matrix](../../archive/experiments/rt-live/context8459-data/context-controls.csv). Complete verifier logs,
actual loaded JITs, exported addresses and journal transport are retained.

All338 real graphs emit and load in both compiled arms. Each boot publishes
the retained322 in281+41 journals, then all16 arrivals together at the next
switch point, reaching338 in3 journals. Both acknowledge338/338 distinct offers;
no eligible arrival is held for another module. Normal and forced-workload-
failure runs restore every338 native entry, with zero controller errors,
load/cold failures or duplicate observations. All **6,998 entry-byte checks**
match the real native locations and dumped JIT exports. The preceding322
executable objects and authority tables, and all16 arriving executable objects
and authority tables, remain byte-identical. [Arms](../../archive/experiments/rt-live/context8459-data/arms.csv),
[progress](../../archive/experiments/rt-live/context8459-data/progress.csv), [journals](../../archive/experiments/rt-live/context8459-data/journals.csv),
[entry-byte parts](../../archive/experiments/rt-live/context8459-data/entry-byte-parts.csv),
[receipts](../../archive/experiments/rt-live/context8459-data/offer-receipts.csv),
[retained-byte comparison](../../archive/experiments/rt-live/context8459-data/retained-byte-comparison.csv).

Separate native Linux completes2 BusyBox blocks; normal completes47, including2
with338 active; forced failure completes45 plus139 partial tail bytes. Every
complete output body equals the separate native oracle. Partial output has no
completed-work credit. [Workload](../../archive/experiments/rt-live/context8459-data/workload.csv). These are
workload differentials and binding observations, not individual return/state
proofs, per-function hits, a measured failed-differential count or latency data.

The generic collector labels53 old rows updated because their retained LLVM
bitcode was reserialized during image relocation. Their actual executable and
authority bytes are unchanged; no extra53 source-body upgrades or new names
are claimed. All53 regenerated triples and the16 new triples are retained under
artifacts/. The other269 canonical triples keep their prior stable paths.
All previous raw/canonical inputs remain available.

Read-only extraction covers every16 new root:1,290 JIT and613 native static
instructions, with all1,903 rows in bounded CSV. The largest new static root
difference selects mmap_read_lock_maybe_expand:249 instructions/1,003B versus
98/404B, difference151. This selection is not a timing ranking. The complete
readback retains5,037 decoded rows across the emitted graph, original/native
helpers and one-hop native callees; those rows are not an execution count.
The aligned original caller is get_arg_page. [Root shapes](../../archive/experiments/rt-live/context8459-data/new-root-shapes.csv),
[instruction parts](../../archive/experiments/rt-live/context8459-data/new-root-instruction-parts.csv),
[focus code](../../archive/experiments/rt-live/context8459-data/code-counts.csv),
[caller](../../archive/experiments/rt-live/context8459-data/native-callers.csv), [transfers](../../archive/experiments/rt-live/context8459-data/calls.csv).

Every249 focused JIT instruction and every98 native root instruction is assigned
to a semantic group. Twelve stock x86 BPF_PROBE_MEM filters, global address
materialization and split comparisons dominate the difference. Other work is
landing/frame setup, a lock-address spill/reload, pointer guards, boolean masking
and split memory arithmetic; several native return jumps disappear through
branch layout. Native helper calls and source memory operations remain. Every
saved BPF register has ordinary uses; none is a descriptor-only save.
[Instruction attribution](../../archive/experiments/rt-live/context8459-data/root-attribution.csv),
[group comparison](../../archive/experiments/rt-live/context8459-data/root-comparison.csv),
[register uses](../../archive/experiments/rt-live/context8459-data/register-mentions.csv).
This cold eligibility repair removes no hot instruction and claims no speedup.
The binding remains one direct JMP, resolved once, without a per-call table
lookup, lock, atomic, controller or bpf_prog_run wrapper. Compiler removal of
remaining source/JIT extras remains open under their actual safety obligations.

The five credited execution/control boots use4-vCPU/2GiB KVM; each registers8,459 native
interfaces with registration/replacement0/0. [Registry](../../archive/experiments/rt-live/context8459-data/registry.csv).
The actual final ELF is3e8f9bd6039b42ed6ab74fd262930c0e6559782c1f153a1ed4dba92c3b842f7c;
boot image9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d.
Both survive under results/rt-context8459-20261016-01/execution-image/.
[Images](../../archive/experiments/rt-live/context8459-data/images.csv). Assembly reuses the coherent SC8459 native
aggregate, changes only the RT entry object, and keeps the preceding actual RT
contract/binding headers and frozen compiler/SDK mixture. Linux7.1.8 build6,
LLVM18.1.3/BPFv4 bodies and the unchanged BPFv3 manager are the actual identities.
All78,020 non-DATASEC records and10 storage sections retain their type graphs,
IDs, membership and extents; no storage coordinate moves.
[Type preservation](../../archive/experiments/rt-live/context8459-data/type-preservation.csv). The inherited2048
subprogram ceiling remains distinct from upstream256 and is unchanged.
Later PP interface headers are not silently mixed into this assembled image.
The exact changed entry source is kernel commit82e05fed7; that kernel change is
pushed before the parent gitlink.

Preparation diagnostics stay separate. Archive restoration initially overwrote
the patched C source; the old host assembly was interrupted before any KVM.
An initial map-lookup negative control was ineffective because stock fixups
inlined away its helper, so it received no negative-control credit. The control
was replaced by a retained helper call. An intermediate five-case baseline
was superseded by the final seven-case baseline, adding retained address callback
edges; it receives no extra independent-control credit. A first patched boot then exposed a stale initcall selector:the source
line changed318 to352, leaving the runtime registration out of the initcall
array. Manager loads refused before any switch. Linux's own generated initcall
order from the actual changed object fixes the assembly. These earlier boots,
objects and logs remain under the same raw root. A readback initially inspected
the intake table's pre-publication linked column; its assertion stopped and the
reader now joins final linked.csv. Instruction attribution initially omitted
one native return jump; complete offset coverage caught it before publication.
[Diagnostics](../../archive/experiments/rt-live/context8459-data/diagnostics.csv). None of these diagnostics is
promoted to an admission, active binding or successful semantic experiment.

Unchanged data layout requires no state migration in this step. Stock ftrace
batch text updates run with their own CPU synchronization, followed by the
stop-machine publication point; the text writes are not all performed stopped.
Published graphs remain retained for suspended old frames. Full stack drain,
reclamation, effect undo and layout migration remain open. Existing immutable
compiled-call bindings need caller re-emission to change their targets.

Raw:results/rt-context8459-20261016-01/. Canonical:current-functions.json.gz.
The image-input archive retains actual C/object, preprocessed include closure,
BTF and regenerated initcall selector; original SC aggregate, final native
aggregate and source-storage IR are separately compressed. The input archive
retains every final rebased graph/authority/IR triple, actual control inputs,
source/runtime closure, manifests and executed recipes. Shared compiler/SDK
binaries are byte-checked against the retained catalog archive. No whole-image
batch, new KOperation or new timing study runs. RT's remaining logging ENOSPC
retry and future complete verified arrivals remain next work.

After feature `9f2ba61c7` and its analysis/extracts reached origin/main,
removed the finished context8459 scratch:7,965 files/1,752,544,870
logical bytes. The per-file inventory preceded deletion; both input archives
and all three compressed machine/storage inputs passed full readback. All338
canonical triples, actual final/diagnostic images, reusable runtime, complete
control/input/graph closure, eight raw boots and decoded code remain. Two RT
build roots remain. [Retirement](../../archive/experiments/rt-live/context8459-data/retirement.csv).
