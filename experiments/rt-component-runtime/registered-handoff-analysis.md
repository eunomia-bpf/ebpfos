# Registered input deferral across a layout epoch

The compiled runtime now has an executed integration check for an input that
already reserved the old registered target, relinquishes that reservation,
survives layout migration and rollback, then selects the new target and completes
once. The existing product C APIs need no algorithm change; their interface now
states the layout-independent scalar-input requirement explicitly. Preparation
and observations remain C++ using libbpf's C API. Python only runs and reports.

## What the check exercises

The selected Linux component remains `pcpu_block_update`, with the original
eight signed fields in a 32-byte owned record. Its second compiled version adds
a zero-valued 64-bit prefix, making the record 40 bytes. Both original provider
objects are byte-identical to the earlier allocator run. The compiler-generated
migration transfers named values from both actual BTF layouts; the generated
reverse migration refuses a nonzero prefix before copying. Two runtime export
slots refer to the same original Linux function, not two Linux functions.

The earlier eight switch trials still run with actual held old source entries,
registration rollback, parked input selection, pre-execution deferral and bound
completion. Two following trials add 32-to-40 and 40-to-32 publication while a
previously reserved input is returned to waiting:

1. Load the independently admitted candidate and consume BusyBox request 129
   or 130. Accept its scalar arguments, select the old registered target and
   reserve pending execution with one ticket for both records.
2. Close admission. The pending holder refuses both drain and migration without
   changing the input or executing source work. Return it to waiting and
   relinquish the selected target; only then does the complete private inventory
   drain. A closed registered dispatch preserves the waiting input.
3. Copy with the actual generated migration and cancel it. Fail the second
   registration predecessor and roll back partial publication. In the reverse
   direction also test the unsupported nonzero prefix. Each boundary retains
   the complete waiting input, current old state and old registered graph.
4. Publish the new code, layout and both exports in one epoch. Dispatch the
   saved acceptance again, obtaining a fresh ticket and current target. The old
   ticket cannot complete this new owner.
5. Remove the old registrations and close the old actual program descriptor
   while the input still holds the new pending version. Execute the new source
   entry once, with its two original Linux calls, and complete the bound pair
   after actual return. Duplicate completion changes neither record and adds
   no source call. Acknowledge the corresponding BusyBox request afterward.

The input record holds operation, acceptance and two scalar arguments in stable
storage, with no captured old object or executable pointer. This does not permit
dropping an old-layout payload holder. Every layout user in this private fixture
is represented by the admitted source entries and explicit inventory; global
Linux layout-user discovery is still open.

## Runs and retained evidence

Final separate native/eBPF KVM pairs:

- `results/rt-registered-layout-handoff-20261013-04/`
- `results/rt-registered-layout-handoff-retention-20261013-02/`

Both execute the 130-request BusyBox mount, copy and comparison workload. Requests
129 and 130 supply the additional inputs and are acknowledged only after the
corresponding migration, retirement and completion. Native Linux invokes the
original x86 source body; its existing changed-layout adapter transfers named
values around that original body. The compiled guest executes the actual
verified C runtime, generated migration and compiled Linux source. No native
source fallback or live native/eBPF entry bridge is added.

Earlier passing pairs `results/rt-registered-layout-handoff-20261013-01/` and
`results/rt-registered-layout-handoff-retention-20261013-01/` establish the same
private lifecycle, but their two added cycles followed completion of the
128-request workload. They are retained separately and do not establish workload
synchronization for those cycles. Inspection of that execution window led to
the two additional producer requests. A C++ preflight also caught a missing
`std::cin` declaration; the controller uses its existing stdio input interface.

