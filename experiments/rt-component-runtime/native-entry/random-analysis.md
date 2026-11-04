# Native imports at a real replacement entry

The component packager now places generated helper functions in `.text` while
preserving declared program roots and native `.ksyms` declarations. Separate
native and compiled KVM guests pass **709 current checks** after this repair.
The existing five BusyBox components still switch all **fourteen original
Linux entries**. A fresh preceding five-component pair passes **293 checks**.
[Check scopes](../../../archive/experiments/rt-component-runtime/native-entry/random-data/checks-summary.csv) separate these fresh checks from
historical tables retained by the earlier report extractors.

The next selected original, `randomize_page`, does **not** become a sixth live
component. Its registered `get_random_u64` dependency admits in the private
component SYSCALL context used for preparation, but the retained L1 native-set
filter refuses it in the actual TRACING replacement context. Both actual-entry
loads return **EACCES** after 36 processed instructions. Neither entry attaches
or executes. Private execution and successful cleanup receive no additional
BusyBox replacement credit: fourteen of 1,012 remains about **1.38%**.

## Selection, source and checked linking

WK's completed open-boundary `20261014T200028Z` lists `randomize_page` as
compiled, own-body admitted and closed. The [selected row](../../../archive/experiments/rt-component-runtime/native-entry/random-data/wk-selection.csv)
records that result without promoting it to actual-entry admission. This small
scalar function runs during actual BusyBox execs and exercises a dependency
already registered by the execution image. It was chosen to extend runtime
loading/linking to an admitted BusyBox original that calls the declared native
set, rather than another independent scalar leaf.

The runner selects the original function from the matching image's
`/var/tmp/sc-native-inline-cr4-20261012/image/mm/util.o`, read in place. Its
alignment, overflow cap, page count, zero-range return and random remainder
algorithm remain source instructions. Version two applies ordinary O3 to that
source. The scoped native declaration file contains only `get_random_u64`;
the import pass reports **one native entry, zero replaced source bodies, one
native call**. The original root remains a compiled subprogram. The existing
export utility preserves its C interface and checked native declaration;
source-derived field extraction finds an empty kernel write set in both versions.
The closed-source write-contract utility is not changed to accept external
bodies. Normal typed imports, BTF checking, field extraction and final verifier
checks still run. [Source scope](../../../archive/experiments/rt-component-runtime/native-entry/random-data/source-writes.csv) records the
empty write set and native dependency.

Each candidate version has its own BPF object, with original members as direct
subprogram calls and the native RNG resolved at loading. There is no symbol
lookup on the source call path. The actual root binds native BTF function
**55839**, prototype **23063**, with two unsigned-long arguments. The native
RNG is function **46602**, prototype **1102**, with no arguments and a scalar
return. The native-call program-type filter remains in force. This tests
candidate loading against that interface; it does not establish a complete
compiled calling context for replacing the original exec path.

## Compiler repair and counterexamples

[Run history](../../../archive/experiments/rt-component-runtime/native-entry/random-data/run-history.csv) retains all seven attempts under
`results/rt-busybox-random-20261014-01/` through `-07/`.

1. In `-01`, an outlined native-return observer helper inherits its parent's
   `fexit/randomize_page` section. Libbpf refuses its relocation before checking
   that observer. Independently, the first compiler boundary includes the root
   itself and incorrectly reduces it to a native declaration. No compiled
   original executes. The scoped declaration file removes that mistaken cut.
2. The C++ packager moves every defined non-root function with an inherited
   section to `.text`. Declared roots retain their program sections; native
   declarations retain `.ksyms`. The focused host regression fails with the old
   tool on `member` and passes with the repair, including existing reader,
   debug-type, pointer-choice and BPF generation assertions. The corrected
   native observer actually loads and runs in `-02`. The compiled actual entry
   then exposes the native-call context refusal. Its first instrumented form
   processes 153 instructions before that refusal.
3. `-03` stops at a C++ narrowing diagnostic before KVM. An explicit unsigned
   attachment type fixes that build error.
4. `-04` records the actual-entry refusal, then the private SYSCALL load returns
   EINVAL before verifier analysis because its required sleepable flag is
   absent. The flag is restored for that private context.
5. In `-05`, the native RNG call is accepted in SYSCALL context, but a diagnostic
   output store at input offset 16 violates the component call frame's read-only
   input contract. It refuses after 59 processed instructions. The observer
   now records the result in its own data map. No context access rule changes.
6. `-06` admits both private versions and completes all 128 calls. Stale cleanup
   preserves both descriptors, and the second actual-entry refusal closes them.
   The controller then expects EBADF from BPF object-info on the closed descriptor;
   this L1 returns EBADFD (77). The final control uses `fcntl(F_GETFD)`, whose
   actual closed-descriptor result is EBADF. This corrects the observation,
   not the compiled runtime's cleanup.
7. `-07` completes both guests and every current comparison. The repaired
   packager is supplied to all five existing groups as well as the new candidate.

Host controls remain diagnostics, distinct from KVM execution. Failed raw
outputs and verifier logs remain compressed alongside the successful run.

## Compiled candidate ownership and failure reversal

The existing product C `ebpfos_program_batch` executes inside the verified
compiled manager. C++ prepares ELF objects, transports commands and observes
results; Python builds and extracts reports. No native implementation of the
runtime policy is added. The [five candidate states](../../../archive/experiments/rt-component-runtime/native-entry/random-data/random-candidate-history.csv)
are measured while all five real component journals are present:

