# SQLite memory policies through the shared runtime

The earlier declared SQLite mmap-policy catalogue now runs through the common
source/image/link/switch interface. Its two independent probe-free loads show
**6.99% and 6.47% lower median joint-batch completion** than the best measured
uniform choice. All six paired-bootstrap 95% intervals remain below parity.
This reproduces usefulness for the declared policy catalogue; full PoCs 5/6
and superiority over arbitrary other global policies remain unestablished.

The original mmap wrapper is compiled from
its unmodified configured Linux source; the authored eager version adds the
same PROT_READ/MAP_SHARED MAP_POPULATE policy studied previously. The standalone
client receives checked immutable views through `cooperative_views.h`; it
contains no private component loader or function-address setup.

This is a fresh source/image/workload run, not a causal comparison with the
older private-loader binary. The old profile's replay archives were unavailable
in this checkout. The database is rebuilt with the same 16,384 records,
3,500-byte payload, eight scans and 100 one-shot indexed requests per cell.
SQLite 3.45.1 is the unmodified installed shared library. These are purpose-built
clients of that library, not packaged production applications or storage-device
benchmarks. FILE_LOCKING is absent; clients use the read-only immutable URI and
unix-none VFS. There is no database writer.

Raw: `results/rt-sqlite-named-20261019-01/`.

## Recover the actual checked six-argument boundary

The first scoped source run compiles the original wrapper but cannot load it:
libbpf cannot find a callable `ksys_mmap_pgoff` BTF export in the retained task
image. The verifier is not attempted; this is not a verifier rejection.

The shared native-ABI build stage now follows C-interface recovery with the
existing scalar-packet exporter for accepted interfaces with more than five
physical arguments. The same merge checks apply sequentially to each ABI;
merging both projections at once initially failed as conflicting exports, and
that host failure is retained. Five-argument interfaces stay direct. Existing
source types, pointer/annotation refusals and argument contracts remain.

For ksys_mmap_pgoff, the registered native entry takes four direct arguments
plus two scalar words for fd and page offset. There is no handwritten packet
adapter. `llvm-diff` confirms the original native body is unchanged; the existing
exporter inlines that body into its ordinary native entry. The scoped declaration
retains destructive-call restrictions and additionally requires sleepable
context. Two host ABI controls and the existing 13 packet/4 bulk controls with
12,288 host comparisons pass. These host comparisons are not KVM executions.
[Generated interface](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/native-interface.csv).

Both versions now compile and admit in their own scoped KVM source checks.
They also load freshly through the named task service before linking at the
actual mmap entry. No KOperation, verifier, JIT or budget change is introduced.
The image rebuild uses the existing landed L1 units at kernel 28f4a530b0;
the pinned checkout/submodule is unchanged.
[Source admission](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/source-admission.csv).

## Functional runtime checkpoint, landed 76b166978

One separate-native/compiled workload pair passes all four stdout/hash
comparisons and both job-table differentials. Two worker process groups share
one read-only database inode and run different verified versions in the mixed
cell. Five cells retain native, unchanged, eager, mixed and reverse assignments.
All five worker intervals overlap in each boot. The ordinary SQLite
connection/query/close work validates every count, selected value and checksum.

The removable observer records **470 original-entry compiled calls**:
452 worker calls and 18 process setup calls. The worker totals are exactly
21 original/21 eager for the scan worker, and 205 original/205 eager for lookup.
Each total includes five diagnostic mmap calls per selected version; the other
432 calls are real SQLite requests. These are per-worker/version totals,
not per-cell counter observations. The common reader checks actual
kernel-observed ancestry and the offered versions; per-cell call timing is not measured.
[Worker counts](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/worker-counts.csv),
[setup counts](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/setup-counts.csv),
[named journals](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/live/named-commands.csv).

All 32 compatibility checks per boot pass, including actual SYS_mmap requests
with nonzero file offset, invalid offset/fd and zero length. Direct syscalls in
these diagnostics ensure libc cannot short-circuit the tested kernel entry.
SQLite's ordinary library call path supplies the workload. Live mappings and
connections remain valid across local view changes; full database SHA256 stays
unchanged before/after both boots. Both producer journals restore native after
the workload drains, and workers close their own selection owners.
[Checks](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/checks.csv),
[objects](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/objects.csv),
[comparisons](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/differentials.csv).

## Probe-free workload result

After the functional checkpoint was pushed, two declared 32-block native/compiled
pairs ran without observers. The application, database, component objects,
controller and libraries remain byte-identical across all three primary pairs.
Actual loaded original/eager JIT addresses differ between the two priced loads;
their exported body sizes stay 348/373 bytes. These are static code sizes, not
per-call costs. [Run inputs](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/run-inputs.csv),
[actual exports](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/jit-exports.csv).

| Assignment in compiled boot | First load median ms | Second load median ms |
|---|---:|---:|
| Native / native | 40.555 | 40.477 |
| Unchanged / unchanged | 40.295 | 40.165 |
| Eager / eager | 192.088 | 193.853 |
| Eager scan / unchanged lookup | **37.478** | **37.566** |

