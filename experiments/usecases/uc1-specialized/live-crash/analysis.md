# Conditional caller publication and the poisoned free list

## Question and setup

Does the minimal configuration's allocator crash come from the compiled
allocator body or from publication? The original live run, job 537, faulted
in a trusted `__rmqueue_pcplist`, with a NULL next pointer and
`LIST_POISON2` as the previous pointer, then reported bad page mappings.
Its isolated `__folio_put` transaction reproduced the same failure in the
**Native** allocator. That makes the compiled allocator body alone an
insufficient explanation.

The first post-fix runs are queued jobs 542 and 544, parent revisions `76866b5315`
and `2cca3cea1f` respectively, kernel `74dc902d1`, on will. They use the
minimal configuration and its one current Native base in
`/workspaces/store/trees/edit-loop-native` (TREE below).
The source alias points to the repository's kernel submodule; its persistent
build was updated in place. No second source tree, image or Native base was
created. Branch controls use four vCPUs and 1 GiB; transaction guests use
four vCPUs and 4 GiB. The host has sixteen available cores. The existing
test Python runs the focused link unit and the existing static native-entry
control. The live runner uses the retained failing transaction plans and
the unchanged BusyBox workload: pipe/sort, data transfer, arithmetic and
fork/exec. Its captured run configuration gives a 180-second console
inactivity budget. The tracked configuration now gives the diagnostic retry
900 seconds and continuous instruction-pointer samples.

## Cause and generic repair

In the original Native image, `put_arg_page` decrements the page reference
count and executes a six-byte `JE __folio_put` only if the result is zero:

```text
ffffffff81425979  lock decl 0x34(%rdi)
ffffffff8142597d  je __folio_put
ffffffff81425983  ret
```

The direct-caller scanner recognized conditional branches and loops but
recorded only whether each instruction was a CALL. The publication encoder
emitted a five-byte unconditional JMP for every other branch. Publishing
`__folio_put` therefore changed a conditional release into an unconditional
release, freeing pages with outstanding references. Restoration also lost
the condition. This directly explains corruption subsequently observed in
either allocator body; it does not require a per-CPU list layout migration.

Kernel commit `74dc902d1` changes the generic journal to retain each decoded
relative operand's location and width. The existing stopped transaction
writes only its one- or four-byte displacement. Opcodes, prefixes, predicates,
instruction lengths and adjacent instructions remain in place. Restoration
reconstructs the original displacement. The existing displacement-range
limit follows the real operand width: an out-of-range short branch cannot
be expanded in place. There is no per-function selection rule, invocation
check or new verifier/compiler admission check.

## Results

| Check | Result in job 542 | Result in job 544 |
|---|---|---|
| Existing focused AOT link unit, including canonical comparison names | Passed, one unit | Passed, one unit |
| Existing native-entry control on the host | Passed, 42 controls | Passed, 42 controls |
| Same executable in KVM | Passed, 42 controls, guest exit 0 | Passed, 42 controls, guest exit 0 |
| Isolated `__folio_put` live publication and restoration | Passed; published and restored, workload output equals Native | Passed again; published and restored, workload output equals Native |
| Original full failing transaction | Incomplete after 180 seconds of console inactivity; no transaction receipt | Loading completed; publication returned `-ERANGE` (-34), zero entries published |
| Overall proof target | Failed because the full transaction remained incomplete | Failed because publication returned `-ERANGE` |
| Headroom measurement in this job | Not reached | Not reached |

The executable controls include all sixteen conditional jump encodings,
LOOP/LOOPE/LOOPNE/JRCXZ and address-size-prefixed JECXZ. They execute original
and replacement destinations, compare taken and untaken outcomes, exercise
two generations, and require exact restoration of the entire fixture.

The isolated kernel transaction reports `returncode=0`, publication and
restoration errors 0, and its `__folio_put` entry both published and restored.
Its tier is **trusted**. The normal verifier rejects it for the unusable
`bpf_unspec` helper; option C/D messages preceding that rejection are admission
notes, not refusal causes. This is a correctness regression result, not a
static safety proof or an increase in the verified count.

