# Independently loaded allocator layouts

Independently loaded `pcpu_block_update` components now use the compiled
runtime's BTF-generated migration and rollback. Separate native/eBPF KVM agrees
on nine loads, eight layout publications and 272 original Linux source calls.
Cancelled copying and partial publication preserve completed old work and the
loaded candidate. Unsupported reverse migration and stale management commands
refuse. This closes the loading/migration integration for one private allocator
object; live BusyBox-path replacement remains zero.

## Runtime and typed storage

[`program_migration.c`](../../runtime/link/compiled/program_migration.c) takes a
prepared loaded registration, its selected handle and its actual effect journal.
The existing migration begin checks closed entry, complete fresh drain and
prepared typed selection while reserving the inventory writer. Successful begin
marks the loaded reference migrating. Reference release/load/publication cannot
discard or replace that reservation. Abort/publish require both begin's saved
token and that same migrating loaded handle.

The generated migrator copies actual source objects into disjoint inactive
storage, followed by the existing ordered advance. Publication requires complete
copying and applies/commits the retained export journal before releasing the new
entry graph. The wrapper retains the actual completed journal with the loaded
reference and changes it to published. Abort retains the descriptor as prepared
and archives the actual reversed journal. A failed inverse keeps the writer and
reference reserved for repair. The cold owner serializes these operations,
including reference/journal updates after the underlying writer returns, before
starting another transaction. Ordinary source calls inspect none of this state.

The existing [selected allocator layouts](pcpu-analysis.md) remain 32 and 40
bytes. The changed type adds an eight-byte unsigned prefix, declared default
zero, shifting all eight original fields. The original and relaid-out Linux
bodies come from the earlier admitted provider artifacts; no body is rewritten
by hand. The C++ BTF generator runs again on both actual schema layouts and
emits C forward/inverse functions with size/offset assertions. Forward preserves
all eight integer fields and initializes the prefix. Reverse refuses a
nondefault prefix before writing any destination. [Schema CSV](loaded-layout-schema.csv)
retains the actual type versions and generation counts.

Each component object contains its entry, typed C export, original internal
body and diagnostic wait callback. Calls to the source body are direct linked
BPF subprogram calls. The manager and each source program share its appropriate
typed owned map through bootstrap map references. Source calls update those
objects directly; C++ observations never copy source state into or out of the
callee on an ordinary call. The old 32-byte and new 40-byte allocations are
stable, disjoint and separate from manager metadata and diagnostic release flags.
At a successful publication only the selected layout is callable through this
private entry domain. Aborted/inactive allocations stay resident and unreachable
through its admitted entries.

The complete private closure contains one object, two execution slots and two
runtime export cells for its direct source call sites. All its old users drain
before copying; the manager/migrators explicitly know both layouts. No object
pointer escapes the test, so no alias rebasing is needed. This is not Linux's
complete live per-CPU object population or every kernel layout user. The Linux
helper registers no callbacks/timers/work; source registration discovery and
producer closure remain open. Complete preparation and independent cross-program
direct-call patching remain open too.

Product policy and generated migration are C, compiled through the project's
pipeline into admitted eBPF. C++ uses libbpf's C API for bootstrap ELF/BTF/maps
and observations. Python only orchestrates/reports. The existing stock program
load and close helpers create and retire the actual descriptors. No new
KOperation, native-set entry or kernel change is added.

## Differential and failures

[Run 03](../../results/rt-loaded-layout-20261012-03/) first completes both guests.
[Final run 04](../../results/rt-loaded-layout-20261012-04/) retains the actual
inverse error and adds refusal of another loaded reference's commands. Each of
eight trials holds an actual old source syscall between two source calls while
the compiled manager loads a new component. Closing entry preserves the old
binding. Live drain/publication refuse; the old syscall returns entirely in its
old variant before fresh complete drain permits migration.

An actual inactive copy is first cancelled with EIO. The candidate descriptor
returns to prepared, old completed state and exports remain intact, and entry
stays closed. In four reverse trials an intentionally nonzero added field makes
the generated inverse refuse ERANGE with inactive destination bytes unchanged;
abort preserves the current nondefault state and error. Repair of the current
prefix, repreparation and a fresh scan permit another attempt.

Next a damaged second export predecessor causes partial publication to reverse
the first applied export. The old object and registry remain unchanged and the
candidate stays loaded/prepared. Delayed abort/publication tokens and commands
naming the old loaded reference cannot consume this reserved migration. Fresh
preparation/copy then publishes one coherent loaded code/layout graph.

The old journal and descriptor retire while a new pending entry remains valid.
Duplicate old removal preserves successor exports. Sixteen acknowledged BusyBox
requests execute the new private component. At final removal a damaged owned
export refuses its inverse while preserving the descriptor and closed binding;
repair and fresh drain clear all exports and close the final descriptor.

