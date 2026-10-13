# Runtime owners publish, reverse and remove their entry registrations

The compiled owners now use the existing program/effect ledger for their two
entry routes. Separate native/eBPF KVM matches partial publication rollback,
retry, old-version retirement and final removal. Eight rollback trials per
guest preserve both old routes, the candidate reference and the complete
accounting history. Both builds and all four guests pass. All 143 comparisons
pass; live BusyBox replacement is still unverified.

## Implementation and the affected entry routes

The chosen Linux component remains `vm_stat_account`, with its original
accounting body and private full `mm_struct`. The management and parking
programs above it already have two independently inventoried entry slots.
Their compiled owners previously published plain program references; these
owners now prepare two registration records at typed selection and publish
through `ebpfos_program_publish_effects`. Release and removal use the matching
program/effect functions, which reverse registrations before descriptor close.
Each successful load still has its own nonreused handle.

The outer owner uses the same policy for the parking owner's replaceable
implementation. No additional owner layer is added. The outer owner itself
stays fixed. The fixture's named reference view overlays the existing
`ebpfos_program_registration`, and its execution/binding view overlays the
existing effect domain. This keeps C++ observation and preparation separate
from the C policy without duplicating retention state.

At entry, the C owner calls `ebpfos_execution_begin_registered` with the
corresponding route number. Selection and pending reservation share the same
inventory writer as publication and removal. Each route names an already
admitted program handle; the prepared program descriptor remains exclusively
owned. The journal does not grant executable authority. Symbol, prototype and
owned-type versions come from the actual BTF contracts of both owner objects;
their contracts match. The caller retains its private returned ticket through
execution and return.

These are two runtime entry routes into the same owner program, not two Linux
functions or newly implemented callback/timer/work registrations. The Linux
accounting body does not perform those registrations. Future-producer closure,
queued effects and real Linux operations tables retain their separate
obligations. The scalar ledger cannot establish them.

## Failure after the first registration is applied

Eight trials hold an actual old parking-owner invocation after its child has
reserved a pending entry. A second caller receives its own occupied error.
Closing the outer domain blocks publication, descriptor retirement and new
entry while the first owner invocation is still active. It returns entirely
in the original implementation and retains its private child ticket.

After that invocation drains, C++ changes only the candidate journal's expected
predecessor for its second route. The compiled publication applies the first
record, detects the stale second record and returns `ESTALE`. Its rollback
reverses the applied first record; the second remains pending. The test checks
both complete registry cells, the closed binding and the prepared program
reference against their pre-attempt values. It also checks the first record's
reversed state and zero applied count. Entry still returns `EAGAIN`.

A new typed selection rebuilds both records from current state. A fresh scan
then permits publication of both routes and the new code binding in one writer
epoch. A new-version pending entry does not retain the detached old program;
a fresh old-version scan permits retirement. Removing the old ledger leaves
both new registration identities intact. Final drain and removal clear both
routes and close the current descriptor. Descriptor tests refuse execution
through retired file descriptors. No ready-made native mechanism performs the
publication, inverse, reservation or close in the compiled guest.

The child remains unchanged across owner replacement, including its pending
ticket, program references and complete control prefix. The saved ticket
completes its unexecuted prelude through the new owner. Source operations are
neither replayed nor restored from an earlier snapshot.

## Actual KVM and extracted evidence

| Raw root under `results/` | Scope | Outcome |
|---|---|---|
| `rt-owner-effects-20261013-01` | Owner ledgers, registered entry, eight partial publications and retry | Native and compiled guests return zero |
| `rt-owner-effects-regression-20261013-01` | Preceding plain-reference owner workflow | Native and compiled guests return zero |

Each guest has four virtual CPUs and 1 GiB memory. The in-place L1 image is
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, reporting
Linux 7.1.8 #6 SMP PREEMPT. Clang/LLVM 18.1.3 compiles C through the retained
project passes. The exact pass, image, libbpf and BTF contract records are in
[context](owner-effects-context.csv) and [contracts](owner-effects-contracts.csv).
The declared native set, kernel and KOperations are unchanged by this step.
No whole-image batch runs here.

The new owner has 2,126 BPF instruction slots and 17 function records; its
actual verifier logs process 6,552 instructions within the unchanged 1,000,000
limit. Every successful owner load retains its own log and program metadata.
The original source providers are byte-identical to the published baseline.
Both management and both parking executable sections are unchanged; the owner
programs change as intended. The fresh plain-reference regression preserves
all seven previous executable objects. See [verifier](owner-effects-verifier.csv),
[metadata](owner-effects-metadata.csv) and [providers](owner-effects-providers.csv).

Each primary guest loads/closes/publishes nine owner programs, holds eight old
calls, records 250 whole-call markers and returns 88 expected lifetime or
publication refusals. There are 59 complete journal/registry observations,
35 owner control observations and 16 child observations. All owner markers
have matching entry and exit versions. The source workflow still loads/closes
17 components, publishes 16 times, completes 153 inputs through 354 original
Linux accounting calls and ends with fields 226/13/17/144 in the full
1,216-byte private object. Sixteen private child tickets remain correct.

[The extractor](extract_owner_effects.py) checks 70 fresh complete native/eBPF
streams, 34 preceding owner streams, 28 unchanged complete source/input streams
and 11 executable-section comparisons: 143 total. It compares the expanded
runtime and parking owner state as complete native/eBPF streams; their retained
hex prefixes now contain the ledgers, so they cannot equal the earlier smaller
owner records. All 20 CSVs are below 1 MB; the largest is 652,727 bytes.
[Registration records](owner-effects-registrations.csv),
[complete inputs](owner-effects-inputs.csv), [child state](owner-effects-children.csv)
and [comparisons](owner-effects-differential.csv) retain the key observations.

The initial extraction selected the earlier owner-handover baseline, before
`REOPEN` landed. Seven-object checking correctly refused its three older owner
objects, while the four child objects matched. The extractor now uses the
published `rt-owner-abort-regression-20261013-01` snapshot, which contains
`REOPEN` and the same workflow. All seven regression objects match that
snapshot. This was a comparison-baseline correction; neither KVM pair nor
emitted code needed repair.

## Timings and remaining scope

| Median, microseconds, including test transport | Native | Compiled |
|---|---:|---:|
| Outer owner publication | 1.821 | 35.130 |
| Outer owner descriptor retirement | 82.372 | 110.370 |
| Management publication | 1.735 | 35.045 |
| Parking publication | 6.885 | 62.685 |
| Ordinary entry and accounting test operation | 97.093 | 202.610 |

[Timings](owner-effects-timings.csv) retain every observation. Preparation
medians are 90.793 ms native and 87.532 ms compiled for the outer owner,
including actual loads and level-two verifier logging. These finite timings
include orchestration, scheduling and test-run transport. They do not isolate
ledger instruction cost or establish a causal comparison against another run.
Ordinary original Linux calls contain no added ledger lookup or switching
check: their providers and the management/parking executable bodies are
unchanged. Registered entry selection occurs at the inventoried entry boundary.

This run starts with the expanded owner layout; it does not migrate that owner
layout while live. The previously tested allocator layout migration remains a
separate result. Private caller inventories are supplied, not discovered from
all real Linux users, aliases or rearm producers. BusyBox generates the same
128 workload requests, and separately traced native BusyBox activity is retained
in [trace data](owner-effects-trace.csv); neither establishes live replacement
of its kernel execution path. This step adds zero original admissions and zero
live replaced BusyBox-path functions. The 80% goal remains open.

All new raw output and work archives remain compressed under the two cited
roots. Canonical IR, BTF and images are reused in place.