The full transaction in job 542 emitted no crash trace. Its only retained
sample, about 30 seconds after launch, resolves to `btf_type_is_modifier` on one vCPU and
the idle IRQ-disable path on the other three. That does not distinguish slow
type processing from a stuck load. Job 544 mirrors the loader's existing
per-object progress to serial while retaining its actual return code, and
samples throughout the longer budget. It finished after 605 seconds with a
transaction receipt: publication was attempted, publication error -34,
restoration error 0, linked and restored entries both 0. Its retained kernel
log has no poisoned-list, bad-page-map, Oops or panic diagnostic. This is a
completed publication failure; calling this second run another timeout
would be incorrect. Job 542's incomplete transaction stays recorded as a
failure.

The retained plan and Native disassembly expose a second generic scanner
defect. `entry_call_scan_range` treats every decoded branch to a selected
function's first instruction as an external caller, including a branch
inside that very function. Five short branches to roots in this transaction
are internal loops: `mutex_spin_on_owner+0x5b`, `console_lock+0x2e`,
`timekeeping_max_deferment+0x28`, `btf_str_by_offset+0x11` and
`btf_name_valid_identifier+0x11`. The first two, for example, are `EB A3`
and `EB D0` back to their own entries. These Native bodies have no entry
padding. The caller fallback therefore journals their internal rel8
displacements, then tries to encode the remote replacement address into one
byte. `entry_native_pairs` returns `-ERANGE` before the stopped publication.
An internal loop belongs to its current body; external entry replacement
must leave it there. The generic repair is to omit the target body's own
range from external-caller scanning. Kernel commit `82040911a` implements
that classification for the common core/module scanner, including target
aliases inside a resident range. The existing executable control now
publishes and restores an external entry while its unpadded body's rel8
backedge stays byte-identical and continues executing its original loop.
This changes no invocation path or verifier/compiler admission rule. The
focused controls now pass in job 568 on the file systems configuration,
parent `2853d8fb50`, kernel `c7ed17bc5`. All five existing host units pass,
and the same executable reports 43 controls passed on both the host and a
real KVM guest (guest exit 0). This includes the internal rel8 backedge
control. This invocation uses `--controls-only`: it loads neither retained
transaction. Full kernel publication and restoration of the original batch
remain pending; executable scanner/encoder controls do not establish that
larger transaction's success.

## Limits and conclusion

The specific conditional-release corruption has a concrete encoding cause
and two passing isolated KVM replays after the generic repair. Successful
replacement of the entire batch remains unestablished; the diagnostic retry
identified an internal-loop range failure before publication, and its generic
repair passes the host/KVM controls. The
isolated receipt does not provide an instruction-pointer hit inside that short-lived compiled
body, and this workload does not exhaust all possible allocator interleavings.

The earlier Native/AOT special-instruction comparison completes with the
bound replacement manifest and does not list `__rmqueue_pcplist` or
`__folio_put` as differing. It compares special-instruction multisets under
captured CPU alternatives, not arbitrary body semantics. Neither that
diagnostic nor this focused regression establishes whole-image equivalence.
Performance and specialization headroom are separate measurements against
the configuration's own Native base; this run supplies no performance result.

## Evidence

`results.csv` records the finished focused checks and the failed full
transaction. Raw output is retained at:

- Before fix: `TREE/raw/measure-live-20261112T013513Z/live/runtime/`,
  `batch-004-c00` and `batch-004-c00-a-a-a-a-b-a-b-b-b-a`.
- After fix: `TREE/raw/usecase-live-proof-01-minimal-20261112-0900-76866b5315/`;
  `config.json`, `unit-controls.txt`, `host-controls.txt`, `branches/run/`,
  `replay/runtime/`, `replay/native/` and the raw two-row `results.csv`.
- Diagnostic retry: `TREE/raw/usecase-live-proof-01-minimal-20261112-0914-3386b1155c/`,
  with the same layout and a completed full-transaction receipt. Static loop
  disassembly is retained at
  `results/usecase-live-branches-resume-20261112/internal-branches.txt`.
- Instruction comparison:
  `TREE/raw/usecase-live-proof-01-minimal-20261112-0844-751da53f3c/body-comparison/`.
- Queue receipt:
  `/workspaces/store/queue/job-542/trials/1794474007484486976/receipt.json`.
- Retry receipt:
  `/workspaces/store/queue/job-544/trials/1794474873529637694/receipt.json`.
- Internal-loop controls: `TREE/raw/usecase-live-controls-03-filesystems-native-first-after-567-20261113/`,
  with `config.json`, `unit-controls.txt`, `host-controls.txt` and
  `branches/run/{controls.txt,launch.rc}.gz`. Queue receipt:
  `/workspaces/store/queue/job-568/trials/1794530985473143631/receipt.json`.