Host attempts `results/rt-registered-layout-handoff-20261013-02/` and
`results/rt-registered-layout-handoff-20261013-03/` stop during preparation:
the shared `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a` had disappeared.
Neither runs a guest. Final runs use the remaining archive in place at
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a`.
Its different identity is recorded; these attempts are not verifier failures.
The original default-library pairs remain separate controls.

The prior published input controls at
`results/rt-registered-input-20261013-02/` and
`results/rt-registered-input-retention-20261013-02/` remain in the extraction.
The complete eight-trial input, registered-entry and held-call streams from the
new final runs are byte-identical to their respective earlier controls.
No trial projection or padding exclusion is applied.
Extraction passes 80 complete native/eBPF stream comparisons and six comparisons
with the retained eight-trial controls, for 86 successful comparisons total.
All four final guest/controller and workload return codes are zero.

[Results](registered-handoff-results.csv),
[full-stream comparisons](registered-handoff-differential.csv),
[66 new handoff stage records](registered-handoff-stages.csv),
[host attempts](registered-handoff-attempts.csv),
[program metadata](registered-handoff-programs.csv),
[source phases](registered-handoff-cases.csv),
[complete migration storage](registered-handoff-migrations.csv),
[registration storage](registered-handoff-effects.csv),
[execution policy](registered-handoff-policy.csv),
[held calls](registered-handoff-inflight.csv) and
[retained journals](registered-handoff-retention.csv) preserve key evidence.
Every source-call total is checked against actual before/after phase tags.
All raw roots are compressed; failed preparation trees are retained until
analysis and extracts are pushed, then archived with byte verification.

## Admission, measurement and limits

The fixed L1 image is read in place at
`.build/p-native-source-prototypes-20261013/image`: Linux 7.1.8 #6 SMP PREEMPT,
clang/LLD 18.1.3, four CPUs and 1 GiB, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The frozen project compiler record supplies seven lowering stages and 23 plugins.
[Context](registered-handoff-context.csv),
[actual admission](registered-handoff-verifier.csv) and
[provider comparison](registered-handoff-providers.csv) retain identities and
unchanged original code. Managers process 9,919 and 13,213 instructions with the
unchanged 1,000,000 work limit. Source roots process 901/1,013 instructions;
existing diagnostic holds remain bounded test controls. No compiler, kernel,
native-set declaration, verifier budget or KOperation changes.

Final per-guest totals are 292 original source calls, 11 loads and program closes,
10 publications, 10 accepted/deferred/completed registered inputs, 10 copied
cancellations, 10 partial registration rollbacks, five unsupported reverse
migrations and 32 stale migration-command refusals. The new two-trial portion
has ten expected refusals, two cancellations, two partial rollbacks and one
unsupported inverse. Combined journal checks also retain eight held aborts,
eight held publications and 64 competing-command refusals. Unexpected failures
are zero.

Timing values are extracted from actual guest clocks in
[boundary and publication intervals](registered-handoff-timings.csv) and
[128 ordinary intervals per guest](registered-handoff-ordinary.csv). The two
new cycles per guest are scheduling-sensitive observations, not a latency bound
or throughput comparison. Their publication interval includes migration and
three controller invocations; waiting includes rollback, observations and
transport. Ordinary source bodies remain unchanged direct calls without a
registry lookup or switching counter. Whole-entry measurements include runtime
boundary work and transport and do not establish zero total overhead.

| Final pair | Guest | New publication median (us, two cycles) | Waiting median (us, two cycles) | Ordinary median (us, 128 intervals) |
|---|---|---:|---:|---:|
| Primary | Native | 0.730 | 129.793 | 2.270 |
| Primary | Compiled | 26.835 | 442.875 | 27.145 |
| Retained journal | Native | 1.080 | 157.414 | 2.331 |
| Retained journal | Compiled | 4.700 | 189.160 | 10.440 |

Primary native/compiled loading medians are 2.402/7.044 ms, and old retirement
medians are 34.711/58.625 us. These intervals include guest scheduling and
observations; the variation between pairs precludes attributing a speed ratio
to the unchanged source code or the library change.

[Filtered Linux traces](registered-handoff-trace.csv) describe BusyBox's native
kernel paths separately from the private compiled source entries. The ledger
records runtime-published exports; this component performs no source callback
or timer registration in this fixture. General Linux queues, object payloads,
rearm producers, deadlines, complete context/layout-user closure, physical
reclamation, live BusyBox entry binding and all-eBPF boot remain open. WK's
latest completed line lists 60/1,012 BusyBox-path functions admitted with closure;
this step adds no original admission and the measured live replaceable share
remains zero. No whole-image batch or canonical IR/BTF/image copy ran.
