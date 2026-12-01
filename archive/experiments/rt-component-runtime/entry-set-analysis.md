# Loading and retiring every component entry

The compiled runtime now retains every program of a component before publishing
its entry binding. A failed second entry leaves the first loaded descriptor
owned for rollback and leaves the old component callable. Separate native and
eBPF KVM runs match **26 successful entry loads/closes, eight rejected second
entries, nine publications and 288 original Linux source calls**. Both entries
use the same complete private accounting object. Live BusyBox replacement stays
zero; this extends independent component loading and whole-call retirement.

## Component and runtime change

The selected Linux export remains `vm_stat_account`, previously chosen from
WK's admitted BusyBox paths because it owns mapping-accounting fields and has
real exec/mmap/brk/unmap callers. Those callers' complete compiled closure and
live entry binding are still open. This test gives its component two task
entries in **one ELF object**, each calling the original export as a direct BPF
subprogram. The original Linux body, BTF prototype, full 1,216-byte `mm_struct`
layout and field writes are unchanged. This is an explicitly supplied entry
list, rather than an automatically discovered Linux operations table.

Product C [entry_set.c](../../runtime/link/compiled/entry_set.c) extends the existing
loader, typed linker and execution inventory. Begin reserves one version handle
and the complete entry count. Each successful stock `BPF_PROG_LOAD` retains its
own program reference, version handle and ordinal. Failure stops preparation;
finish and publication refuse that candidate. An incomplete set also refuses.
The count has no product maximum; this fixture supplies two members and refuses
oversized transport buffers rather than truncating code.

Publication requires the complete ready set, matching typed selection and the
existing complete fresh drain under its entry writer. The source export's
symbol, BTF callable type and layout version are checked by the project's C++
import/ELF preparation and existing compiled link scan. Both prepared roots have
that same source dependency. The set, rather than either member's reusable
descriptor number, is the published version. The cold owner moves the complete
published set and members into stable active storage without changing handles.
Preparation, inventories and ownership remain serialized; this is not a
general composition or object-discovery proof.

Retirement first checks a fresh zero scan of the published set. A current set
must be closed and drained; a detached old set can retire while a new entry is
pending. Once unreachable, members close in reverse load order. A failed close
retains its member and ordinal for retry; that error path is not injected here.
The final clear refuses until every descriptor has closed. Saved version and
member ownership prevent a delayed close from affecting a reused numeric FD.
Source registrations must still use their existing effect journals and be
removed before retirement. This pure Linux helper performs none; the new test
adds no source callback, timer or work registration.

## KVM schedule and results

Raw [results/rt-entry-set-20261013-06](../../results/rt-entry-set-20261013-06/)
contains compressed sources, compiler record, IR, objects, commands, verifier
logs, consoles and complete data. Four-vCPU/1 GiB KVM boots run separately using
the fixture-free Linux 7.1.8 L1 image, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
LLVM 18.1.3 uses the retained project compiler pipeline. The native guest runs
the same runtime C through native syscall adapters and original Linux C as its
oracle; it loads candidate BPF programs for admission but does not execute their
source bodies. The compiled guest runs both runtime and source in stock-admitted
BPF. Bootstrap C++ only prepares ELF/BTF/maps and observes execution. No kernel,
verifier, native-set or KOperation change, and no whole-image batch, is involved.

Initially both entries load and publish. Each of eight replacements alternates
which actual old syscall is held between two source calls. The first source
call updates live accounting; the second retains that completed work. A
candidate's first entry loads, but its second submits diagnostic opcode `ff`
and receives the real stock `unknown opcode ff` rejection. Partial and failed
candidates cannot publish. Rollback closes the first descriptor and all owned
bytes remain equal to the held post-update state. A fresh two-entry candidate
then loads, but publication and current retirement refuse while the actual old
syscall remains in flight. The controller checks it has not returned before
releasing the diagnostic hold; finite exhaustion is a failure.

After that syscall returns and its execution record leaves, publication binds
both new entries to one version. A new pending entry invalidates the earlier
zero scan. Fresh inspection then retires both old descriptors without blocking
that new-version entry. It subsequently executes through the replacement.
BusyBox mount/copy/compare workloads supply 128 ordinary scalar requests,
alternating both entries. All 144 enclosing calls retain whole-call version
markers and execute 288 original source calls. Forty-two full object
observations and 34 complete set/inventory observations match byte for byte.
The independently derived final counters are total 654, exec 268, stack 17 and
data 317. All 88 controlled refusals match, including eight actual failed-entry
FD reuses and saved-handle refusal. Final removal unbinds the component and
closes both entries. Closing descriptors does not establish physical JIT or
storage reclamation latency.

