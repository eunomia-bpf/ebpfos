# Checked provider arguments preserve source positions

**Scheduler231/827 linked (+1);273 total bindings together.** Core89/331,
fair24/87, rt5/42, deadline17/76. New entry: `init_dl_rq`.
[Every file](files.csv), [all827 originals](functions.csv). No file is complete.
Raw: `results/sch-entry-inputs-20261016-01/`.

The compiler could join four pointer registers carrying different argument
roles: `task_cputime_adjusted` supplied three direct arguments and a private
packet, while its `cputime_adjust` provider expected four original arguments.
LLVM accepted the pointer types. Native import also discarded the declaration's
packet description while leaving it on the call. A read-only409-object audit
finds five such mismatches in three refused originals, and none in the272
residents. [Audit](audit.csv). This was a compiler defect; those refused
objects receive no execution credit.

Normal preparation now keeps available compiled providers out of native import
until their checked join. The C++ importer reuses the existing private-packet
proof, restoring original SSA pointers and source positions before LLVM linking.
Unknown integer addresses, captured packets and mismatched source types still
refuse. Only needed definitions participate in ambiguity checks, so unrelated
copies of the diagnostic loader no longer obstruct real providers. The component
builder requires this check whenever it imports a provider. Its read-only audit
also rejects remaining packet-description mismatches. Native binding refuses an
unresolved compiler packet instead of erasing its description.

The object classifier also composes an existing compiled global's exact
trusted/nullable input requirement through a matching complete object or fixed
embedded member. Each caller must satisfy that requirement. This grants no
loaded-pointer trust, field permission, lifetime or context fact and preserves
bounded scalar-memory interfaces. [Memory model](../../../docs/idioms/memory-model.md).

Prepare12 distinct originals from retained source units, selecting the nine
additional candidates from recorded provider/ABI refusals in scheduler file
order. Seven emit. The four fair callers retain an unresolved packet interface;
`__sched_setscheduler` now refuses `sched_dl_overflow`'s unresolved native packet.
The six final load refusals retain actual diagnostics. Cputime now reaches
missing embedded-task write authority and loaded-signal trust; the RT callers
and global deadline updater still lack trust, while affinity retains a typed
stored-value refusal. [Arrivals and owners' remaining work](arrivals.csv).
No field table is patched manually.

Both object-contract pipelines pass94 controls, including five new compiled
consumer cases. Fifteen packet/native-boundary controls and12 C-import controls
pass; host fixtures check257 and4097 return/memory pairs respectively. The bare
LLVM join fails the four-destination fixture before repair. All nine existing
call-audit controls pass. [Counts](control-counts.csv), [cases](controls.csv).
These host fixtures do not establish Linux return/state equivalence.
Two initial fixture assertions were corrected: the previous importer already
refused the packet, and a missing call attribute inherits its declaration's
value. The final controls compare bare LLVM linking and a conflicting packet
descriptor respectively. Two earlier preparation attempts emit0/3 and retain
the skipped-native and duplicate-loader failures. [Diagnostics](diagnostics.csv).

The broader native-set suite stops at its existing byte-idempotence assertion.
The retained old plugin, the intermediate plugin and the final plugin all
reproduce it; all three `llvm-diff` comparisons return0. The broad suite is
therefore not reported as passing. [Baseline failure](baseline-failure.csv).
Its raw output and independently retained reproduction products remain available.

Two final owned four-CPU/2GB KVM boots admit/link/restore273, preserve every
resident and report zero cold-link/controller errors. The positive workload
passes; forced workload failure restores273 as intended. All4134 entry-byte
observations match. [Arms](arms.csv), [bytes](entry-bytes.csv). Two earlier
cputime-only diagnostic boots preserve272 with two actual load refusals and no
new links. [Diagnostic arms](diagnostic-arms.csv). The separate native oracle
remains `results/sch-native-link-20261016-01/baseline-kvm/native/`.

Execution uses the preceding native image: Linux7.1.8 build6, LLVM18.1.3/BPFv4,
with the unchanged historical2048-subprogram cap. No kernel/verifier/budget
change, native export or whole-image batch is added. Individual execution hits,
Linux return/state equivalence and per-call costs remain unmeasured. Unchecked
functions retain the preceding census, explicitly marked in the function CSV.

The273-function `current-functions.json.gz` handoff retains stable artifact
triples, including the new triple under `artifacts/init_dl_rq/`. Compiler sources,
actual binaries, exact scoped inputs/intermediates, orchestration and readback
receipts are retained in three archives. [Archives](archives.csv). After feature commit `70a1bec57` was pushed, all three archives passed
readback and the sole owned build tree was removed. All273 artifact triples
remain present; zero SCH build trees remain. [Retirement](retirement.csv).
Borrowed inputs remain in place; no reclaimed-byte claim is made.
