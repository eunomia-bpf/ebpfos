# Construction stops on an original address-valued object

Completed WK selects `acpi_ps_get_arg` as a jump-limit blocker on 841 overlapping
BusyBox paths. Native-aware admission/ranking is pending. This is priority
evidence, not a claim of recovered admissions. No whole-image batch ran.

`results/proto-acpi-argument-20261013-preflight/` retains the initial function
extraction and a constant-initializer derivation from canonical IR, read in
place. Function extraction alone leaves immutable tables as declarations.
`--keep-const-init` also retains unrelated constants; the C++ operand/initializer
dependency walk immediately reduces this to one source definition, two lifetime
declarations and 136 globals. Only this closed unit is compiled. Original
opcode bytes, class/flag records and their string dependencies are retained.

`results/proto-acpi-argument-20261013-01/` and `-02/` retain frozen sources,
unchanged generic cut, derived objects/IR, compiler commands and compressed
KVM output. Each uses separate four-vCPU, 1-GiB native and loader guests on
the existing #63 dirty image identified in the README and command records.
This is not pristine upstream or the current WK L1 image. Limits/verifier/JIT
are unchanged. No native function supplies a compiled operation.

The original prefix compares/stores an eight-byte local's address and updates
unsigned nesting metadata. Its lifetime end dominates the loop header.
The generic cut treats that original alloca as a value-spill allocation, then
refuses a lifetime/address user with `LLVM ERROR: Unexpected spill user`.
Both requested grouping sizes return SIGABRT (-6); core dumps are disabled,
no output module exists, and no group is emitted. This is a construction
refusal, not a verifier verdict on split code or a request to refine encodings.
The README gives U exact intended cut placement and the saved pointer/count
semantics while explicitly recording that no resumption is produced.

The first uncut fixture loses pointer type at its scalar writer interface.
KVM rejects with `R3 is not a scalar` / invalid arguments to `probe_write`,
17 processed instructions. LLVM `ptrtoint` does not turn the verifier's stack
pointer into an ordinary scalar. The first wrapper also inherits hidden
visibility and is checked in caller context. Both limitations remain recorded.

The retry preserves the original pointer store's type and emits it into its
known fixed global fixture slot, while restoring public wrapper visibility.
Original static storage stays in the actual entry block and source lifetime
markers remain. KVM then reaches the source loop and rejects with
`The sequence of 8193 jumps is too complex.`, -7, 114,674 processed instructions,
2,060 total/peak states, 1,000,000-instruction limit unchanged. This does not
prove admission of a live kernel global or a general pointer-writing adapter.
The scalar interface remains appropriate for the actual integer nesting store.

Each native guest checks 4,776 original calls against real opcode-table metadata
and independent list positions. There are 360 selected arguments and 4,416
NULL results. All source bytes outside the two permitted bookkeeping outputs
stay unchanged. Final deepest nesting equals the unsigned maximum. Stack
minimum zero remains zero; maximum-initialized minima receive an actual source
local address. Those raw addresses are retained separately and are neither
compared across guests nor promoted to a live pointer equivalence proof.
There is no observation clone or compiled differential execution.

Unknown/no-argument opcode exits retain the prefix effects. Argument-bearing
operations follow their actual links; the unrelated argument-length byte
supplies no bound. Maximum unsigned indices terminate on NULL for the finite
zero/one/seven-element lists. Original native correctness does not establish
compiled behavior: both cuts are unconstructed and both uncut objects unrun.

The [lesson](../../../archive/lessons/source-objects-versus-loop-spills.md) separates
original storage identity from demoted SSA values. No source effect is dropped,
no encoding changed, no new KOperation/registration/product rule added, and no
WK gain or timing claimed. Live object/metadata authority and runtime entry
remain open. Next candidate: `trace_probe_compare_arg_type`, pending re-ranking.

Frozen execution sources and unchanged committed cut match the publication;
all scripts parse; repeated extracts are byte-identical; every CSV is below
1 MiB. Expanded work is removed. The borrowed unused parser main's existing
non-void-return warning remains retained and uninvoked. Both expected cut
abort diagnostics and the first real loader failure are kept.

[Measurements](measurements.csv), [native](native.csv), [coverage](coverage.csv),
[attempts](attempts.csv). Extraction uses `--raw results/proto-acpi-argument-20261013-02
--prior results/proto-acpi-argument-20261013-01`.

Publication created commit `94ac24206`, then its shared-index replacement
failed with `EXDEV` because the temporary file was under `/tmp`. The canonical
index remained unchanged. A same-filesystem retry installed only the owned
paths and document hunks and verified all foreign entries unchanged before
push. `publication.json.gz` retains the failure and correction; the existing
[shared-checkout lesson](../../../docs/dev/lessons/shared-checkout-commits.md)
records this recurrence. No experiment was rerun and no duplicate prototype
commit was created during the repair.
