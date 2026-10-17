# One additional scheduler body from a loaded-object bound

The independent check route reaches **273/827 original bodies**, with 778
compiled, 350 rejected, 155 unexamined and 49 uncompiled. This continuation
adds exactly `housekeeping_test_cpu` to the preceding 272 table, with no
losses. The earlier matched comparison gives 150 without the NULL/backedge
passes and 272 with them. Here both forms also retain the preceding terminal
fixed-array rule, which had no admission gain. The 283 five-rule preparation
and newer WK compiler tables are distinct results.

Raw evidence is under `results/proto-sched-loaded-word-checks-20261016-01/`:
`identity.json.gz` records the frozen WK062409Z/fab7fa73a compiler and image;
`rows/` and `shape/` cover all 778 compiled source units; `before/` and
`after/` contain exact objects, preparation receipts and KVM logs. Their
`kvm/0.tar.gz` archives contain the fresh control and candidate respectively.
`controls-inputs.tar.gz` retains the host fixtures. All raw command outputs
and retained source units are compressed, apart from active compiler inputs.
No whole-image batch or canonical input copy runs.

The control reproduces the recorded first failure exactly:
`R2 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8)`.
It stops after 40 processed instructions. The candidate loads completely at
134, checking both the global original and its diagnostic caller. The limit
remains 1,000,000; both ELF objects have two functions and neither log is
truncated. This is two fresh loads, not 827 new loads. Unchanged complete
program witnesses are retained, and every before status reproduces the old
827-row table. No source body, native differential oracle or BusyBox
replacement executes.

## Exact compiler shape for U and V

1. Start with the preceding fixed-array form: the original housekeeping
   kind index selects one of four constant table addresses. Keep its single
   volatile pointer load on the selected edge and its PHI result. The source
   still chooses the possible-CPU-mask fallback when the loaded pointer is
   NULL. All prior source effects and checks remain.
2. Follow only real `.ksyms` VARs with matching physical layouts, constant
   field addresses, whole pointer loads and PHI/select alternatives. The
   loaded pointer carries native type64724 (`rcu` over `cpumask`49982); the
   fallback describes the same complete eight-byte layout. Strip wrappers
   only in the host layout comparison. Do not retag either pointer, add
   `nonnull`, alter its source load, or supply new writer rows. Unknown
   alternatives and cycles refuse selection. A NULL alternative supplies no
   layout but remains in executable IR and subject to normal checking.
3. Require the entire selected object to be one integral/enum64 word, or a
   single-member record/one-element array containing that word. Exclude
   unions, padding, pointer representations, bitfields and larger objects.
   Select an ordinary complete i64 access through a one-index i64 GEP, with
   a 64-bit runtime logical index. Direct global cases stay with the earlier
   global-word rule; arbitrary extents receive no guessed bound.
4. At the actual volatile load, after its source prefix/barrier, test
   `(zext(cpu) >> 6) != 0`. The failure edge uses the existing terminal
   operation because a Boolean cannot carry -ERANGE. The normal edge changes
   only that access's GEP index to constant zero. The original loaded pointer,
   i64 load, alignment1, volatility, metadata, result bit selection and return
   remain. Remove the variable GEP only if unused; an escaping address stays.
   There is no loop cut, saved state, repeated source work or new normal-path native Linux call.
5. Invalidate effects incompatible with the new failure edge. For independent
   integer32–64 interfaces the generic pass can encode -ERANGE, as earlier
   prototypes do; these scheduler inputs select only the Boolean terminal
   case. A production compiler still needs an appropriate failure and cleanup
   policy. The experiment proves neither workload non-failure nor source
   completion on that edge.

Two initial host-only scans found zero candidates: raw type-ID equality and
then complete graph equality including the RCU wrapper rejected this layout
join. Their compressed receipts remain under `attempts/`; neither reached
KVM or earns admission credit. The initial host fixture also collided with
its sink's name; the corrected thirteen controls pass. [Attempts](attempts.csv).

## Cost attribution for P

The actual function ELF has 81 slots before and 82 after; the unchanged caller
has eight. [Disassembly](instructions.csv) records the entire original and
caller in each form. At the checked access, the control copies the CPU into
`r3`, shifts by3, masks with `0x1ffffff8` and adds it to the object pointer.
The candidate copies the CPU, shifts by6 and branches on zero, then accesses
the unchanged object pointer. Thus the valid path removes the mask and
pointer addition, adds one branch and changes the shift immediate: one fewer
executed BPF instruction there. Two additional cold terminal-operation slots
make total body growth one slot. Existing branch displacements change with
layout; the source bit mask is scheduled earlier. No new spill, map lookup,
native Linux call or saved state is introduced on the normal path. The existing align1 volatile word
read still becomes eight byte loads and assembly operations in both forms;
this pass does not widen it or claim a native atomic-width equivalence.

Successful-load instruction counts and pre-verifier ELF sizes are separate:
the loader reports 88 after admission; the candidate ELF has 90 total slots.
Neither these sizes nor 134 processed verifier instructions measures runtime
cost. [Prior fixture costs](prior-check-costs.csv) retain paired medians of
0.3125ns for NULL, 0.625ns for an ordinary global word, 0.625–1.875ns for array
selection and 0.234375–1.171875ns for checked per-CPU selection. Atomic-word net
differences are 0–0.078125ns with address work also changing. The earlier
13.4–24.5ns iteration-budget result covers 16–128 iterations on another image.
These are window averages, not individual-call tails, additive prices for
every inserted check, or full scheduler/native body timings. This prototype
adds no timing study, following the coordinator's code-inspection direction.

## Handoff to WK

Apply the typed loaded-word guard after constant array selection, retaining
the full tagged pointer and ordinary verifier obligations. The expected
beneficiary on this exact frozen cut is one named original; newer WK source
and image cuts need their own load. [All827 rows](functions.csv),
[changed body](changed-bodies.csv), [loads](loads.csv), [scope](scope.csv).
No storage or source-writer permission is invented: the separate
`set_load_weight` aggregate-assignment declaration remains a storage compiler
issue, and bounded per-CPU offset-table indices still do not give the loaded
offset a typed object origin. No runtime publication credit is added.


After analysis and CSV push `462b082fa`, the completed raw tree was retired
(4,131 files; 259,305,472 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
