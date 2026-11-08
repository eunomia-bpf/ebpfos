# Private replies for the independent runtime owners

The independent management and parking owners now return each command's result
in that invocation's request context. The previous shared result word could be
overwritten after a successful reservation released its writer. Separate
native/eBPF KVM demonstrates sixteen lost tickets with that old channel and
sixteen correct private replies with the repaired C entry. The source ownership,
writer, linking, publication and retirement algorithms are unchanged.

## The counterexample and repair

Each owner runs eight two-caller interleavings. Caller A reserves execution
slot 1 and pauses after publishing its reply, with the inventory writer already
released. Caller B enters the same occupied slot and receives `EBUSY`. A then
returns. With the previous channel, A reads B's error from the shared word
instead of its own positive ticket. Its pending reservation remains live and
blocks drain. Atomicity of the reservation does not identify the later reply.

The corrected `rt_runtime_manager` writes `request->response`; both owner
adapters read that private field. A receives its original ticket and releases
its unexecuted prelude with that ticket. B still receives `EBUSY`. Private
contexts are distinct for the two actual syscalls; there is no reply lookup,
extra publication condition or kernel change. The request grows from 24 to
32 bytes and its entry argument becomes writable. Both callers and the checked
entry are rebuilt against that interface. The shared owner-state layout stays
unchanged; its old result slot is unused by the ordinary path. This is not an
owned-state layout migration or replacement of the owner implementation itself.

The diagnostic `--legacy-owner-replies` restores the former shared reply in
the same current request interface. After observing the lost ticket it uses
the known test record to clean up that unexecuted prelude; no source call has
run for it. That observed-ticket cleanup is confined to the counterexample.
It lets the remaining workflow finish but does not establish that the old
channel can recover its caller's reservation. The fixed caller needs only its
own returned ticket. Neither mode cancels an accepted Linux source operation.

## Actual KVM execution

| Raw root under `results/` | Separate native/eBPF outcome per guest |
|---|---|
| `rt-owner-replies-legacy-20261013-01` | 16 overwritten tickets, 16 pending drain refusals; expected diagnostic and explicit observed-ticket cleanup |
| `rt-owner-replies-20261013-01` | 16 correct tickets, zero lost replies; cleanup uses each caller's returned ticket |
| `rt-owner-replies-regression-20261013-01` | Reply pause absent; preceding parking replacement remains unchanged |

All first builds and six guests complete. Each guest accepts/completes 153
source operations through 354 original Linux calls, including 128
BusyBox-generated requests. Source programs load/close 17 times with 16
publications; both management and parking load/close/publish nine times.
Eight held replacements of each still preserve accepted input and full owned
state through descriptor rotation and registration rollback. Final accounting
is 226/13/17/144. Full source state is unchanged during every reply interleaving.

The image is read in place from
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`,
SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The four-CPU guest reports Linux 7.1.8 #6 SMP PREEMPT and Clang/LLD 18.1.3.
The retained compiler and seven lowering stages are unchanged; both original
Linux provider objects are byte-identical. Canonical IR, BTF and image are
not copied. No whole-image batch, new KOperation, verifier change or native
runtime bridge is introduced. Native source and policy run in their separate
oracle guest.

The test-only reply pause uses the existing bounded `bpf_loop` pattern in an
owner-local control map. It is absent from ordinary builds. C++ prepares
objects, submits distinct contexts, arranges the interleaving and observes
state; C compiled through the project's pipeline owns every reservation and
reply. Python only orchestrates builds, guests and extraction.

## Evidence and timings

[Extractor](extract_owner_replies.py) passes 148 comparisons: 88 fresh complete
native/eBPF streams, 28 preceding parking streams, 28 fixed/legacy state streams
after the explicit diagnostic cleanup, and four unchanged executable-section
controls. It checks eighty fixed and eighty counterexample states, all tickets,
both dispositions, pending holder preservation, full input/object bytes and
source-call multiplicity. Those matching post-cleanup histories do not conceal
the sixteen incorrect legacy replies, recorded individually and in the verdict.
The fresh regression retains identical executable sections for both management
objects and both parking versions. The owner entry itself changes as intended.

| Verifier work per owner | Processed instructions |
|---|---:|
| Private reply with diagnostic pause | 2,887 |
| Shared reply with diagnostic pause | 2,973 |
| Private reply, ordinary build | 1,391 |
| Preceding shared-reply ordinary build | 1,404 |

Management and parking remain 11,074/1,663, original source roots 371/359.
Every actual load retains the 1,000,000-instruction limit. Changed verifier
work is not an execution-speed result.

| Fixed run median, us | Native | Compiled |
|---|---:|---:|
| Management publication | 24.565 | 7.341 |
| Parking publication | 23.705 | 7.690 |
| Deliberately held reply trial and observations | 1,478.050 | 1,619.071 |
| Whole ordinary entry | 107.365 | 209.860 |

These timings include the test-run boundary, controller transport and, for
reply trials, the deliberate pause and state observations. Shared-host
scheduling and three independent runs prevent a causal performance comparison.
Ordinary source calls remain directly bound; their unchanged provider bytes
and whole-entry timings do not isolate source-call overhead.

Eighteen adjacent `owner-replies-*.csv` extracts retain all outcomes,
counterexample states, source/input histories, contracts, actual metadata,
verifier work and timings. Each is below 1 MB. Raw output and selected build
artifacts remain compressed. The existing
[return-channel lesson](../../lessons/freplace-return-context.md) records
this recurrence; no new rule or catalog entry is added.

This tests two supplied inventories and private invocation contexts. It does
not establish arbitrary real caller/alias/producer closure, owner-code
replacement, IRQ/NMI/device participation or an all-eBPF boot. Live BusyBox
entry replacement remains zero. The earlier allocator layout migration and
rollback remain recorded; no fresh layout-change guest is claimed here.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --legacy-owner-replies --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-SHARED-OWNER-REPLY
python3 archive/experiments/rt-component-runtime/run_load.py --owner-replies --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-PRIVATE-OWNER-REPLY
python3 archive/experiments/rt-component-runtime/run_load.py --parking-handover --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-REPLY-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_owner_replies.py --run results/RT-PRIVATE-OWNER-REPLY --legacy results/RT-SHARED-OWNER-REPLY --regression results/RT-OWNER-REPLY-REGRESSION
```
