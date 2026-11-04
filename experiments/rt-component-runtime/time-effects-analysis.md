# Time-component entry registrations, rollback and removal

Compiled C now publishes and removes two registrations for the selected Linux
`set_normalized_timespec64` component. Separate native/eBPF KVM runs match
152 original Linux calls, eight failed-publication rollbacks, nine refused
inverses and nine program loads, publications and closes per guest. Both entry
slots execute retained programs. Six passing guests and 51 comparisons retain
the preceding time-component behavior. One additional native guest exposes an
incorrect diagnostic expectation, corrected without changing runtime policy.
Time-record layout migration and live BusyBox replacement remain open.

## Component and compiled policy

The [preceding time step](time-component-analysis.md) selected WK function 6180:
the exported original Linux normalizer has complete admitted dependencies,
writes the two fields of a pointer-free 16-byte `timespec64`, and appears on
BusyBox paths. It performs no source callback, timer, work or operations-table
registration. This step applies the runtime's entry registration ledger; it
does not establish discovery or reversal of Linux registration idioms.

[run_time.py](run_time.py) adds `--effects`, compiling the existing
`effects.c`, `execution_effects.c`, `program_effects.c` and `registered_entry.c`
with the C manager's existing `RT_OWNER_EFFECTS` configuration. The entire
manager closure is lowered through the retained project LLVM passes and
admitted as eBPF. The same C policy runs natively in the separate oracle guest.
C++ prepares ELF, BTF, maps and test inputs, and observes results. Python
orchestrates and extracts reports. No new KOperation, native-set declaration,
kernel service, verifier rule or whole-image batch is involved.

Selection checks the actual symbol, callable BTF prototype and owned layouts,
then records both entry cells and their inverses with the candidate program.
Publication applies and commits them under the same writer that closes entries
and accounts for active calls. Entry reservation reads its registered target
only at this boundary; the Linux source call remains direct. The two provider
and two complete component executable sections and both BTF contracts are
unchanged from the preceding time run. Old retirement removes only its owned
registrations, preserving the superseding cells. Current removal clears its
registrations before closing the descriptor. Completed predecessor bindings
are not resurrected.

## Execution and failures

[time_control.cpp](time_control.cpp) exercises eight alternating replacements:

1. Sixteen ordinary requests use both entry slots. The existing held old call
   runs on CPU `trial % 4`; preparation loads the other version while it is
   actually in flight. Closure refuses new entry, publication and retirement.
2. Actual return and completed state precede a fresh drain. A diagnostic
   mismatch in the old ledger's second inverse causes `REMOVE` to return
   `ESTALE`. The complete control prefix remains unchanged except for the
   writer's generation advancing by two; both cells, the actual descriptor
   and the entire owned record remain retained.
3. The test restores only the injected inverse word. Compiled C reopens the
   old entries; duplicate reopen refuses `EALREADY`. An actual call through
   slot 1 uses the completed old values and preserves them. A fresh close and
   drain follow. This is restoration of a diagnostic input, not a general
   journal-repair mechanism or restoration of a pre-call state snapshot.
4. A mismatch in the candidate's second predecessor cell makes publication
   fail after its first registration has applied. Compiled C reverses that
   first change: record 0 is reversed, record 1 stays pending, applied count
   is zero, and the actual registry is byte-identical to its predecessor.
   Old binding and completed state remain retained, with admission closed.
   Another entry correctly refuses. Typed selection rebuilds the ledger and
   publication requires a fresh drain before retry.
5. Successful publication opens both new registrations together. New-version
   work completes before old close. Actual old descriptor closure is checked
   with `F_GETFD` returning `EBADF`; both new cells and completed state survive.

Final removal repeats the inverse mismatch for the ninth refusal, then retries
with a fresh drain. Both program references and all registry cells become
empty, both ledgers become removed, and final state remains seconds **-4**,
nanoseconds **999999999**. Each passing effect guest has 128 ordinary calls,
eight held calls, eight reopened old calls and eight new calls: **152** total,
76 in each source version, with **74** expected refusals and zero failures.
The final entry history has 304 records: executing and returned for 72 slot-0
and 80 slot-1 calls, all with distinct reservation tickets. Executing slots
retain the selected version; completed slots have zero holders and code version.