| Final run 04, each guest | Result |
|---|---:|
| Independent loads / layout publications | 9 / 8 |
| Original Linux source calls / source observations | 272 / 136 |
| Policy / effect / migration / in-flight observations | 57 / 42 / 36 / 24 |
| Cancelled copied candidates / partial-publication rollbacks | 8 / 8 |
| Generated reverse refusals / current export inverse refusals | 4 / 1 |
| Stale-token and wrong-reference migration refusals | 32 |
| Removed journals / closed descriptors | 9 / 9 |
| Stale releases / actual descriptor-number reuses | 7 / 7 |
| Current release and live publication refusals | 16 |
| Bad BTF loads preserving ownership / failures | 9 / 0 |

[Results](loaded-layout-results.csv), [source states](loaded-layout-cases.csv),
[complete policy](loaded-layout-policy.csv), [effect storage](loaded-layout-effects.csv),
[both object layouts and complete migration storage](loaded-layout-migrations.csv),
[actual in-flight calls](loaded-layout-inflight.csv) and
[loaded program metadata](loaded-layout-programs.csv) retain small key data.
Both guests' source, policy, effects, migrations and in-flight streams agree
byte for byte. The complete storage dumps include initialized padding, all
reserved journal records and inactive bytes. Numeric descriptors/program IDs
are separately observed rather than normalized into equality. Every successful
close produces EBADF in `fcntl(F_GETFD)`.

Native Linux runs in a separate guest. Its runtime policies use native syscall
adapters; its old source entry uses the original x86 body. Its new-layout oracle
copies named fields to an original-layout record, runs that original algorithm
and copies fields back. It does not use the transformed BPF body as its own
oracle. Native loads the same component images for the descriptor baseline but
does not execute their BPF source entries. Both guests receive 128 concurrent,
acknowledged BusyBox mount/copy/comparison workloads. These live Linux kernel
paths remain native and distinct from the private tested component.

[Host attempt 01](../../results/rt-loaded-layout-20261012-01/) stops at the new
runtime file's missing errno include. [Host attempt 02](../../results/rt-loaded-layout-20261012-02/)
finds the selected provider run has been archived by shared retention. It tries
an absent direct work archive. The repaired orchestration reader streams either
direct or nested work archives and restores only named selected providers/native
references. Neither setup failure runs a guest. Run 03 matches state but its
fixture labels the generated ERANGE inverse refusal as an EIO abort. Run 04
passes that actual error through and checks the journal, keeping EIO only for
explicit cancellation. The runtime abort API already retained its caller's error.

[Effect-only regression 06](../../results/rt-loaded-effects-20261012-06/) verifies
the previous mode with the shared fixture/entry changes and archived provider
reader. Its nine loads, eight publications, 272 calls, eight rollbacks and nine
removals still match separate KVM with zero failures. [Regression CSV](loaded-layout-regression.csv)
retains the verdicts.

## Admission, timing and remaining work

The existing fixture-free L1 image is read in place: Linux 7.1.8 / LLVM 18.1.3,
four CPUs / 1 GB, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The full frozen compiler is restored from the earlier runtime record. This image
predates the latest declared-native registration image. [Verifier CSV](loaded-layout-verifier.csv)
records manager 7,443 processed instructions in final run 04 (7,433 in run 03),
old component 645 and changed component 757, under the unchanged 1,000,000 limit.
Manager verbose logging supplies no stack summary; none is inferred. Components
have four functions, stack depths 24+0+0+0, 260/262 translated slots and
1,110/1,122 JIT bytes. Component objects are unchanged between successful runs.

[Final timings](loaded-layout-timings.csv), native/compiled medians:
load 4.727/2.207 ms; migration begin/copy/publication 0.610/4.870 µs;
old retirement 69.327/214.300 µs. The full closed-entry window is
315.457/375.469 µs, with ranges 259.876–1,669.707/282.136–1,439.522 µs.
It includes deliberate failure controls, repeated copies/scans, journal logging
and old-call release/join. Loading precedes closing entry. Successful migration
timing includes three controller/manager invocations and their observation reads,
not just generated stores. Release-to-join medians are 158.034/148.669 µs.

[Ordinary entries](loaded-layout-ordinary.csv) have medians 4.940/13.590 µs,
including three manager invocations, two source calls and observation transport.
Neither the source body nor direct source call adds switching lookup/accounting;
these measurements establish no zero-total-overhead or causal speedup. Timing
outliers remain retained; eight switch samples and shared-host scheduling limit
attribution. [Filtered traces](loaded-layout-trace.csv) record 6,779/8,360 actual
allocator calls, including 4,378/5,643 BusyBox calls, without recorded trace loss.
Those are separate from the private source call count.

The next work is integration with real BusyBox-path entries as the required
compiled caller/context closures admit. WK currently records 53/1,012 admitted
BusyBox-path functions; this private runtime test adds no admitted function or
replaceable-path percentage. Complete Linux object/reference/producer discovery,
pointer rebasing, independent direct-call patching, physical reclamation and
full ELF/BTF preparation after handoff remain open. This is finite private-domain
evidence, not an all-interleavings or whole-kernel switching proof. No whole-image
batch ran. Raw logs, selected build work and guest output remain compressed under
each cited run; no canonical IR, BTF or image is copied.
