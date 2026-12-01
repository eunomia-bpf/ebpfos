# Migrating a complete loaded component entry set

The compiled runtime now retains every entry of a prepared component through
layout migration, cancellation and publication. Separate native/eBPF KVM runs
match **26 entry loads/closes, nine publications and 288 original Linux
allocator calls**, with eight cancellations after copying, eight partial
publication rollbacks and four refused reverse migrations. Both entries publish
with one layout and registration incarnation. Live BusyBox replacement stays
zero; source caller/context closure and live binding remain open.

## Target and product change

The workstream's admitted `pcpu_block_update` component supplies a small pointer-free
owned type with an existing measured 32→40-byte layout transformation. It is
reached by real Linux per-CPU allocator callers on BusyBox paths. This step
connects that previously admitted source/layout pair to the
[complete-entry journal runtime](entry-set-effects-analysis.md). WK's current
completed report has 55/1,012 BusyBox-path functions admitted with closure; it
does not establish live replacement or admit the complete allocator caller
path. No live native/eBPF routing bridge is added.

New product C [entry_set_migration.c](../../runtime/link/compiled/entry_set_migration.c)
uses the existing migration writer and generated-copy protocol. Begin requires
a complete ready set, matching typed selection and the actual registration's
journal. It captures that journal under a closed, completely drained inventory
and marks the entire set migrating. Neither member can close while migration
owns the writer. Generated object copying precedes cursor advancement;
publication refuses incomplete copying. Saved begin token and selected version
reject delayed or wrong-set commands.

Publication or cancellation consumes the transaction's own retained journal.
Success archives it with the registration and marks the whole set published;
abort archives its actual rollback and returns the whole set to ready without
closing any member. An unavailable inverse retains exclusion and the migrating
set for repair, following the existing protocol; that recovery path is not
injected here. Removing a published set still removes its journal before
streamed descriptor closes. No operation is added inside an ordinary Linux call.
Complete entry/object/user and producer membership remain cold-owner duties.

## Source, layouts and actual storage

Each version is one component ELF object with two task entries. Both directly
call the original Linux algorithm as a BPF subprogram. The old owned type is
`pcpu_block_md`, eight 32-bit integer fields occupying 32 bytes. The new type
adds one unsigned 64-bit `reserved` prefix and moves all eight fields by eight
bytes, occupying 40 bytes. The previously measured C++ LLVM/BTF transformation
and its admitted providers are reused: both restored provider objects are
byte-identical to `rt-busybox-pcpu-20261012-03`. No source algorithm is rewritten.

The project's C++ BTF migrator is run again on both layouts, matching all eight
retained members, checking extents/offsets and generating typed C forward and
reverse functions. Forward migration gives the prefix the declared default zero.
Reverse migration requires that current prefix value; nonzero refuses ERANGE
before writing the target. BTF describes correspondence and representation;
the test's retained-field meaning and explicit default define its supported
semantic domain. Source exports keep their actual BTF callable contracts and
layout versions during compiled import and ELF linking.

One actual private object has no escaping or interior aliases. The compiled
manager owns disjoint, persistent 32-byte and 40-byte maps, which the respective
source roots reuse directly. Only one version is runnable; the other allocation
is inactive migration/abort storage. Ordinary source bodies do not copy objects.
The diagnostic entry returns retained values in an original-layout record for
comparison, without making that return snapshot an active source object.
General alias rebasing, real per-CPU populations and physical storage reclamation
remain open.

## KVM schedule and evidence

Raw [results/rt-entry-set-layout-20261013-01](../../results/rt-entry-set-layout-20261013-01/)
contains compressed sources, compiler record, schema/generated migrator, IR,
objects, commands, complete verifier logs, consoles and state. Four-vCPU/1 GiB
KVM boots run native and compiled modes separately on fixture-free Linux 7.1.8
L1, image SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 uses the retained project pipeline. The native guest runs runtime C
through syscall adapters and the unchanged original algorithm with its original
record. Its changed-layout adapter transfers retained fields around that
original algorithm, avoiding use of transformed source as its own oracle.
The compiled guest executes both runtime and layout-specific source in admitted
BPF. C++ only prepares ELF/BTF/maps and observes the test. No new KOperation,
native-set entry, kernel/verifier change or whole-image batch is involved.

Both initial entries load, register and publish before source execution. Each
of eight replacements alternates the layout and the actual old entry held
between two Linux calls. Candidate preparation first loads one entry, then
receives a real stock unknown-opcode rejection for the second; discard retains
the old graph and completed source state. A complete replacement then loads,
but publication and current retirement refuse the still-held old syscall.
Actual syscall presence is checked before release; finite diagnostic timeout
fails rather than establishing quiescence.

After that syscall returns and its execution record leaves, its second Linux
update belongs to the post-drain state. The runtime begins a migration, refuses
both member closes and a new entry, and refuses publication before copying.
It performs the actual generated copy, then cancels with EIO. All eight
cancellations leave the current post-drain object and graph intact, with both
candidate descriptors ready for another attempt. They never restore the
pre-call state.

