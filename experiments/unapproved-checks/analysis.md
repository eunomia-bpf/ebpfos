# Kernel checks removed under the 2026-11-20 operator order

The question is which checks, refusals, gates and limits eBPFOS added beyond
Linux v7.1.8, and which have an approving operator sentence. The instruction is
the operator's 2026-11-20 sentence, recorded in `docs/user-instruction.md`:
“改成我没说的都禁止加, 去把所有我没批准的都删掉”. A design document,
case study or audit is not approval.

The starting kernel is `7538567c23`; the upstream tag resolves to
`25c76bea853d0db65b51fb4697a47cbfd9e35e76`. Their diff touches 262 files.
The CSV records locations at `source_commit`, so subsequent deletions do not
make its line numbers ambiguous. `none` means no approving operator sentence
was found. Removed entries remain in the inventory as the removal record.
Upstream checks and eBPFOS relaxations remain. Moved upstream functions are
compared with their original bodies before an added diff line is classified.

| Kernel change | Result | Verification |
| --- | --- | --- |
| `7e6e7e8a9` | Removed four component-frame compilation assertions, component-specific context admission and owner-based syscall write exclusion | Source change committed and pushed; focused build and verify-only census pending |

This inventory is in progress, not a completed audit. The first change covers
the policies above; the remaining kernel diff is still being reviewed. No
image, guest run or new verified-definition result is claimed. CORE owns the
parent kernel pin and the subsequent single isolation image build after the
kernel and tools sweeps finish. Measurement definitions are unchanged.
