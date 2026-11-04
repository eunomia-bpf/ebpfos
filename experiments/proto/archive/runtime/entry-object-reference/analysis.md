# A retained object stays alive after its owning slot changes

The [scalar ordering control](../entry-state-order/README.md) kept all state
resident. This experiment retains an actual owned pointer across slot removal,
then reads its payload after acquiring the permit. It distinguishes object
lifetime from choosing current state.

Primary raw: `results/proto-entry-object-reference-20261011-08/`. Native and
compiled run in separate four-CPU, 1-GiB KVM boots with QEMU 8.2.2,
`-enable-kvm -cpu host`. The existing image is Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42; its SHA-256 is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Clang 18.1.3 compiles the C fixture at `-O2 -g -target bpf -mcpu=v3`; the C++
controller uses libbpf's C API. This image contains older project services,
including a tracing-hook filter that rejects unrelated stock kfuncs. The
successful route uses the separate stock traffic-control hook, its test-run
entry and ordinary stock allocation/reference/replacement rules. No component
permission flag, verifier extension, budget, image or kernel change was added.

A 200-byte result map accompanies an eight-byte owning-pointer array slot.
The pointed-to object has two 64-bit fields (identity and payload) and stock
`bpf_refcount`, for a 24-byte BTF type. `bpf_obj_new_impl` creates it,
`bpf_kptr_xchg` transfers ownership into or out of the slot,
`bpf_refcount_acquire_impl` obtains another reference and `bpf_obj_drop_impl`
releases it. The caller checks acquisition failure. No pointer is stored in
an untyped field or reconstructed from a scalar.

CPU 0 reads the gate and pauses before permit compare/exchange. The early
fixture owns a reference by then; the late fixture has not looked up the
object yet. CPU 2 either leaves bindings/state unchanged or closes the gate,
observes zero permits, publishes a new object, drops the removed slot owner,
attaches both new helpers and reopens entry. Stock TC test-run carries the
seed in `__sk_buff.cb`, operation in `mark` and pause choice in `priority`.
It invokes the actual loaded JIT once per request. Both fixtures stay loaded
through the measurement. The native boot uses the same body, a spinlock around
slot lookup/exchange, Linux reference counting and separately selected static
calls; it supplies no BPF execution fallback.

After successful permit acquisition, the caller reads the retained object's
payload and combines it with each helper's seed. The helpers record their
versions separately. Both objects have one identical BTF layout and immutable
payloads in this experiment. Their identities and payloads differ; new helper
bindings do not modify the object held by an earlier caller.

| Publication cases, 16 per order per guest | Acquire before permit | Acquire after permit |
|---|---|---|
| References at removed owner's drop | 2 | 1 |
| Old object final release before caller release | 0 | 16 |
| Object read after permit | Old | New |
| Helper bindings used | New / new | New / new |
| Old object final release after caller release | 16 | 0 |

In early cases, dropping the owner leaves the caller's reference. It survives
the pause, permits and helper calls; the payload read is still old. Dropping
the caller's last reference then reaches the allocator. In late cases the
owner is the only old reference; its removal reaches final release while the
caller is paused, and the later acquisition selects the new slot object.
Thirty-two unchanged controls and all 64 fresh calls use current objects.
Each guest completes 128 bodies / 256 helper calls. All 128 full case rows,
704 state-stage rows and 704 lifetime rows match between guests. Each guest
observes 64 old and 32 new final releases. All 64 publication links attach and
close successfully; the other 64 candidate objects are admitted but never
attached or executed. Native attachment columns are blank.

The observer probes the called stock acquire/drop wrappers and
`bpf_mem_free_rcu`, recording counts before drop and entry to the allocator's
free queue. Native counters record its acquire/drop/final-release transitions.
Those logical transitions match; native uses `kfree`, while BPF queues freeing
under RCU. Physical reuse, RCU callback completion and slab reclamation were
not observed. The stock test entry's RCU scope also remains, so this does not
isolate reference counting from every other lifetime protection. Final probe
misses, timeouts, local, object, gate, count and controller errors are zero;
both loaded bases report zero recursion misses. Neither primary kernel log
reports a warning, BUG, Oops or lockup. The diagnostic pause is bounded at 60
seconds; it is not a production wait or termination proof.

