# Signal-pending and child-wait component

Two more BusyBox-path Linux functions now load and switch together over live
private state: `recalc_sigpending_tsk` and `pid_child_should_wake`. Separate
native and compiled four-vCPU KVM guests each complete 144 requests, 432 source
calls, eight held calls, eight switches, eight publication rollbacks and
49 expected refusals with zero failures. Twenty comparisons pass, including
independent reconstruction of every normalized owned byte.

This is a component-runtime result under a BusyBox workload. The workload's
Linux routes remain native. Current-checker private coverage rises from six
to eight original functions; historical private coverage is 24, with sixteen
older originals still awaiting that checker. Live Linux routes replaced remain
zero. This establishes no WK admission gain or progress percentage toward the
80% live-route target.

## Choice and source

WK's retained `wk-busybox-open-scope-20261014T093522Z` table admits both bodies,
complete closures and global roots on the current generic-checker image.
The adjacent selection CSV retains both exact input hashes and table IDs.
`pid_child_should_wake` is reached through Linux's child-wait callback;
`recalc_sigpending_tsk` updates a task's pending-signal flag. They share task,
signal and PID state and form a small useful notification component, following
the preceding completed load-average layout step. Neither needs a new native
import. The existing atomic bit-set implementation stays; no KOperation is
added.

The existing C++ group selector reads the prepared image and canonical Linux
IR in place, keeps precisely these bodies and their reachable definitions,
and applies standard LLVM pruning. Both selected modules are compressed in
`results/rt-signal-selection-20261014-01/`. The complete canonical IR, BTF and
kernel image are never copied. The selected source has no outside function
calls. The configured original pending predicate has no enabled cgroup-freeze
branch; this test claims no coverage of that configuration.

The original bodies are unchanged. C++ export handling preserves their source
prototypes, and the import checker checks those before common ABI lowering.
One BPF object holds the entry, both original subprograms and their helpers.
Version two uses an additional standard LLVM O3 optimization of the same source.
Both originals are checked independently as global subprograms. Actual source
calls are direct BPF calls; there is no version lookup between them.

## State, quiescence and effects

The component owns a 5952-byte enclosing record containing two original task
records, a signal record, two PID records, wait options, observations and a
marker. PID flexible payloads are never constructed or read. Nine pointer
fields are set to actual owned subobjects or NULL; the other pointer fields
remain NULL. Reports replace these addresses with typed offsets plus one,
without dereferencing them in the observer. The independent model reconstructs
all remaining bytes too, including zero storage and unchanged neighboring bits.
All 32 C/C++ size/offset facts agree and are checked against emitted BTF.

Each request calls the original pending predicate, the original child-wait
predicate and the pending predicate again. Thirty-two patterns exercise job
control, local/shared signals, blocked masks, sticky pending flags and parent
restrictions across all five PID selector kinds. Odd selectors clear pending
inputs before the last call, exposing Linux's rule that this predicate must
not clear another task's existing pending flag. The model counts 65 sticky
nonclear observations, 48 blocked-mask cases, 68 job-control positives,
36 local and 36 shared-signal positives, nineteen eligible children refused
by the parent restriction and 28 any-PID cases in each guest.

Eight calls pause after the first original predicate has updated live state.
The compiled C runtime closes admission, refuses drain/publication/release
while the call is held and retains the old binding until its actual return.
Each completed call records one version at both ends. Ordinary source calls
carry no switching lookup or per-call runtime counter. The test driver supplies
entry/return boundary records; this is not automatic discovery of all Linux
execution contexts.

Both mutable sections retain their map identities through nine independent
loads. Symbol, callable BTF prototype, owned layouts and type versions are
checked at publication. The existing entry ledger records and reverses the
fixture's two bindings. Corrupting the second binding's expected old target
causes failure after the first change; rollback restores the registry while
retaining the completed source updates. A retry publishes the new version.
Final removal clears both bindings. These two original functions perform no
registration themselves; this is not a source callback/timer/work inventory.
General Linux users, producers, aliases and physical retirement still need
their complete inventories. This component's layout migration remains next.

## Counterexample and compiler repair

Attempt 01 stops at host C compilation because copied variant macro names still
refer to the preceding fixture. It runs no guest. Attempt 02 stops at the strict
typed import: equal pointer registers conceal different task bitfield storage
units. Linux separates two groups with `unsigned :0`; BTF omits that separator.
libbpf's printed `long:28` padding makes the generated declaration join the
second group to the preceding word. The seven affected fields retain bit
offsets 8256 through 8262, but their generated storage start is 8224 rather than
the source's 8256. The bitfield CSV retains each mismatch.

