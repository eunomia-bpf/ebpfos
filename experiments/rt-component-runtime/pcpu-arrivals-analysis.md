# Accepted allocator calls through migration and rollback

The compiled runtime now retains accepted scalar calls to `pcpu_block_update`
while its private owned records change layout. Separate native/eBPF KVM agrees
on 152 accepted/completed operations, 368 Linux source calls, eight publications
and 385 complete observations. All 128 delayed entries and 128 delayed
completions refuse after record reuse. Eight acceptance attempts during a
reserved migration defer without modifying a record. No source provider code
changes, new KOperations, kernel changes or whole-image batch.

## Change and preservation

The [previous component/layout selection](pcpu-analysis.md) remains: original
Linux allocator hint logic, three private records, two typed resident graphs,
and generated BTF migration from 32 to 40 bytes and back. This step adds the
already compiled `arrival.c` protocol to the entry/client graph. Its stable
records retain operation identity, acceptance/claimant tokens and two scalar
inputs. Record membership supplies the stable owned object index; the inputs
contain a seed for the two source free-area updates and the entry role. They
contain no old object pointer or layout-dependent continuation. Both provider
objects are byte-identical to the previous measured versions.

An accepted entry carries its saved 64-bit acceptance. The existing
`arrival_begin_bound` validates that exact operation and reserves its execution
slot under the same runtime writer. The entry copies the retained inputs after
claiming them, selects its typed graph at entry, and calls the original Linux
body directly. Completion uses the claimant saved by that entry, then releases
its execution holder. Accepting another operation cannot recycle a waiting or
claimed record. The manager retains the full acceptance in the record rather
than truncating a positive token into the syscall program's 32-bit return.

In every trial, two old source calls are held between their two invocations.
Two future operations are accepted while those calls execute. Closing admission
refuses their entry while keeping inputs and tokens unchanged. After the old
users return, copying begins. Acceptance into the third record returns EAGAIN
while migration reserves the writer; that input is not yet accepted. After an
injected copy failure aborts with admission still closed, retry accepts it.
All three accepted operations remain waiting across old-source recovery,
reverse-migration refusal and partial entry publication rollback. Successful
publication lets them complete once in the new code/layout graph.

The 128 actual BusyBox mount/file workloads also use accepted entries. Each
record reuse is followed by a delayed old entry and delayed old completion.
Both return ESTALE without changing the new record, execution slot or source
count. The new operation then completes. External expected values independently
check retained operation/seed/role across rollback, rather than relying only on
native/eBPF agreement. The acknowledged FIFO keeps BusyBox producing work
through the controller's trials; it supplies scalar requests for the private
component, not live Linux allocator objects.

## Evidence

[Run 01](../../results/rt-pcpu-arrivals-20261012-01/) builds and executes the
arrival-enabled graph. [Run 02](../../results/rt-pcpu-arrivals-20261012-02/)
rebuilds the default graph without arrivals: the original 225 observations,
368 calls and eight publications still match. [Run 04](../../results/rt-pcpu-arrivals-20261012-04/)
reuses run 01's unchanged component object and native source objects, with the
stronger expected-input checks in the observation controller. All complete
normalized storage, input, source and journal tables match between separate
native/eBPF guests. Large hex dumps remain compressed in raw results.

| Arrival-enabled run 04, each guest | Result |
|---|---:|
| Accepted / completed operations | 152 / 152 |
| Source calls / publications | 368 / 8 |
| Complete observations | 385 |
| Copy/publication aborts / refused inverses | 16 / 4 |
| Delayed entries / completions refused | 128 / 128 |
| Acceptance deferred during copying | 8 |
| Failures | 0 |

[Results](pcpu-arrivals-results.csv), [source/epoch states](pcpu-arrivals-cases.csv),
[accepted-input states](pcpu-arrivals-arrivals.csv),
[journals](pcpu-arrivals-transactions.csv) and [actual exports](pcpu-arrivals-export.csv)
retain the small key data. Worker/manager process 103,873/10,982 instructions;
the default graph remains at 6,490/10,754. Both admit under the unchanged
1,000,000 limit. [Verifier CSV](pcpu-arrivals-verifier.csv) records actual counts.
The fixture-free L1 image is read in place, Linux 7.1.8 / LLVM 18.1.3, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`,
four CPUs / 1 GB, with the same frozen compiler stages as the previous run.
This is the measured older L1, not the latest SC native-set image.

[Filtered traces](pcpu-arrivals-trace.csv) retain 7,053/7,867 actual native
`pcpu_block_update` calls during run 04, without lost entries; task counts are
separate. Those are actual Linux caller activity during the workload, distinct
from private compiled calls. [Copy/publication timings](pcpu-arrivals-timings.csv)
have native/eBPF medians 226/730 ns. [Ordinary-entry timings](pcpu-arrivals-ordinary.csv)
have medians 650/1,000 ns, including invocation and entry/claim/completion
bookkeeping. This is a finite per-loaded-copy measurement, not a causal speedup
over earlier runs or isolated callee cost. No zero-overhead claim is made.

## Guest ownership and error collection

The shared prototype transport used by RT now launches through the existing
`GuestProcess` parent-death/independent-timeout helper. Guest init requests
power-off after output; the host reclaims images that halt. Actual launch argv
and outcomes are retained, with [guest-lifetime CSV](pcpu-arrivals-guests.csv).
This adopts the [existing lifecycle repair](../../archive/lessons/orphaned-kvm-guests.md);
it does not repeat or claim new SIGKILL/OOM lifecycle tests.

A controller error must also terminate the acknowledged producer before
waiting for it; otherwise the producer can keep waiting for an acknowledgement
the exited controller will never send. [Run 03](../../results/rt-pcpu-arrivals-20261012-03/)
deliberately gives the native controller an invalid mode. It returns the expected
2, the producer terminates, and KVM output is collected. This is a transport
failure control, not source execution or an admission result.

## Limits

Accepted scalar operations can wait across this private layout change because
their inputs and object keys do not depend on that layout. This does not transfer
a partially executed source continuation, old pointer, callback registration or
timer/work deadline. All live kernel object/reference and context discovery,
independent code loading/patching, retirement and zero-cost ordinary cross-component
calls remain open. The helper performs no callback/timer/work registration;
the tested journal belongs to the runtime's entry descriptors. Both graphs and
storage allocations remain resident. Live BusyBox-path replacement remains zero.
