# Measured compiler choice and its limits

The new question is partial expansion of exact source-bounded inner loops
before the existing loop cut. Current WK STATUS/next layer, the BusyBox
worklist, previous prototype READMEs and U's SHA reports were checked first.
`sha256_blocks_generic` is a historical BusyBox-path `verifier_limit` body
blocking 841 overlapping recorded closures in `wk-20261013T221458Z`; that
count grants no current original admission or expected closure gain. The
earlier four-cut prototype is the control, not a new result claimed here.

The selected canonical body is reused from the already retained small
`results/proto-sha256-blocks-20261014-preflight/source.bc.gz`. No canonical
IR, BTF or image is copied. LLVM scalar evolution establishes the actual
inner counts 2/6/8. C++ fully expands selected loops, cleans up their PHIs
and applies the unchanged conservative cut to the remaining source back
edges. The README and adjacent state/boundary/bound CSVs specify the exact
transformation for U.

`results/proto-sha256-inner-bounds-20261014-01/` contains the first separate
native/BPF KVM pair. Forty original calls pass. The baseline and partially
expanded form match; the fully expanded form admits but all forty cases
have incorrect chaining writes, totaling 560 trace/image error counts.
Its 64-MiB verbose uncut log overflows, returning ENOSPC while retaining the
terminal 1,000,001-instruction rejection. This load is not called successful.

`results/proto-sha256-inner-bounds-20261014-02/` replays those exact BPF
objects with extra complete histories and a statistics-only uncut log. The
same 560 errors remain. It also executes a separately compiled native
fully expanded observed clone beside the unchanged original. All forty
clones fail, with histories identical to the incorrect compiled form.
Every first difference is chaining store event 329; the value is exactly
the initial chain plus the state after eight rounds. The first 329 events
still agree. Thus the defect precedes BPF emission. The omitted loop-closed
SSA preparation left an outside use referring to a still-dominating first
iteration value. LLVM module verification did not detect the semantic error.
The negative-control CSV checks all forty examples against separate SHA
round arithmetic. This is the existing exit-value preservation lesson,
not evidence of weakened checker semantics or a BPF/JIT bug.

`results/proto-sha256-inner-bounds-20261014-03/` forms loop-closed SSA only
for each selected inner loop and asks LLVM to preserve it during expansion.
The corrected full expansion reaches the ordinary BPF backend stack-limit
diagnostic. This attempt stops during emission; no guest runs. It supplies
neither an exact admitted stack size nor an execution result.

`results/proto-sha256-inner-bounds-20261014-04/` is the final run. It retains
the corrected full-expansion IR and explicit stack-limit refusal, then
continues with the successful alternative. Forty standard original/observed
native cases pass; forty separate expanded-native controls also match,
including identical entire histories. The baseline and partial-expansion
forms independently admit and execute eighty comparisons with zero errors.
Variant 2 has no object or verifier load; the controller's missing-file
receipt is not a verifier rejection. Final uncut logging returns the actual
E2BIG failure without overflow. All three guest completion receipts are zero.

The final report independently reconstructs 157,680 compiled events, all
final input bytes and every pending input image. It models every one of
128 captured words at all 1,880 new-form pending boundaries using source
SHA arithmetic and phase positions. Baseline records receive the common
contract check, with its other spills covered by complete effect histories
and completion. Native digests match `hashlib`; all schedule and chaining
writes match a separate serial-round implementation. Inputs cover 240
blocks, twenty unaligned inputs, ten input/state aliases and both message
patterns. These are finite private-object comparisons, not a general
equivalence proof or live kernel execution.

All four cuts use a 736-byte scalar record plus 256-byte schedule, at 2,331
processed instructions, 2,074 BPF slots and 8,617 JIT bytes. Expanding just
loading and schedule construction leaves the outer and round cuts: 584-byte
record plus 256-byte schedule, 4,122 work, 3,980 slots and 14,643 JIT bytes.
Pending returns fall 3,320→1,880; maximum 237→135. The successful step stack
is 192→72 bytes. Correctly expanding all inner loops plans a 360-byte record
but exceeds the unchanged 512-byte backend stack limit, so no executable
size or admission is assigned. The backing map remains 256,416 bytes; these
record savings do not shrink it. No timing or workload speed claim follows.

The final source/header snapshots, commands, selected IR, objects, verifier
logs, original/expanded native histories, compiled histories, pending images,
guest outputs and image identities remain compressed in raw; temporary work
is removed. LLVM/LLD is 18.1.3. All guests reuse existing Linux 7.1.8 #6,
image `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
with already approved generic extensions and unchanged verifier/JIT/budgets.
It differs from the historical and current scoped WK images. Only this
selected body is built; there is no whole-image batch, product edit, new
native entry, KOperation or memory-copy implementation. Typed object bounds,
authority/lifetime, scratch ownership and production runtime completion
remain open. Original WK admission and BusyBox closure gain are zero.
