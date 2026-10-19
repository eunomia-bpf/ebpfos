# SQLite memory policies through the shared runtime

The earlier declared SQLite mmap-policy catalogue now runs through the common
source/image/link/switch interface. The original mmap wrapper is compiled from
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
[Generated interface](sqlite-named-20261019-01-data/native-interface.csv).

Both versions now compile and admit in their own scoped KVM source checks.
They also load freshly through the named task service before linking at the
actual mmap entry. No KOperation, verifier, JIT or budget change is introduced.
The image rebuild uses the existing landed L1 units at kernel 28f4a530b0;
the pinned checkout/submodule is unchanged.
[Source admission](sqlite-named-20261019-01-data/source-admission.csv).

## Functional runtime checkpoint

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
[Worker counts](sqlite-named-20261019-01-data/worker-counts.csv),
[setup counts](sqlite-named-20261019-01-data/setup-counts.csv),
[named journals](sqlite-named-20261019-01-data/live/named-commands.csv).

All 32 compatibility checks per boot pass, including actual SYS_mmap requests
with nonzero file offset, invalid offset/fd and zero length. Direct syscalls in
these diagnostics ensure libc cannot short-circuit the tested kernel entry.
SQLite's ordinary library call path supplies the workload. Live mappings and
connections remain valid across local view changes; full database SHA256 stays
unchanged before/after both boots. Both producer journals restore native after
the workload drains, and workers close their own selection owners.
[Checks](sqlite-named-20261019-01-data/checks.csv),
[objects](sqlite-named-20261019-01-data/objects.csv),
[comparisons](sqlite-named-20261019-01-data/differentials.csv).

## Scope and remaining measurement

Representation stays native. The compiled wrappers add no mutable kernel fields;
the native mapping/fault implementation owns file/VMA/page-cache state, locks,
references and callbacks. Local switches occur at the existing native bpf
boundary between completed synchronous calls. Immutable capabilities retain
both code graphs. This does not establish two independent compiled stateful
algorithms, arbitrary suspended-stack replacement, layout migration, effect undo
or universal compatibility under every interleaving. Full PoCs 5/6 remain open.

The observed block earns no price credit. Two probe-free placements are declared
before measurement: 32 balanced-order blocks each, unchanged job volumes and
CPU swaps, all uniform and reverse controls retained. Their results are pending
at this functional checkpoint. The old closed group and COW timing cases remain
closed. No per-call binding cost or new usefulness acceptance is claimed yet.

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
cap versus upstream 256. [Actual inputs](sqlite-named-20261019-01-data/inputs.csv).

Replay uses only the shared framework:

```sh
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/sqlite-named/plan-observed/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/sqlite-named/replay \
  --out results/rt-sqlite-replay --guest-jobs 1
python3 experiments/rt-live/sqlite-named/analyze.py \
  --raw results/rt-sqlite-named-20261019-01 \
  --out experiments/rt-live/sqlite-named-20261019-01-data --observed-only
```