The C++ header printer now retains new allocation-unit starts from matching
source debug records, qualified by named record/member, complete size and bit
offset. It emits a zero-width field of the actual BTF member type at that
boundary; conflicting source descriptions refuse. The logical import checker
is unchanged. An initial host repair build used LLVM's storage-offset Constant
as an integer and fails before execution; the corrected build reads its
constant value. Exact original imports then pass for both functions.

Host controls isolate bitfield-only calls from the existing flexible/empty
record checks: the repaired header links, the old header refuses, and removing
the repaired separators refuses again. Existing flexible-bound, C/C++ extent,
enum/prototype and unwind controls pass. The final isolated bitfield controls
were strengthened after the guest run, using the same repaired tool; their
separate source snapshot and command log are retained in the selection root.
Preceding VMA and load-average headers remain byte-identical under this tool.
No source algorithm, verifier rule or budget changes. BTF member offsets alone
still do not describe every C allocation or calling convention fact.

## Execution and timing

The final pair is `results/rt-signal-group-20261014-03/`, on Linux 7.1.8 with
LLVM 18.1.3 and the published L1 generic typed-store/global-contract checker.
Image SHA-256 is
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Actual component/runtime compiler suites, ordered recipes, libbpf identity,
objects, tools and complete logs are retained. Neither guest substitutes a
native function for the compiled execution arm. Native source runs separately.

The complete compiled runtime admits at 4990 processed instructions and has
identical executable sections to the preceding admitted runtime. Components
admit at 959/960 processed instructions, 498/499 instruction slots and fourteen
function records. Both original functions have independent success records in
each component log. The verifier limit remains one million.

BusyBox performs 128 acknowledged tmpfs mount/write/copy/compare/size/unmount
rounds while component requests run. Eight additional held and eight continued
requests bring the total to 144. Native-kernel tracing observes
`pid_child_should_wake` 743 times in the native guest and 739 in the compiled
guest. These are native workload/transport events, not compiled route counts.

Compiled median publication transport is 6.905 microseconds, closed interval
518.876 microseconds, preparation 17.659 milliseconds and ordinary three-call
request 2.595 microseconds. Separate-native medians are 1.495 microseconds,
703.545 microseconds, 30.434 milliseconds and 1.255 microseconds respectively.
The closed interval includes held-return coordination, failed publication and
retry. Preparation includes loading/verification; ordinary calls include test
transport. These finite samples establish no isolated switching overhead or
speedup. All individual timings remain in the adjacent CSVs.

## Evidence and reproduction

Twenty-nine `signal-group-*.csv` files retain the complete cases/states,
contracts, maps, source selection, verifier counts, timing samples, all attempts
and host controls. Maximum file size is 616717 bytes. Raw roots are:

- `results/rt-signal-selection-20261014-01/`: exact selected modules, C++ type
  diagnosis, host build refusal/repair, isolated bitfield controls and unchanged
  preceding headers. No guest.
- `results/rt-signal-group-20261014-01/`: macro-name compile failure and repaired
  C++ observer syntax check. No guest.
- `results/rt-signal-group-20261014-02/`: strict source import refusal. No guest.
- `results/rt-signal-group-20261014-03/`: final two KVM guests, complete histories,
  twenty-check extract, actual executable tools and compiler bundles.

Raw outputs are compressed. Work archives retain the actual executed binaries;
the 34-file transitive tool-source archive is contemporaneous and does not
supersede those binaries when other workstreams edit shared sources. The executed
flat source snapshots are retained as well. Expanded failed/selection work is
retired only after analysis and extracts are pushed and archives byte-checked.
No fresh preceding-component KVM regression is claimed: the unchanged manager
and headers are host comparisons with their already executed artifacts.

```sh
python3 archive/experiments/rt-component-runtime/run_signal.py --out results/NEW-SIGNAL
python3 archive/experiments/rt-component-runtime/extract_signal.py \
  --run results/NEW-SIGNAL \
  --selection-run results/rt-signal-selection-20261014-01
```

The runner defaults to the retained selected modules and compiler bundles.
No whole-image batch, kernel change, new native import or KOperation is used.
