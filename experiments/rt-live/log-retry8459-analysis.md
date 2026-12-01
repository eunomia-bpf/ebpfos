# Cold log retry: 339 functions linked together

**Linked in place:339 (+1), including239 kernel/sched and100 other functions.
Canonical BusyBox membership:130/1,012 (+1).** The arrival is the original
pcpu_block_update graph, previously blocked by a saturated verifier log in the
completed BusyBox intake. No scheduler name is added by this runtime repair.
[Modules](../../archive/experiments/rt-live/log-retry8459-data/modules.csv), [intake](../../archive/experiments/rt-live/log-retry8459-data/intake.csv),
[all functions and per-call cost cells](../../archive/experiments/rt-live/log-retry8459-data/functions.csv).
Per-call median/tail, individual execution hits and per-function differential
counts remain unmeasured; new timing samples:0 under the maintainer's stop.

The generic cold loader preserves a failed program log before reopening the
same object and field authority. Initial program logging stays level2/16MiB.
A program-load ENOSPC with a nonempty program-only log retries at stock level1;
further shortages double diagnostic storage up to the syscall's UINT_MAX>>2
bound. An empty program log does not trigger this path. Failed objects close
before retry; no partially loaded maps/programs are reused. A failed log rename
stops retry. Each object-load attempt records level, capacity, actual final text
length, rc, fd and retry decision. These are controller object-load attempts,
not a count of libbpf's underlying individual syscalls. Real completed verifier
rejections return unchanged. There is no source/bytecode change, verifier rule,
proof-budget increase, JIT change, code cache or new KOperation.

BTF diagnostics use libbpf's own normal logging. Program buffers are assigned
through bpf_program__set_log_buf/set_log_level. Preparatory small-buffer controls
caught two distinct issues: sharing the object buffer let optional BTF truncation
surface later as prepare-load EINVAL; stock verification can rewind the program
log after checking a subprogram, leaving a short final text even though an
earlier high-water mark caused ENOSPC. Retry therefore uses the actual program
load result and nonempty program-only log, rather than requiring the final
string to occupy capacity minus one. All failed attempts survive beside the
final verifier log. [Every attempt](../../archive/experiments/rt-live/log-retry8459-data/all-load-attempts.csv),
[retries](../../archive/experiments/rt-live/log-retry8459-data/logging-retries.csv).

Paired cold KVM controls use the same image, objects and authority tables.
The old loader loads the valid fixture, rejects the invalid fixture at-22 and
fails the real pcpu graph at-28 with16,777,215 logged bytes. The new loader
preserves that exact pcpu shortage, then loads its unchanged graph at level1,
with180 final log bytes,350 JIT bytes and2 functions. A64-byte diagnostic-buffer
control forces both verbosity reduction and growth:valid completes at512B,
invalid still rejects at512B, and pcpu completes at16,384B. The six new controls
comprise24 object-load attempts:18 ENOSPC,4 successful loads and2 real verifier
rejections. All expected results match. Synthetic controls are never invoked,
linked or counted as replacement functions.
[Control results](../../archive/experiments/rt-live/log-retry8459-data/load-controls.csv).

The invalid fixture's actual rejection is **invalid global-call arguments**:
R2 is not a scalar, followed by Caller passes invalid args into randomize_page,
after2 processed instructions. The source also contains an unsafe scalar read,
but this control does not reach that read's verifier check. Its first draft
expected-13; the actual-22 and diagnostic are retained, the expectation was
corrected, and final old/new controls agree. Neither an arbitrary failure nor
the source spelling alone supplies the negative-control claim.

The first runtime attempt found a separate canonical-metadata bug. Of338
retained graphs,269 kept native entry-site coordinates from the preceding ELF
because their executable/field/IR triples were unchanged. The next ELF preserved
type IDs and storage locations but moved native text. L1 resolved actual entries
by native BTF ID and installed281 correctly; the observer read stale addresses,
reported538 mismatches and restored all281. It aborted before the new arrival.
No completed339 switch or source semantic failure is inferred from this run.
The preceding338-success experiment used its fresh prepared sites; its later
canonical export was stale. [Site corrections](../../archive/experiments/rt-live/log-retry8459-data/site-refresh.csv),
[diagnostics](../../archive/experiments/rt-live/log-retry8459-data/diagnostics.csv).

All338 entry sites are now prepared against the actual current ELF using the
existing C++ ABI/entry tools. The collector retains those prepared sites even
when a linked graph's executable triple stays unchanged at its old paths.
Exactly269 sites change; their native BTF IDs stay equal. All338 old object,
authority and IR paths/bytes remain exact. The arriving pcpu executable and
authority bytes match the original failed graph. This corrects observation and
future canonical intake without changing binding resolution or adding a gate.
[Retained triples](../../archive/experiments/rt-live/log-retry8459-data/retained-triples.csv).

Corrected normal and forced-workload-failure KVM arms both publish281+57+1 at
the next switch points, reaching339 together in3 journals. Both process339/339
distinct offers; all newly eligible arrivals publish without waiting for a
module. Every339 native entry restores, with0 controller errors, load failures,
cold refusals or duplicate observations. All **7,104 entry-byte observations**
match the actual current native locations and dumped compiled exports. Each
arm's two pcpu loaded copies independently retries its own16MiB shortage and
loads successfully. [Arms](../../archive/experiments/rt-live/log-retry8459-data/arms.csv),
[progress](../../archive/experiments/rt-live/log-retry8459-data/progress.csv), [journals](../../archive/experiments/rt-live/log-retry8459-data/journals.csv),
[receipts](../../archive/experiments/rt-live/log-retry8459-data/offer-receipts.csv),
[entry-byte parts](../../archive/experiments/rt-live/log-retry8459-data/entry-byte-parts.csv).

