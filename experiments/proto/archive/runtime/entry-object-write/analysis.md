# A zero permit count can precede a completed old-object write

The [reference control](../entry-object-reference/README.md) retained a pointer
and the [field control](../../typed-memory/entry-object-fields/README.md) read through it.
This control writes through that owned pointer after the copied state is
published. The earlier [native rollback counter](../rollback-counter-copyback/README.md)
measured merge/rollback histories; this measures successful compiled publication
and the distinction between zero permits and completion of the entire caller.

Raw: `results/proto-entry-object-write-20261011-01/`. Separate native and
compiled four-CPU, 1-GiB KVM boots use QEMU 8.2.2, `-enable-kvm -cpu host`, and
the existing Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 image, GCC 13.3.0 /
GNU ld 2.42, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Clang 18.1.3 compiles C input with `-O2 -g -target bpf -mcpu=v3`; the C++
controller uses libbpf's C API and `-Wall -Wextra -Werror`. This image contains
older project services. The control uses ordinary stock TC allocation,
reference and replacement rules plus a test-only pause. No permission filter,
typed-store extension, verifier budget or JIT semantics are changed here.

A 24-byte BTF object holds identity, counter and reference count. An eight-byte
array slot owns it; a separate 216-byte result map records the observations.
The stock allocation, owning-pointer exchange, reference acquire and drop
services preserve the object contract. CPU 0 reads the gate, acquires an owned
reference and pauses before compare/exchange. It owns no entry permit yet.
Four volatile locals are checked on return. The counter update happens only
after successful permit acquisition, using atomic fetch/add. Its returned
old value and derived post-add count are recorded separately. The loaded JIT
disassembly records `lock xadd` at the counter's eight-byte field offset.
Both helpers receive scalars derived from the post-add count.

CPU 2 closes entry and observes the closed bit with active count zero.
In `permit_count_only` cases the waiting caller is still paused. The manager
obtains its own reference, copies the counter value, publishes a new object,
drops the old slot owner, binds both new helpers and reopens entry. Releasing
the caller now permits its saved compare/exchange: it increments the still-live
old object and runs new/new helpers. A fresh call acquires the replacement.
In `join_caller_first` controls the manager releases and joins the whole caller
while entry is still open, then closes, copies, publishes and reopens. This
control is deliberately ordered before closure; it is not a general drain
algorithm for callers paused at arbitrary points.

Native uses the same body, Linux reference counts, a spinlock around slot
acquisition/exchange, and native static-call helpers. The compiled boot invokes
the actual JIT through TC `BPF_PROG_TEST_RUN`, repeat one, without a native
fallback. Each snapshot also samples the current slot through a temporary
owned reference. These samples do not count as source counter calls. The
no-publication control executes the same two increments on one object.
The cleaned stage retains the last pre-cleanup sample; cleanup drops the slot
owner without another current-object read.

| Example: waiting adds 7, fresh adds 9 | Waiting post-add count | Helpers in waiting call | Copied value | Published final / fresh post-add count |
|---|---|---|---|---|
| No publication | 107 | Original / original | No replacement | 116 |
| Zero permits, caller still paused | 107 | New / new | 100 | 109 |
| Finish and join caller before copying | 107 | Original / original | 107 | 116 |

Each policy has 16 trials, four each for waiting increments 1, 3, 7 and 19.
All 16 zero-permit cases per guest omit exactly the waiting increment from
published final state and from the fresh fetch/add's returned old value. The
waiting fetch/add's returned old value itself matches the unchanged history.
All 16 finish-first cases preserve both fetch/add results and final state. Waiting
object identity is always zero; fresh identity is one after publication and
zero without it. Full native/compiled cases and all seven stages match:
96 case rows and 672 stage rows across the two boots. Each guest completes
96 calls / 192 helper calls. All 64 compiled helper links attach and close.
Controller, local, object, timeout and recursion-miss errors are zero; neither
primary kernel log contains a warning, BUG, Oops or lockup.

The base and 64 helper candidates admit at the unchanged 1,000,000 work limit.
The base has 374 loaded BPF instructions / 1,762 JIT bytes / four functions;
verification processes 437 instructions with 32 total/peak states. Every
helper has 16 / 96 / one, with 14 processed instructions and zero total/peak
states. All candidates are bound and executed. The first host build and both
boots pass; `attempts.csv` has two completed guest rows and no failed attempt.

Atomicity and ownership make these two object histories well defined; they
do not make copying an earlier value preserve a later write to another
object. A permit count excludes the reference-acquisition prelude. This is
the existing [entry-drain gap](../../../../../archive/lessons/px1-entry-gate-existing-sleepers.md)
with a measured write consequence. The result adds no product gate, epoch
check or migration rule. Native and stock TC RCU scopes remain, and no
lifetime probes are installed. Physical reuse, escaped references after a
call returns, arbitrary acquisition races, sleeping/NMI calls, general
migration and zero-cost compiled runtime switching are not established.

The runner imports the committed field-control orchestration while building
this directory's actual sources; that library is snapshotted in raw output.
Compressed source, commands, objects, LLVM IR, native and loaded-JIT
disassembly, translated/JIT bytes, verifier logs and full guest output remain.
Only disposable build/guest trees are removed after analysis and CSVs are
pushed. Canonical IR, BTF and images are read in place, never copied.
