# Keep the best candidate's latency and index together

`find_deepest_state` follows the mount-predicate prototype's list. Completed
WK BusyBox coverage records a jump-limit rejection on 841 overlapping paths.
Current native-aware admission/ranking remains pending. This selects a priority;
it does not predict 841 new admissions. No whole-image batch was run.

## What ran

`results/proto-idle-deepest-20261013-preflight/` retains one recursive extraction
from canonical `20261006-2d3e88d9f/linked-ir.bc`, read in place. The recorded
body is a three-argument LTO specialization: forbidden flags fixed to 4 and
s2idle false. It contains one loop, no real callee and no assembly. The actual
canonical usage row is 48 bytes, not a layout inferred from another source
configuration. C++ checks the extracted layouts, observes reads and applies
the unchanged generic cut. Native calling convention and debug/fentry bindings
are adjusted for the controller without rewriting selection instructions.

`results/proto-idle-deepest-20261013-01/` retains frozen sources, unchanged cut,
LLVM 18.1.3 builds, derived IR/objects, commands and compressed KVM output.
Separate native and compiled guests use four vCPUs, 1 GiB RAM and the existing
#63 dirty Linux image identified in the README and guest command records.
This is neither pristine upstream nor WK's current L1 image; verifier/JIT and
budgets are unchanged. No native code supplies a compiled operation.

Native runs 3,563 original/observation-clone calls. Independent selection ranks
all eligible candidates by decreasing unsigned latency and then increasing
index. This differs from the source's sequential running maximum. Compiled
execution runs 7,126 comparisons at one/sixteen calls per entry. Both guest
controllers return zero: two forms admit, results and 91,294 ordered reads
match, source bytes remain unchanged and every pending prefix matches.

`results/proto-idle-deepest-20261013-02/` loads byte-identical accepted objects
on the same image with complete named 64-MiB verifier logs. Both
`idle_deepest_step` forms and `parser_group_16` verify independently. This guest
does not execute the source.

## What the measurements show

Uncut rejects with `The sequence of 8193 jumps is too complex.` after 69,667
processed instructions and 1,038 total/peak states. It is unexecuted.
One/sixteen-call forms need 320/389 processed instructions, 21/28 total and
peak states, with the 1,000,000-instruction limit unchanged. Code is 191/254
BPF slots and 1,030/1,315 JIT bytes. Diagnostic map size is 9,248 bytes; saved
record size is 192 bytes with eighteen conservative spills. One source loop
becomes zero remaining loops; no encoding is refined.

The native trace parser requires one initial four-byte count read, then every
candidate index from one through count minus one. It checks the full 64-bit
disable word before any latency read. Non-disabled states read latency; flags
are read only if latency strictly exceeds the running best and is at most the
request limit. A timer-stop state retains both old latency and old index.
There are 18,162 candidate visits: 2,887 disabled, 6,628 latency refusals,
665 timer refusals and 7,982 updates. The parser's running result equals both
the original and the independent ranked model.

179 plans select the first equal maximum; 76 select a high-bit latency word,
including the source's unsigned interpretation of signed negative field bits.
193 results equal the request limit. Individual flag-bit and wide disable-word
plans preserve the exact mask and width. Index zero has a decoy maximum but
is never read. All 1,751 fallback-zero plans keep the source's default.

Native visit counts independently recover 15,120 taken latch edges and equal
single-step phase counts case by case. All 15,120 pending prefixes preserve
read order and the result sentinel. Maximum pending is eight; sixteen calls
complete every tested scan in one execution entry. Done and invalid-phase
re-entry preserve the entire input and record. There are no writes or timings.

## Scope and checks

Counts 0–10 stay within the source's fixed ten-slot arrays. Nine negative-count
plans are explicit no-loop diagnostics. Counts above ten are not executed.
No count range is assumed or encoded in the compiled body: proving a bound on
the loaded field requires its actual producers, not just the array type.
A future proven count bound might allow a different compilation strategy;
this experiment establishes only the unchanged cut's scoped admission and
selection behavior.

The physical specialization is retained exactly. No arbitrary forbidden mask,
s2idle callback selection, callback execution or actual CPU-idle transition is
claimed. Private source reads leave live object lifetime, field contracts,
real caller admission and compiled runtime entry open. No native-set
registration, product change, new KOperation or WK admission gain is claimed.
The README gives U exact cut placement, saved state and resumption.
Next distinct candidate: `acpi_ps_get_arg`, pending WK re-ranking.

No compiler/controller build or guest attempt failed. The borrowed unused
parser main's existing non-void-return warning remains retained and uninvoked.
Frozen execution sources match the publication; the generic cut is unchanged;
all scripts parse; repeated CSV extraction is byte-identical. Expanded work
is removed; compressed evidence remains untracked.

[Measurements](measurements.csv), [boundaries](boundaries.csv),
[native edges](native-edges.csv), [coverage](coverage.csv), [attempts](attempts.csv).
Publication extraction uses `--raw results/proto-idle-deepest-20261013-01
--retry results/proto-idle-deepest-20261013-02`. Every CSV is at most 1 MiB.