Raw roots, all with compressed commands, input snapshots, compiler record,
objects, actual verifier logs, consoles and complete observations:

- [rt-time-effects-20261013-01](../../results/rt-time-effects-20261013-01/):
  first passing native/eBPF pair.
- [rt-time-effects-20261013-02](../../results/rt-time-effects-20261013-02/):
  observation-enabled native guest returns 12 with 152 diagnostic failures.
  The observer incorrectly expects a completed slot to retain its version,
  whereas `execution_change` deliberately clears it. All 152 source calls and
  the four complete source/owner/hold/effect streams match the first passing
  native guest. The compiled guest was not launched.
- [rt-time-effects-20261013-03](../../results/rt-time-effects-20261013-03/):
  corrected observer requires the cleared slot and independently validates
  the live registration. Native/eBPF pair passes with identical preceding five
  histories; all five runtime/component executable sections are unchanged
  across the observer correction.
- [rt-time-effects-regression-20261013-01](../../results/rt-time-effects-regression-20261013-01/):
  fresh preceding time test without the ledger option. Its four complete
  histories and five executable sections match the retained preceding run,
  with 144 source calls and zero failures in both guests.

The failed expanded work is archived and all **124** file contents verified
against the archive. Its expanded duplicate is removed only after this analysis
and CSV extracts are pushed. Compressed evidence remains retained. The existing
[synthetic-entry lesson](../../archive/lessons/synthetic-entry-memory.md) records
the incorrect observation and its correction.

## Admission, timing and extracted evidence

All guests use four-vCPU/1 GiB KVM and the existing Linux 7.1.8 L1 image in
place, SHA256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Compiler and image identities are retained in the context/verifier CSVs.
Clang/LLVM 18.1.3 compiles runtime C through the frozen project pipeline.
The compiled source is the same admitted WK unit; its second version uses
ordinary O3 optimization. The native source is the original single function
selected from canonical native IR, including its original loop/empty assembly
constraints. Canonical IR, BTF and the kernel image are read in place.

The component retains **141 instruction slots / three function records** and
**1,572** verifier work. The ledger-enabled manager takes **4,990** verifier
work; the limit stays **1,000,000**. Each guest loads nine distinct program IDs
and reuses one actual owned state map throughout all publications.

Final medians over eight replacements:

| Operation | Native oracle | Compiled runtime |
|---|---:|---:|
| Prepare, load and typed selection | 50.385 ms | 41.213 ms |
| Successful publication | 1.590 us | 6.625 us |
| Detached old retirement | 73.822 us | 86.267 us |
| Ordinary source entry, 128 calls | 0.300 us | 1.280 us |

Publication and retirement include the guest management/test-run transport.
Ordinary compiled time includes `BPF_PROG_TEST_RUN`; native time measures the
native wrapper call. Scheduling and clock cost remain. These figures do not
isolate instruction cost, establish a speed ranking, or give a latency bound.
Unchanged source executable sections establish that adding the entry ledger
adds no switching lookup, counter or check inside that source call.

[extract_time_effects.py](extract_time_effects.py) emits twelve adjacent
`time-effects-*.csv` tables, each below 1 MB. Its 51 comparisons comprise eleven
fresh effect streams, five unchanged first/final histories, five unchanged
first/final executables, eight fresh/retained preceding histories, five unchanged
preceding executables, four unchanged source executables, two unchanged BTF
contracts, one unchanged 144-call source sequence, and ten comparisons retaining
the failed observer's histories, counts and executable sections. Complete
control observations include both journals and the registry; only descriptor
numbers are normalized there. Actual program/map IDs remain separate evidence.

Separate kernel traces record 3,497 native-guest and 3,580 compiled-guest calls
to the original export during BusyBox work. Those are native kernel activity,
not calls routed to the replaceable component. The component remains privately
exercised under that workload. The privately tested BusyBox-path source count
stays three, live BusyBox replacement stays zero, and WK admission counts are
unchanged. Full caller/type-user/alias and producer discovery, generated time
layout migration and inverse, real Linux entry publication, replacement of the
fixed bootstrap owner, and physical storage reclamation remain open. These
finite histories establish the stated executions, not all-interleaving safety.
