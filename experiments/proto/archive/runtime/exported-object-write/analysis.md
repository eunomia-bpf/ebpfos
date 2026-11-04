# Completed entry, outstanding reference, later write

The [preceding write experiment](../entry-object-write/README.md) kept a caller
paused before its permit. Here the exporter has fully returned and its thread
has been joined. The earlier [native rollback experiment](../rollback-published-reference/README.md)
already measured escaped references after failed publication and an RCU grace
period. This question adds stock compiled reference transfer across completed
entries and a successful publication's counter-copy consequence.

Raw: `results/proto-exported-object-write-20261011-01/`. Separate native and
compiled four-CPU, 1-GiB KVM boots use QEMU 8.2.2, `-enable-kvm -cpu host`, and
the existing Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 image, GCC 13.3.0 /
GNU ld 2.42, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Clang 18.1.3 compiles C with `-O2 -g -target bpf -mcpu=v3`; the static C++
controller uses libbpf's C API with `-Wall -Wextra -Werror`. The image contains
older project services. This experiment uses ordinary stock TC allocation,
reference, owning-pointer exchange and helper replacement rules. No filter,
typed-store extension, verifier budget or JIT semantics are changed.

An array map's 16-byte value has two typed owning pointers, `current` and
`exported`. Their 24-byte object contains identity, counter and reference count.
A separate 232-byte result map records observations. CPU 0 enters under the
permit, acquires the current reference and transfers ownership into `exported`
with `bpf_kptr_xchg`. It releases its permit and returns. The controller joins
that thread before every subsequent phase. No source invocation is still
active during copying. The later consumer exchanges `exported` with NULL,
receives ownership, atomically increments that object, calls both scalar
helpers and drops its reference. A fresh entry acquires `current` and performs
the second increment. The static `write_reference` function is checked with
its callers' actual owning-reference contexts. Loaded JIT disassembly records
`lock xadd %r13,0x8(%rbx)`; the fetch/add's returned old value and its derived
post-add count are distinct recorded fields. Every entry and helper returns 0.

In `join_exporter_only`, CPU 2 closes entry and observes active count zero,
copies current counter 100 into a new object, replaces the current slot and
drops its previous owner. It binds both new helpers and reopens entry. The
second owning slot still retains the old object. A later consumer writes it
through a newly acquired permit and executes new/new helpers. Current state
remains 100 until the fresh increment. The consumer's reference is obtained
from the export slot, not from an active exporter or a reference-acquisition
prelude. In `consume_before_copy`, the consumer finishes while entry remains
open, then the manager closes, copies and publishes. The no-publication
control executes the same export, consumption and fresh increment on one object.

Native runs the same body with Linux reference counts, a spinlock around owning
slot acquisition/exchange and native static calls. Each invocation's RCU and
preemption scopes end on return. The compiled boot executes actual stock JIT
code through TC `BPF_PROG_TEST_RUN`, repeat one; it installs no native test
module, test kfunc or fallback. Neither path retains a continuous RCU scope
across the export and consumption. Ownership carries the reference instead.
Snapshots temporarily acquire references to the slots. Manager and snapshot
invocations are outside the reported source-entry count. The cleaned stage
retains the last pre-cleanup sample; cleanup drops both slot owners.

| Example: consumer adds 7, fresh entry adds 9 | Consumer post-add count | Consumer helpers | Copied value | Published final / fresh post-add count |
|---|---|---|---|---|
| No publication | 107 | Original / original | No replacement | 116 |
| Join exporter, publish, then consume | 107 | New / new | 100 | 109 |
| Consume before copying | 107 | Original / original | 107 | 116 |

Each policy has 16 trials, four each for increments 1, 3, 7 and 19. All 16
join-only cases per guest omit exactly the consumer increment from published
final state and the fresh fetch/add's returned old value, compared with the
actual no-publication history. The consumer's fetch/add result itself matches
that history. All 16 consume-first controls preserve both results and final
state. Consumer object identity is always zero; fresh identity is one after
publication and zero without it. Native and compiled cases and every recorded
field at all seven phases match: 96 case rows and 672 stage rows across two
boots. Each guest completes 144 source entries, including 48 exports and 48
consumptions, with 96 counter writes / 192 helper calls. All 64 compiled helper
links attach and close successfully. Controller, object, entry and recursion
errors are zero; neither kernel log contains a warning, BUG, Oops or lockup.

The base and 64 helper candidates admit at the unchanged 1,000,000 work limit.
The base has 457 loaded BPF instructions / 2,167 JIT bytes / five functions;
verification processes 459 instructions with 40 total/peak states. Every
helper has 16 / 96 / one, with 14 processed instructions and zero states.
All candidates are bound and executed. The first host build and both boots
pass; `attempts.csv` contains two completed guest rows and no failed attempt.

This extends the existing [escaped-reference lesson](../../../../../archive/lessons/px1-rollback-published-reference.md)
to compiled successful publication. Waiting for the known consumer before
copying works for this ordered control; joining only its producer does not.
No product gate or migration algorithm is added. General alias enumeration,
revocation, physical destruction/reuse, sleeping/NMI calls and concurrent
migration remain unmeasured. Compressed source snapshots, commands, objects,
IR, BTF, native and loaded-JIT disassembly, verifier logs and guest outputs
remain in raw. Disposable build/guest trees are removed only after the
analysis and CSVs are pushed. Canonical IR, BTF and images are read in place.
