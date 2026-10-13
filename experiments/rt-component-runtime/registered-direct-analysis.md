# Registered accounting requests without the diagnostic entry hold

All 128 BusyBox-generated accounting requests now use the registered-input
boundary with the original Linux `vm_stat_account` component: accept flags and
page count, select/reserve the current export, execute its admitted source,
then complete input and execution before acknowledgement. Eight additional
inputs exercise switching, rollback, pending deferral and fresh selection.
Separate native/eBPF KVM matches 136 accepted/completed inputs and 288 original
Linux calls per guest, with zero unexpected failures.

The registered-entry diagnostic function and its hold map are absent from the
actual admitted manager object. The source-call hold remains a separate test
control for quiescence; the allocator regression also retains its journal hold.
The product C boundary algorithms are unchanged. C++ prepares actual typed
ELF/BTF objects and observes execution; Python only orchestrates and reports.

## Component and execution scope

The [existing selection](vm-selection.csv) records closure-complete original
`vm_stat_account` from WK's saved per-function table. Its real Linux callers
include exec, brk, mmap and unmapping. It owns `mm_struct.total_vm`, `exec_vm`,
`stack_vm` and `data_vm`, with no source callees, callback/timer registration
or sleeping. Its two prepared versions retain the same layout; the second uses
the earlier ordinary LLVM optimization. Both provider objects are byte-identical
to the original retained accounting run.

One complete 1,216-byte private `mm_struct` stays shared by independently loaded
source programs. A held old entry accounts pages, keeping nonzero live state
and its original source frame through loading and refused publication. Its
second original source call removes those pages after release. Fresh drain
allows code/export publication while retaining every byte. Old-descriptor
removal occurs with a new pending entry held. Source calls stay direct inside
each entry and gain no registry lookup or switching counter.

Switch-time accepted inputs remain outside their targets until registered
dispatch. They survive closed admission, partial registration rollback and
publication. A pending reservation blocks current drain and registration removal.
Bound deferral returns it to waiting; fresh dispatch obtains one new ticket for
both input ownership and execution. Old completion and executing deferral refuse.
Actual source return precedes one completion.

BusyBox performs 128 mount/file-copy/compare cycles and supplies measured page
counts. The controller chooses four source flag classes (exec, stack, writable
data and no class) and records each request in stable scalar input storage.
The compound boundary selects the current registered export under the same
inventory writer that claims its input and reserves execution. Original source
accounts/removes those accepted pages in its two calls. Complete observations
retain operation, arguments, acceptance, claimant, execution ticket, selected
target and registration through completion, before BusyBox acknowledgement.
The eight synthetic switch-time inputs are separate from these 128 requests.

These remain private source-layout objects and a syscall test-run entry.
BusyBox's live native kernel calls run separately from the submitted compiled
source. Scalar targets name the retained prepared/admitted programs; they grant
no executable authority by themselves.

## Runs and evidence

Final accounting: `results/rt-vm-registered-direct-20261013-02/`.
Both controller/workload pairs return zero. Each guest loads/closes nine actual
source programs, publishes eight versions, executes 288 original calls,
accepts/completes 136 inputs, defers eight pending inputs and passes 47 input
refusals. The workload-specific verdict records 128 accepted BusyBox requests.
Nine intentionally invalid BTF loads refuse before runtime ownership changes.
Eight partial registration publications roll back; one current removal inverse
refuses while preserving its actual program descriptor.

The initial pair `results/rt-vm-registered-direct-20261013-01/` puts only the eight
additional inputs through the registered boundary; its 128 ordinary requests
use the earlier entry reservation. It passes with 288 original calls. Enrolling
ordinary inputs changes their boundary protocol while preserving the complete
source cases stream and byte-identical compiled manager object.

Allocator regression: `results/rt-pcpu-registered-direct-20261013-01/`.
Both guests pass 292 original calls, 11 loads/closes, ten publications and ten
accepted/deferred/completed inputs. Two inputs span generated 32/40-byte migration
in both directions, copy cancellation, partial registration rollback and
unsupported inverse refusal. BusyBox requests 129/130 remain unacknowledged until
those cycles finish. Journal controls pass eight held aborts, eight held
publications and 64 competing refusals. The earlier allocator's complete cases,
policy, held calls, registrations, migrations and journals from
`results/rt-registered-layout-handoff-retention-20261013-02/` remain unchanged.

