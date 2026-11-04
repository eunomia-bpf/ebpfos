# An owned object can yield fields from two different states

The [reference control](../../runtime/entry-object-reference/README.md) measured lifetime
and object selection with immutable payloads. This experiment changes the
removed object's fields while the waiting caller owns another reference.
It asks about read consistency, not reference acquisition or reclamation.
The [native rollback control](../../runtime/rollback-published-reference/README.md)
already measured writes through escaped references after rollback; it did not
measure two field reads around an update in admitted compiled code.

Primary raw is `results/proto-entry-object-fields-20261011-02/`. Native and
compiled run in separate four-CPU, 1-GiB KVM boots, QEMU 8.2.2 with
`-enable-kvm -cpu host`. The existing image is Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Clang 18.1.3 emits the C input at `-O2 -g -target bpf -mcpu=v3`; the C++
controller builds with `-Wall -Wextra -Werror` and libbpf's C API.
The image contains older project services; this control uses the ordinary TC
allocation, reference and replacement rules plus a test-only pause service.

The BTF object is 32 bytes: identity, left, right, and stock reference count.
An eight-byte array slot owns it; a separate 216-byte map records results.
The stock allocation, pointer exchange, reference acquire and drop services
carry ownership. CPU 0 always acquires before the permit. The one compiled
body selects its field-read order at run time. Volatile single-width reads
(native `READ_ONCE`) keep the intended reads on their respective sides of the
pause. Four volatile caller locals are checked after it.

CPU 2 closes entry with zero permits, allocates and publishes a new pair,
and obtains the removed owning pointer from the exchange. In update cases,
it writes both fields through that still-owned pointer before dropping it.
Both fields finish changing before the waiting caller is released. The
manager records the removed object's fields before and after its writes.
It attaches both new helpers, reopens entry, then releases the caller with
a release/acquire handshake. Native uses a spinlock for slot acquisition and
exchange, reference counts, and Linux static-call bindings. The compiled boot
executes the actual stock JIT through TC `BPF_PROG_TEST_RUN`, repeat one, with
the same body and no native fallback. Helpers encode their version and the
separately supplied field value. A fresh call follows each waiting call.

| Waiting result, 16 per row per guest | Left | Right | Object | Pair relation |
|---|---|---|---|---|
| No update, reads across pause | Original | Original | Old | Holds |
| No update, reads after pause | Original | Original | Old | Holds |
| Update, reads across pause | Original | Updated | Old | Fails |
| Update, reads after pause | Updated | Updated | Old | Holds |

Original left is `0x13579bdf`, updated left `0x3579bdf1`, replacement left
`0x2468ace0`; every complete pair's right equals left XOR `0x55aa55aa`.
All waiting calls use new/new helpers and object identity zero. All 64 fresh
calls per guest use identity one and the replacement pair. Every full case
and all seven stages per trial match: 128 case rows and 896 stage rows across
both boots. Each guest completes 128 calls / 256 helper calls. All 128 compiled
helper links attach and close successfully. Controller, local, object,
timeout and base recursion-miss errors are zero. Neither primary kernel log
contains a warning, BUG, Oops or lockup.

All 129 programs admit at the unchanged 1,000,000 work limit. The base has
386 loaded BPF instructions / 1,792 JIT bytes / four functions; verification
processes 546 instructions with 37 total/peak states. The 128 helper objects
each have 16 instructions / 96 JIT bytes / one function, with 14 processed
instructions and zero total/peak states. Unlike the prior acquisition-order
experiment, this body never joins differently acquired owning pointers.
Its admission does not repair that earlier rejection.

`results/proto-entry-object-fields-20261011-01/` records the initial host
preparation failure: the native module builds, but Clang's BPF assembler
rejects global `license` in section `license` as already defined. No guest
runs. Renaming only that symbol preserves the GPL section and leads to the
successful second attempt. The existing [section-name lesson](../../../../../archive/lessons/px2-bpf-license-symbol.md)
records this recurrence; `attempts.csv` keeps its zero execution count.

Owning a reference does not exclude a writer. Permission acquisition does
not refresh an earlier field read. In the forced schedule, reading both
fields after the update obtains a complete updated pair from an obsolete
object, not from the current slot. No reads overlap the manager's stores;
this is not a torn-width or weak-memory measurement. It supplies no general
snapshot protocol, lock or sequence-counter proof, layout migration,
physical reclamation, sleeping/NMI entry, code retirement or complete runtime.
Native and stock TC RCU scopes remain. No lifetime probes are installed.

Compressed source snapshots, build commands, object files, LLVM IR,
disassembly, loaded translated/JIT bytes, verifier logs and complete guest
output remain in the named raw directories. Only disposable build/guest
trees are removed after the analysis and CSVs are pushed. The existing
[state-read lesson](../../../../../archive/lessons/state-read-before-permit.md) retains
this field-pair result beside the scalar and owning-reference controls.