On each of four reverse transitions, a deliberate nonzero current prefix makes
the generated inverse refuse ERANGE. Abort preserves both the current source
and the previous inactive target byte for byte and retains the actual error.
Restoring the supported prefix permits a fresh attempt. The next attempt
captures a journal whose second predecessor is deliberately changed, copies
the actual object and tries publication. It applies the first new export,
refuses the second and reverses the actual journal before releasing the writer.
All eight partial-publication rollbacks preserve completed old data and both
old target tuples. Thirty-two stale-token/wrong-set commands refuse during these
transactions without consuming the current transaction.

Fresh preparation and inspection then migrate again and publish both new entries
with the new type in one epoch. A new pending entry invalidates an earlier zero
scan. Fresh old-version inspection removes the superseded journal and closes
both old descriptors while preserving the new targets and pending entry.
Final inverse refusal retains the current descriptors and closed binding;
repair and fresh inspection remove both registrations before both close.
Nine journals remove, nine repeated inverses refuse, and no target remains.

Native and compiled match 144 enclosing calls / 288 Linux calls, 58 complete
owned-object observations, 44 complete migration observations, 36 complete
registry/journal observations and 34 set/inventory observations. BusyBox supplies
128 mount/copy/compare requests, alternating both component entries. Final
scan/contiguous hints and starts are 15/112 and 15/112; left/right/first/bits are
8/1/0/128. All eight actual failed-entry numeric descriptor reuses refuse stale
closes. Ordinary source bodies remain directly bound.

The manager admits at 9,429 processed instructions under the unchanged
1,000,000 limit. Old/new entries retain 498/500 submitted slots, 516/518 kernel
slots, four functions and 2,138/2,150 JIT bytes. The existing stock `bpf_loop`
optimization expands the test hold by 18 slots. Every successful load and all
eight genuine second-entry rejections have separate complete logs per guest.
Native tracing observes 8,388/9,033 `pcpu_block_update` calls, including
5,433/6,058 BusyBox calls, with no recorded loss. Those native kernel workload
calls are distinct from private compiled component execution.

## Costs and preceding regression

| Measurement | Separate native median | Compiled median |
|---|---:|---:|
| Failed preparation and discard | 25.276 ms | 19.145 ms |
| Complete two-entry preparation | 39.441 ms | 28.364 ms |
| Final migration begin command | 0.830 us | 27.440 us |
| Generated one-object copy command | 0.7955 us | 24.835 us |
| Whole-set/layout publication command | 1.060 us | 26.910 us |
| Closed entry through publication | 709.786 us | 751.630 us |
| Old journal and descriptor retirement | 171.4035 us | 110.185 us |
| Ordinary boundary plus source invocation | 5.575 us | 52.895 us |

Preparation includes bootstrap ELF/BTF/maps, actual stock loads, failure controls
and observations. Begin/copy/publication include test-run and metadata transport.
Closed-entry time includes actual release/join, cancellation, inverse-domain
refusal where applicable, deliberately failed publication, rollback, repeated
copying and full observations. Retirement includes repeat-inverse and bootstrap
close controls. Ordinary time includes reservation/transition/completion,
diagnostic target and result checks, map/test-run transport and both Linux calls.
It measures the full fixture boundary, with a compiled range up to 11.891 ms,
rather than the cost of a bare compiler call. Other workstreams share the host; no
causal speed advantage or zero added ordinary-call cost is established.

[results/rt-entry-set-layout-regression-20261013-01](../../results/rt-entry-set-layout-regression-20261013-01/)
passes the preceding accounting mode with journals: 26 loads/closes, nine
publications, 288 source calls and zero failures. All six complete state/verdict
streams match both guests and the previous pushed `rt-entry-set-effects-20261013-01`.
Its manager still processes 7,245 instructions. The first extraction command
failed because the general and migration verdicts repeated the same dictionary
keywords; merging those already-agreeing counters repairs the report without
changing any source, object or execution. Both first builds and both KVM pairs
pass; no failed guest is omitted.

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --layout --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/run_entry_set.py --effects --out results/REGRESSION
python3 archive/experiments/rt-component-runtime/extract_entry_set_layout.py \
  --run results/NEW-RUN --regression results/REGRESSION
```

The adjacent `entry-set-layout-*.csv` files retain full objects, journals and
transactions, schema, actual program IDs and shapes, every load/rejection
reference, times, traces, provider comparisons and regressions. Each is below
1 MB. Raw work/output is compressed and retained; canonical IR, BTF and images
are read in place. Complete source users/objects/aliases and producer discovery,
independent direct-call patching across loaded components, source callback/timer/
work registration idioms, runtime/verifier/JIT handover and live BusyBox binding
remain open. This finite private task-context test does not prove the complete
frozen switching obligation list.