Separate native Linux completes2 BusyBox blocks. Corrected normal completes57,
including2 with339 active; forced failure completes55 plus383 partial tail
bytes. Every complete output body matches the separate native oracle. Partial
output has no completed-work credit. The native oracle is the actual separate
boot made immediately before the stale-site switch attempt; native mode never
loads sources or reads their entry coordinates. Its image, controller, launch
and workload bytes remain unchanged, so only the compiled/failure arms rerun
after the metadata correction. The copied oracle is not a second native boot.
[Workload](../../archive/experiments/rt-live/log-retry8459-data/workload.csv),
[actual runtime inputs](../../archive/experiments/rt-live/log-retry8459-data/runtime-inputs.csv).
These are workload and binding observations, not individual result/state
proofs, source-hit counts or a measured failed-differential count.

Code readback retains the full selected pcpu root, its loaded graph and all7
aligned native caller bodies/call sites. The root is97 JIT instructions/285B
versus64 native/162B, a static difference of33 instructions. All97/64 root
instructions are assigned to semantic groups. Entry/frame/argument preservation
and return restoration account for17 extras; branch-versus-CMOV, split memory
comparisons, repeated comparisons instead of retained flags, and argument/sign
extension plus spill/reload around the two TZCNT instructions account for the
remaining16. Every saved BPF register has ordinary uses. This root contains no
native boundary call or global address load to remove. The complete decoded
root table has225 rows including the duplicate execution-native comparison;
this is not an execution count. [Code counts](../../archive/experiments/rt-live/log-retry8459-data/code-counts.csv),
[instructions](../../archive/experiments/rt-live/log-retry8459-data/instructions.csv),
[all root attribution](../../archive/experiments/rt-live/log-retry8459-data/root-attribution.csv),
[group comparison](../../archive/experiments/rt-live/log-retry8459-data/root-comparison.csv),
[callers](../../archive/experiments/rt-live/log-retry8459-data/native-callers.csv),
[register uses](../../archive/experiments/rt-live/log-retry8459-data/register-mentions.csv).
This step removes no hot instruction and establishes no speedup. Binding remains
a direct JMP resolved once, without a per-call lookup, lock, atomic, controller
or bpf_prog_run wrapper. Compiler work on these remaining extras stays open.

All credited control/execution arms use4-vCPU/2GiB KVM and the unchanged actual
context8459 image:Linux7.1.8 build6,8,459 native interfaces,registration/replacement0/0.
Final ELF3e8f9bd6039b42ed6ab74fd262930c0e6559782c1f153a1ed4dba92c3b842f7c;
boot9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d.
[Registry](../../archive/experiments/rt-live/log-retry8459-data/registry.csv), [images](../../archive/experiments/rt-live/log-retry8459-data/images.csv).
No kernel/image rebuild occurs. Actual source emission uses the retained
LLVM18.1.3/BPFv4 compiler/SDK mixture; the manager remains BPFv3,capacity281.
The inherited2048 subprogram ceiling is unchanged and is not upstream256
compliance. Later interface headers are not silently mixed into this image.
The kernel remains82e05fed7; no kernel source change is part of this step.

Unchanged data layout requires no migration here. Stock ftrace batch writes use
its CPU synchronization, followed by stop-machine publication; the writes are
not all performed with CPUs stopped. Old graphs remain retained for suspended
frames. Full drain/reclamation, effect undo and layout migration remain open.
Existing compiled-call bindings need caller re-emission to change targets.

Raw:results/rt-log-retry8459-20261016-01/;the stable run prefix records its start
on October16,with completion on October17. It retains the five actual cold-control
boots, separate native and stale-site switch boots, and the two corrected switch
boots:9 distinct boots, not counting the copied native oracle twice. The input
archive retains all339 graph/authority/IR triples, exact old/final controller
source, actual five control input sets and binaries, fresh338 entry-site metadata,
manifests and executed recipes. The controller build archive retains409 actual
header/linked-object/libbpf/BusyBox inputs. Unchanged compiler/SDK tools are
byte-checked against the retained catalog archive. [Archives](../../archive/experiments/rt-live/log-retry8459-data/archives.csv),
[tools](../../archive/experiments/rt-live/log-retry8459-data/tools.csv), [build inputs](../../archive/experiments/rt-live/log-retry8459-data/controller-build-inputs.csv).
No whole-image batch or new timing study runs. Canonical next intake is
current-functions.json.gz under this raw root.

After feature `7d6d0dc5e` and its analysis/extracts reached origin/main,
removed the completed log-retry8459 scratch:4,963 files/506,891,843
logical bytes. Inventory preceded deletion; all339 archived graph/authority/IR
triples, five actual cold-control input sets, both reusable runtime binaries,
409 build inputs and48 archived tool binaries passed readback. All339 durable
canonical triples, actual unchanged image, reusable controller/manager, raw nine
boots, failed attempts and code readbacks remain. Two RT build roots remain.
[Retirement](../../archive/experiments/rt-live/log-retry8459-data/retirement.csv).