| Operation | Result | Candidate epoch | Owned program descriptors |
| --- | ---: | ---: | ---: |
| Prepare actual version one | -13 | 1 | 0 |
| Prepare private version one | valid descriptor | 2 | 1 |
| Prepare private version two | valid descriptor | 3 | 2 |
| Delayed cleanup at epoch two | -116 | 3 | 2 |
| Prepare actual version two | -13 | 4 | 0 |

The delayed cleanup leaves the complete candidate record unchanged; both
private program IDs, types and JIT sizes remain readable. A real refused load
then runs the compiled inverse over the positive prefix and closes both
descriptors. Recovery is clear, cleanup error is zero, and all five live
publication records compare byte-for-byte with their saved values at every
candidate stage. These are unpublished programs; closing their descriptors
does not establish physical code reclamation or reverse completed RNG effects.

The two [private programs](../../../archive/experiments/rt-component-runtime/native-entry/random-data/random-programs.csv) each have 104 BPF
slots, three functions and 527 JIT bytes, and process **173** instructions.
The compiled manager processes **3,605**. The [program-context table](../../../archive/experiments/rt-component-runtime/native-entry/random-data/context-boundary.csv)
and [verifier records](../../../archive/experiments/rt-component-runtime/native-entry/random-data/verifier.csv) distinguish successful private
loads from the two actual-entry refusals. All limits remain **1,000,000**.

## Native differential for the random result

The native guest records 64 actual BusyBox calls, their arguments, returned
pages, task identities and entry/return times. A read-only fexit observer on
the original `get_random_u64` records the actual word returned during each
call. Each private version executes the same 64 scalar argument pairs through
the existing component SYSCALL test interface. Temporarily naming the
controller `busybox` labels those private observations; it does not make them
actual BusyBox entry replacements.

All **192 source observations** (64 native, 128 private compiled) join to
exactly one native RNG return in the same task and call interval. For the
observed aligned, positive, nonwrapping input profile, each result satisfies
the original exact relationship:

`result = start + 4096 * (observed_random_word % (range / 4096))`.

[Joined records](../../../archive/experiments/rt-component-runtime/native-entry/random-data/word-offset-relations.csv) preserve every argument,
source result, observed RNG word and derived page. Both modes use the observed
exec profile `start=6352896`, `range=1073741824`. Independent guests' random
words are never equated. This is a differential of source computation with
its actual nondeterministic input; it establishes neither statistical RNG
quality nor execution coverage of the zero-range, unaligned or overflow paths.
The 128 private calls consume real RNG outputs and are not rolled back when
their program candidates are discarded.

The word observer retains its first 8,192 returns; it sees 17,640 in the native
guest and 17,768 in the compiled guest. All needed joins precede capacity
exhaustion. [Capacity counts](../../../archive/experiments/rt-component-runtime/native-entry/random-data/random-word-capacity.csv) expose that
limit; the bulk word streams remain compressed raw output. No claim covers
later unrecorded RNG values.

## Existing live switches and timings

After the candidate failure, the five groups perform their forty held-call
switches and sixteen partial-publication reversals under the BusyBox workload.
Their original source modules and authority tables remain unchanged. The
newest live classifier alone conserves **533,813** entered/completed calls,
including **396,176** labeled BusyBox calls; its eight held calls retain their
original versions. Removal reaches ABSENT at epoch ten, preserves the other
four journals and stops both retired counters. The 96 exact fault results,
256 mapped-page values and nine BusyBox outputs still match separate native
Linux. Earlier groups retain their file, exec, mapping, allocator and wait
differentials in the nested CSVs.

The [candidate timings](../../../archive/experiments/rt-component-runtime/native-entry/random-data/timings.csv) measure cold management:
two actual-import refusals have median **1.208 ms**, two private preparations
**2.177 ms**, and stale cleanup **890 ns**. These include request transport and
verifier work. The existing live classifier's [switch timings](../../../archive/experiments/rt-component-runtime/native-entry/random-data/prior-timings.csv)
have median **357.713 ms**, including the held-call diagnostic and L1 grace
periods. Instrumented ordinary 32-page map/fault/read/unmap batches have medians
**127.8565 us native**, **143.000 us compiled**. They establish no zero-total-cost
claim. The source path reads no publication journal; this step adds no native
import to an ordinary live call because both actual candidates refuse.

The fresh preceding run, `results/rt-random-fault-regression-20261014-01/`, uses
the same repaired packager with the preceding five-component mode. Its
[293 checks](../../../archive/experiments/rt-component-runtime/native-entry/random-data/checks-summary.csv) pass separately; its manager
processes 2,709 instructions. It contains no randomization candidate.

## Execution identity and remaining obligations

Both pairs boot separate native and compiled four-vCPU, 1,024-MiB guests using
`qemu-system-x86_64 -enable-kvm -cpu host`. The actual image SHA-256 is
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
This is the retained L1 Linux 7.1.8 execution image from generic kernel pin
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, built with LLVM/LLD 18.1.3;
it contains the previously recorded typed-store/global-contract extensions
and exclusive entry replacement substrate. It is **not unmodified stock
Linux or the latest WK checker image**. No newer WK admission or invalid-caller
result is inferred from these older-image runs. The selected source uses only
scalar native-call arguments. [Execution records](../../../archive/experiments/rt-component-runtime/native-entry/random-data/execution.csv)
and raw compiler/runtime bundle records retain the actual identities.

No kernel, native registration, verifier semantics, budget or KOperation is
changed. No whole-image batch runs. The program-type restriction is a real
remaining integration constraint: extending imports to a replacement entry
requires its actual execution-context contract, not merely copying a SYSCALL
admission. The five existing components continue independently. Complete
source effects, all live callers/aliases, joint layout migration and rollback,
arbitrary saved frames and physical reclamation remain open. This step changes
no owned source layout and supplies no layout-migration claim.