Admission is two base objects (one fixed acquisition order each), plus 128
fresh helper candidates: 130 successful loads at the unchanged 1,000,000 work
limit. The early base loads 339 BPF instructions / 1,636 JIT bytes / four
functions and processes 374 with 26 total/peak states. The late base loads
331 / 1,591 / four and processes 389 with 27 total/peak states. Every candidate
loads 16 / 87 / one and processes 14 with zero total/peak states. A separate
nine-instruction object omits release/transfer: it rejects with `-EINVAL`,
`Unreleased reference`, after eight processed instructions; it never executes.
The combined body selecting acquisition order at run time remains rejected
at `R8 invalid mem access 'scalar'`. Independently fixed fixture paths answer
the lifetime question; they are not a compiler repair for that rejection.

All preparation evidence is retained and counted in `attempts.csv`:

| Raw directory | What was measured |
|---|---|
| `results/proto-entry-object-reference-20261011-01/` | Host module build stops on four misleading-indentation warnings; no guest. |
| `results/proto-entry-object-reference-20261011-02/` | Native passes; compiled rejects calls under the image's tracing filter and the C++ map's local linkage. |
| `results/proto-entry-object-reference-20261011-03/` | Native passes; typed tracepoint still hits that filter. The field annotation is absent from emitted BTF; the admission-only negative also has invalid BTF. |
| `results/proto-entry-object-reference-20261011-04/` | Native first publication hits the ten-second pause timeout: 127 completed calls, one correct closed-gate rejection. Compiled boot not started. Initial host tag check disproves the assumption that C++ cannot emit this tag. |
| `results/proto-entry-object-reference-20261011-05/` | Native first publication similarly hits the extended 60-second timeout. TC calls are available, but BTF load returns `-ENOENT` from a private/module type-name collision; the subsequently untyped slot fails ownership checking. |
| `results/proto-entry-object-reference-20261011-06/` | Distinct native type name and disabled probe optimization restore the native run. The combined BPF body rejects its pointer join; the unreleased-reference negative now rejects for ownership. |
| `results/proto-entry-object-reference-20261011-07/` | Both fixed-order fixtures and native pass all functional cases, but the internal drop-function probe records zero drops because that body was inlined into its caller; the first extraction stops on missing observations. |
| `results/proto-entry-object-reference-20261011-08/` | Probing the called drop wrapper supplies the missing counts; complete separate-guest comparison and extraction pass. |

The timeout mechanism is inferred from source: the probe optimizer holds the
instruction-patching mutex while waiting for tasks to become quiescent; the
manager's static-call patch needs that mutex while the waiting task is paused.
No blocked-stack trace was captured. Disabling optimization through the stock
guest sysctl before probe registration avoids the timeouts in the final
controls. This changes the observer, not verifier/JIT semantics or budgets.
The internal-drop disassembly confirms the observer boundary error in run 07.

Four host annotation controls compile identical declarations as C and C++.
Putting `btf_type_tag("kptr")` before `*` emits one tag in both; putting it
after the field declarator emits none in both. The C++ before-pointer form
warns that the attribute is ignored yet retains its BTF tag. Compiler warnings
alone therefore cannot establish the pointer contract. `tags.csv`, source,
compiler diagnostics, objects and actual BTF dumps retain that distinction.

This measures one local, reference-counted object protocol. It establishes
neither current-state consistency from lifetime, actual layout migration,
general acquisition races, sleeping/NMI entry, code retirement nor an entirely
compiled, zero-cost runtime. The [state-read lesson](../../../../../archive/lessons/state-read-before-permit.md)
now includes the pointer control. New setup lessons record
[type-name collision](../../../../../archive/lessons/local-kptr-name-collision.md),
[tag placement](../../../../../archive/lessons/pointer-tag-placement.md) and
[probe optimization](../../../../../archive/lessons/kprobe-optimizer-publication-wait.md).

Compressed sources, commands, objects, LLVM IR/disassembly, loaded translated
and JIT bytes, verifier logs and guest output remain in the named directories.
Only their disposable build/guest trees may be removed after this report and
its CSVs are pushed. `extract.py --history DIR...` also extracts earlier attempt
counts; raw failed cases and missing probe observations remain unchanged.
