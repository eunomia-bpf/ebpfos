# Conditional caller publication and the poisoned free list

## Question and setup

Does the minimal configuration's allocator crash come from the compiled
allocator body or from publication? The original live run, job 537, faulted
in a trusted `__rmqueue_pcplist`, with a NULL next pointer and
`LIST_POISON2` as the previous pointer, then reported bad page mappings.
Its isolated `__folio_put` transaction reproduced the same failure in the
**Native** allocator. That makes the compiled allocator body alone an
insufficient explanation.

The post-fix run is queued job 542, parent revision `76866b5315`, kernel
`74dc902d1`, on will. It uses the minimal configuration and its one current
Native base in `/workspaces/store/trees/edit-loop-native` (TREE below).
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

| Check | Result in job 542 |
|---|---|
| Existing focused AOT link unit, including canonical comparison names | Passed, one unit |
| Existing native-entry control on the host | Passed, 42 controls |
| Same executable in KVM | Passed, 42 controls, guest exit 0 |
| Isolated `__folio_put` live publication and restoration | Passed; published and restored, workload output equals Native |
| Original full failing transaction | Incomplete after 180 seconds of console inactivity; no transaction receipt |
| Overall proof target | Failed because the full transaction remained incomplete |
| Headroom measurement in this job | Not reached |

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

The full transaction emitted no crash trace. The only retained sample, about
30 seconds after launch, resolves to `btf_type_is_modifier` on one vCPU and
the idle IRQ-disable path on the other three. That does not distinguish slow
type processing from a stuck load. The next replay mirrors the loader's
existing per-object progress to serial while retaining its actual return
code, and samples throughout the longer budget. The incomplete transaction
stays recorded as a failure.

## Limits and conclusion

The specific conditional-release corruption has a concrete encoding cause
and a passing isolated KVM replay after the generic repair. Successful
replacement of the entire batch remains unestablished. The isolated receipt
does not provide an instruction-pointer hit inside that short-lived compiled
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
- Instruction comparison:
  `TREE/raw/usecase-live-proof-01-minimal-20261112-0844-751da53f3c/body-comparison/`.
- Queue receipt:
  `/workspaces/store/queue/job-542/trials/1794474007484486976/receipt.json`.
