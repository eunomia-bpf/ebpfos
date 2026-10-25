# Accounting operations retained through a switch

The compiled runtime now accepts scalar operations into stable records while
the accounting entry is closed, then claims and completes each after entry
reservation in the published version. Separate native/eBPF KVM matches all
**336 original Linux calls, 208 source states, 196 operation states and 65
export states**, with zero failures. All 24 accepted operations complete once.
This extends [accounting publication](vm-analysis.md) and its
[export ledger](vm-effects-analysis.md), addressing the frozen obligation to
conserve accepted arrivals through publication and rollback.

Product C in `runtime/link/compiled/arrival.c` uses the existing inventory writer
for acceptance, claim and completion. An occupied record refuses before
changing its operation or argument values. Acceptance stores both scalar
arguments and a unique positive writer token; claiming records a distinct
owner token. Completion requires that token and the claimed state. Completed
records can be reused, but a delayed command from a previous use cannot own
the new operation. The existing writer refuses overflow. The owner supplies
stable record membership/lifetime, operation semantics and the argument type
contract. These two scalar values are not pointer authority, callback
registrations or partially executed continuations. The compiled entry reserves
its versioned execution segment before claiming an operation; the record stays
claimed through the two original source calls and their completion.

BusyBox generates 128 requests from verified file-copy/size work in each
guest. Every 16 requests, two old-version accounting calls park with live
state and admission closes. Three more requests are accepted into the stable
records; conflicting acceptance refuses with the original payload intact.
Closed entries do not consume those records. A writer after a completed scan
makes publication refuse `ESTALE` before any export changes. Partial export
publication then reverses, and all three requests remain waiting. A fresh
scan and corrected publication release the new graph, which executes the
three conserved operations.

One accepted operation per trial also parks after its first source call in
the new graph. A second claim refuses while it executes. In seven later
trials, a completion token saved from the record's previous use refuses while
that current operation is claimed, preserving its payload, owner and state.
Release permits the second source call and current-token completion.
Duplicate delivery refuses without another source call. Twenty-one old
completion controls also refuse while records are still waiting. The
previous eight export rollback/removal/reactivation cycles still pass; no
pre-switch source or operation snapshot is restored.

Raw evidence is `results/rt-busybox-arrivals-20261012-01/` and `-02/`, with
`02` the passing run. Sources, compiler records, preprocessed declarations,
IR, objects, commands, serial output, verifier logs and complete guest tables
are retained compressed. The seven-stage LLVM 18.1.3 pipeline compiles the
runtime and entries to eBPF; the C++ libbpf controller only loads and drives
the test. Native runtime and original-source objects run in a separate guest.
Both guests use KVM, four CPUs, 1 GiB and the in-place Linux 7.1.8 L1 image
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
No kernel, native-set registration, KOperation, verifier rule or budget changes;
no whole-image batch runs. The complete worker/manager loads process
30,278/4,701 instructions under the unchanged one-million limit.

[Results](vm-arrivals-results.csv), [source states](vm-arrivals-observations.csv),
[operation records](vm-arrivals-records.csv), [export states](vm-arrivals-exports.csv),
[timings](vm-arrivals-timings.csv) and [attempts](vm-arrivals-attempts.csv)
retain every comparison. Release through export abort, observation and retry
to publication has medians 66,036.5 ns native and 84,862 ns compiled across
eight trials. These intervals include test-run calls and thread joins, and
exclude the later accepted-operation holds/delivery. They are not an isolated
runtime cost or general latency bound. Both accounting provider ELF objects
are byte-identical to the preceding export-ledger run: no source-call lookup,
queue operation or counter is introduced. Ordinary entry overhead is not
separately timed. All seven existing source-import controls repeat successfully.

Attempt `01` completes native execution but returns ENOSPC on compiled load
with an 8,388,607-byte worker log, despite surviving named successes and a
30,337 processed count. It supplies no compiled execution. Attempt `02` uses
32 MiB buffers and retains a complete 25,411,390-byte worker trace. It also
adds the held-operation controls, so this is not an identical-object logging
comparison. Both attempts remain separately accounted.

The actual BusyBox workload traces 6,538 native accounting calls per guest.
The tested `mm_struct` objects remain private: **zero live kernel functions
are replaced**. This tests not-yet-entered scalar requests and eight explicit
task holds, not arbitrary source continuation discovery, sleeping Linux
operations, IRQ/NMI/device frames, code retirement, layout migration or live
BusyBox syscall routing. Both code graphs remain resident. Kernel integration
and the 80% replacement target remain open; WK's saved admission/closure
census and expanded-native-set measurements remain separate.