Both versions' two roots admit at 349/352 submitted slots, 367/370 final slots,
1,586/1,597 JIT bytes and three functions. The stock verifier's existing
`bpf_loop` optimization expands the diagnostic hold call by 18 slots.
The runtime manager processes 2,477 instructions with the unchanged 1,000,000
limit. Every successful entry has a separate complete log; both guests retain
all eight genuine rejection logs. Native Linux tracing observes 9,461/9,765
`vm_stat_account` calls, including 9,398/9,698 BusyBox calls, with no recorded
loss. Those native workload calls are distinct from the private compiled
component exercise and confer no live replacement share.

## Costs and preceding regression

| Measurement | Separate native median | Compiled median |
|---|---:|---:|
| Failed partial preparation and rollback | 4.521 ms | 4.502 ms |
| Complete two-entry preparation | 6.393 ms | 6.239 ms |
| Publication command | 0.765 us | 3.611 us |
| Closed entry through publication | 140.953 us | 193.837 us |
| Old-set retirement and two closes | 33.088 us | 45.314 us |
| Ordinary boundary plus source invocation | 3.261 us | 24.369 us |

Preparation includes bootstrap ELF/BTF/map work, actual loads and refusal
controls. Closed-entry time includes held-entry refusal, release/join and
inspection; retirement includes observations and bootstrap close. Ordinary
measurements include entry reservation, transition and completion commands,
test-run/map transport and both source calls. They are not the cost of a bare
cross-component call. Ordinary Linux bodies contain no switching lookup,
counter or copy. This fixture makes no zero-overhead or causal speed claim;
other workstreams run on the shared host.

[results/rt-entry-set-data-regression-20261013-01](../../results/rt-entry-set-data-regression-20261013-01/)
passes the preceding accepted-input/data-lifetime differential: 145 completed
inputs, 338 source calls, 17 loads and 16 publications, with zero failures.
All twelve complete state/verdict streams also match the previous pushed
`rt-data-arrivals-20261013-03`. The optional hold pacing is enabled only by the
new two-entry fixture, leaving the preceding program bodies unchanged.

## Retained counterexamples and limits

Five earlier attempts are preserved under `results/rt-entry-set-20261013-01`
through `05`; none ran a compiled guest. `01` failed the host C++ build because
global variable names hid struct names. `02` asked the existing close operation
to close an empty open binding; bootstrap now starts closed before initial
publication. `03` completed the native schedule but a diagnostic incorrectly
required submitted and final kernel instruction counts to match, producing 26
false failures. Counts are now reported separately; no product admission check
or verifier rule was relaxed. Its per-trial valid-load log names also collided;
the final run gives each successful load its own log.

`04` reached the native schedule but one finite test hold expired during a
long preparation delay; its source returned ETIMEDOUT and four consequential
checks failed. Test-only pacing now performs 128 bounded atomic reads between
stop checks, retains the same finite outer bound, and checks actual syscall
presence before release. This does not cap or change Linux work. `05` then
returned ENOSPC because the resulting verbose trace exhausted the 64 KiB
userspace log buffer; a 4 MiB buffer retains complete logs without changing any
verifier budget. Failed producer exit 143 records cleanup rather than success.

The complete component-entry list, caller/frame population, object lifetime and
typed source call sites are supplied here. Automatic discovery, all execution
contexts, independently patched calls between loaded components, general
multi-component effect/layout publication and runtime/verifier/JIT handover
remain open. The source algorithm is real and unchanged; live BusyBox entry
closure/binding is still absent. This bounded differential is not a proof of
the frozen switching obligation list.

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/run_load.py --data-arrivals --out results/REGRESSION
python3 archive/experiments/rt-component-runtime/extract_entry_set.py \
  --run results/NEW-RUN --regression results/REGRESSION
```

The adjacent `entry-set-*.csv` files retain cases, full state, version/holder
states, actual program IDs and submitted/final shapes, all entry admission and
failure references, timings, context, trace counts, regressions and diagnostics.
Each is below 1 MB. Raw outputs are compressed and retained; canonical IR,
BTF and images are read in place.