The paired mixed/unchanged bootstrap intervals are [0.9165, 0.9554] and
[0.9164, 0.9583]. All native, unchanged, eager and reverse controls remain;
the report neither drops tails nor selects the faster load.
[Every pair](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/pairs.csv),
[comparisons and wins](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/comparisons.csv),
[summaries](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/summary.csv).

The conflicting preferences are conditional on the peer's policy. Holding
lookup unchanged, eager scan lowers the scan's median from 40.063 to 37.258 ms
and 39.922 to 37.301 ms. Holding scan eager, unchanged lookup lowers lookup's
median from 191.708 to 7.833 ms and 193.562 to 7.763 ms. Uniform eager can also
slow the scan through interference; no additive independent-client gain is
assumed. [All client distributions](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/application-distributions.csv).

This is a median criterion. Mixed wins 28/32 and 27/32 matched blocks against
the best uniform, with worst paired ratios 1.30 and 2.57. It does not establish
no loss for every job or a worst-case improvement. The recorded batch includes
all eight scan or 100 lookup connection/query/close requests, parent start/done
IPC and worker logging. Compilation, loading, selection, native warmup and
before/after hashing are outside the batch price. This is not full agent
preparation payback, a keep decision or isolated kernel binding overhead.

All six primary workload boots pass **70,200 measured SQLite requests**,
**650 overlapping job pairs**, **192 compatibility observations** and
12 exact stdout/hash comparisons, plus both job-table comparisons per pair.
Warmup and diagnostic queries are additional and receive no measured-request
credit. The separate native boots run every labelled cell with native bindings;
their cell labels align work/order, not eager native policies.
[Scope counts](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/checks-summary.csv),
[all application batches](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/applications.csv).

## Compatibility scope

Representation stays native. The compiled wrappers add no mutable kernel fields;
the native mapping/fault implementation owns file/VMA/page-cache state, locks,
references and callbacks. Local switches occur at the existing native bpf
boundary between completed synchronous calls. Immutable capabilities retain
both code graphs. This does not establish two independent compiled stateful
algorithms, arbitrary suspended-stack replacement, layout migration, effect undo
or universal compatibility under every interleaving. Full PoCs 5/6 remain open.

The observed block earns no price credit. Both probe-free loads retain the
32 balanced-order blocks declared before measurement, unchanged job volumes
and CPU swaps. The old closed group and COW timing cases remain closed.
No new source proposal, independent stateful algorithm, whole-image coverage
gain or per-call binding-cost result is claimed.

**One existing in-place entry; new linked names: zero.** Individual per-call
median/tail remain unmeasured. MAP_POPULATE intentionally changes residency and
resource work; equal query outputs are not unchanged-argument resource
equivalence. Native Linux runs separately on the same L1-enabled image without
target graphs, not on a separately built stock kernel.

The first image link lacked four explicit runtime support units, then a resume
used an already occupied image destination, then the system pahole lacked the
required BTF option. All failures remain raw. The final build uses the published
pahole 1.31 encoder and the previously used four-unit support list. A subsequent
source launch expected a flat bzImage path and refused before boot; its corrected
path is arch/x86/boot/bzImage. None of these host failures receives execution
credit. Linux 7.1.8 #6 and Clang/LLD 18.1.3 remain, with four vCPUs/4 GiB and TSC
before/after. Limits remain 1M instructions and the inherited 2,048-subprogram
cap versus upstream 256. Final image SHA256:
`4822d9fa4783fecc8baa4e0321d28671fef3826ef89663912f81d99c36e8ad67`.
[Actual inputs](../../archive/experiments/rt-live/sqlite-named-20261019-01-data/inputs.csv).

Replay uses only the shared framework:

```sh
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/sqlite-named/replay-observed/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/sqlite-named/replay \
  --out results/rt-sqlite-replay --guest-jobs 1
python3 experiments/rt-live/sqlite-named/analyze.py \
  --raw results/rt-sqlite-named-20261019-01 \
  --out archive/experiments/rt-live/sqlite-named-20261019-01-data
```

After `3988abc98` and all extracted tables reached origin/main, retired 16,811 own build/raw files and 55 owned symlinks (1,216,195,447 logical bytes), largest files first. The redundant 399,891,151-byte intermediate archive was also retired. Kept inputs.zip is a 42,652,803-byte runtime replay bundle with the final native ELF, component/source graphs and byte-identical consumed libraries; outputs.zip keeps original execution and failure records. Unexecuted build-intermediate hashes remain in retired-intermediate-inputs.json.gz. Both ZIPs passed CRC/member SHA256 readback, and all 27 CSVs reproduce byte-identically after expanded-output retirement, with zero compiler/KVM calls. Replay-only plans rebase library paths to the archived identical bytes; actual executed plans remain unchanged in raw. Borrowed canonical inputs are untouched, and the two RT build roots remain below 3 GiB.

The completed outputs.zip was retired after its analysis/CSVs were pushed,
during the [two-export component cleanup](memory-component-20261019-01-analysis.md).
Committed tables and the input archive remain;complete historical output replay
is no longer retained. This changes no prior execution or measured result.