The allocator controller was captured before the final VM-only workload branch
was added. Its captured/current source preprocess byte-identically under the
tested allocator flags; the compressed comparison stays in that raw root.
All three new builds and six KVM boots pass on their first attempts.

[Results](registered-direct-results.csv) and
[59 comparisons](registered-direct-differential.csv) contain 52 complete
unprojected native/eBPF stream matches and seven retained-control comparisons.
[128 complete workload records](registered-direct-workload.csv),
[127 accounting input observations](registered-direct-vm-inputs.csv),
[accounting entries](registered-direct-vm-entries.csv),
[143 allocator input observations](registered-direct-allocator-inputs.csv) and
[allocator entries](registered-direct-allocator-entries.csv) retain initialized
padding and full storage. Streams stay separate to keep every CSV below 1 MB;
no field projection weakens the differential.

[Held accounting state](registered-direct-held.csv) and
[actual field offsets](registered-direct-layout.csv) show complete source bytes
retained during loading/refused publication, and initial 101/13/17/19 counters
after original completion. Workload records match accepted arguments, same-ticket
bound ownership, actual source version and one completed record. Source totals
come from actual before/after phase tags. Other extracts retain
[cases](registered-direct-cases.csv), [policy](registered-direct-policy.csv),
[registrations](registered-direct-effects.csv), [migrations](registered-direct-migrations.csv),
[held calls](registered-direct-inflight.csv), [journals](registered-direct-retention.csv),
[layout handoff](registered-direct-handoff.csv) and
[actual program metadata](registered-direct-programs.csv).

## Admission and measurement

The in-place L1 image remains Linux 7.1.8 #6 SMP PREEMPT, clang/LLD 18.1.3,
four CPUs / 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, at
`.build/p-native-source-prototypes-20261013/image`. The frozen project compiler
has seven lowering stages and 23 plugins. Kernel declarations are read from
`kernel`, configured generated headers from `.build/v-container-kernel-check-20261012`;
typed import/link preparation checks them against the original provider. The
actual full source record is 1,216 bytes. libbpf is reused in place from that build.
[Context](registered-direct-context.csv), [admission](registered-direct-verifier.csv),
[original providers](registered-direct-providers.csv) and
[actual diagnostic-symbol/map absence](registered-direct-hooks.csv) retain the facts.
Accounting manager work is 6,326 instructions, source roots 354/351; allocator
manager work is 11,668, versus its prior 13,213 with the entry hold. Every work
limit remains 1,000,000. No compiler pass, kernel, native-set declaration,
verifier rule/budget or KOperation changes.

[Timings](registered-direct-timings.csv), final accounting native/compiled
medians: load 7.116/2.257 ms, publication 0.270/1.500 us, closed-to-publication
324.978/389.779 us, old retirement 66.777/72.677 us.
[Ordinary intervals](registered-direct-ordinary.csv) are 31.079/44.261 us across
128 requests per guest. They include acceptance, selection, completion, transport,
full state reads and report serialization; they do not isolate source-call cost.
Allocator publication medians 369.789/359.995 us include deliberate held journal
work and competing commands. These are neither scheduling-independent latency
bounds nor throughput comparisons.

[Filtered native path traces](registered-direct-trace.csv) retain actual BusyBox
kernel calls separately from submitted private eBPF executions. General source
registrations/rearm producers, payload/context/holder discovery, instruction
patching, complete live layout-user closure, physical reclamation and live BusyBox
entry binding remain open. WK's current completed line lists 60/1,012 admitted
BusyBox-path functions; this step adds no original admission. Registered requests
are runtime-tested for two original source components; measured live replacement
remains zero. Raw evidence stays compressed under all cited roots. No whole-image
batch or canonical IR/BTF/image copy ran.
