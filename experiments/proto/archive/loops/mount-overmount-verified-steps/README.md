# Preserve the cached peer test through a mount master walk

**Question.** Can the unchanged generic loop cut admit Linux
`propagation_would_overmount`, preserving its sharing/root gates, cached peer
group and first matching master? WK `084455Z` records the compiled loop-bound
body on **838 overlapping BusyBox paths**. No earlier prototype measures this
function. [Selection](priority.csv) records reach, with original admission
still pending U's integration.

**Setup.** Extract this single canonical LLVM 18.1.3 leaf, with its original
inlined `peers` comparison. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests run 1,246 plans over
private original-layout mounts, master chains through 257 nodes, sharing flags,
matching/mismatched roots, zero and signed diagnostic group IDs, duplicate peers,
aliased `from`/`to` and NULL arguments behind the nonshared gate. Original native
and observed calls match an independent result model. Native ordered histories
independently determine which gates, peer tests and master reads execute.

**Result.** Unsplit rejects its loop at instruction 45 after 117 processed
instructions. Both split forms admit with the limit unchanged at 1,000,000;
step and grouped wrapper receive independent named checks. All **2,492 compiled
comparisons** preserve results, **67,700 ordered reads** and complete source
bytes, zero errors. Pending prefixes match native and leave the result sentinel
unpublished. Done and invalid-phase calls change no state.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 182 / 942 | 250 / 17 | 15,080 |
| 16 | 245 / 1,227 | 322 / 27 | 916 |

Both retain the existing ten full-width spills in a 128-byte record. Its
encoding is unchanged; the larger private map holds source objects and history.

**What it teaches.** A saved master pointer resumes the next peer comparison.
The initial gates and `from` group read must not repeat on re-entry. A zero
group never establishes peer membership, including when two group IDs equal
zero; the original walk and reads still finish. A successful first peer does
not read its master or any later peer.

## Exact compiler shape for U

The retained `PRE_CUT` listing contains one source backedge:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `propagation_would_overmount.bb.4` → `propagation_would_overmount.bb.3` | Already-read non-NULL master `%42`; cached 32-bit `from` group `%30` and nonzero fact `%31`; conservative cross-block values below | Header PHI `%32` takes `%42` as the next current mount. Read its group and apply the saved peer comparison. |

`bb.0` checks bit 0 of `from->mnt_t_flags`; a clear bit returns false.
`bb.1` reads `to->mnt.mnt_root` and `mp->m_dentry`; mismatch returns false.
`bb.2` reads the `from` group once and computes its nonzero test. These blocks
run only at phase 0. `bb.3` reads the current group's 32-bit value; an equal,
nonzero cached group returns true through `bb.5`. Otherwise `bb.4` reads the
current master. NULL completes false; **only the non-NULL successor edge is
cut**. The master read and predecessor PHI stores happen before pending.

The unchanged conservative cut saves these ten SSA/PHI cells; names refer to
`PRE_CUT`, not renumbered output instructions:

| Record word | Saved value |
|---:|---|
| 6 / 7 / 8 | Captured `from` `%3`, `to` `%6`, `mp` `%9`. |
| 9 / 10 | Cached `from` group `%30`; its nonzero comparison `%31`. |
| 11 | Current peer comparison `%38`. |
| 12 | Already-read next master `%42`. |
| 13 | Header PHI `%32`, assigned the next master before pending. |
| 14 | Exit PHI `%44`, assigned by its predecessor. |
| 15 | Cross-block copy of header PHI `%32`, used for the master read. |

Words 0–2 initially hold the source arguments; word 4 selects entry (0),
saved header (1), or complete (2). Word 5 publishes the original boolean only
at `bb.5`. Pending returns status 0; completion 1; invalid phase/null record 2.
Resumption does not reread the saved current mount's master, sharing flags,
root pointers or cached group. A wrapper makes at most sixteen finite calls,
stops on completion, and otherwise returns pending; it sets no chain-length cap.
An independent native-history parser recovers **15,080 backedges** and reproduces
every one-call phase count and grouped pending count. [Boundaries](boundaries.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Compressed successful raw:
`results/proto-mount-overmount-20261013-02/`; the first controller build under
`-01/` failed before either guest ran.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Its verifier/JIT semantics and budgets are unchanged; WK uses its recorded L1
context. Checked private buffers leave live mount lifetime, namespace locking,
typed authority and same-context compiled re-entry open. Diagnostic signed
IDs/chains are not a claim about valid live propagation topology. No product
edit, original WK admission gain, new native-set entry, KOperation or full run.

```sh
python3 experiments/proto/archive/loops/mount-overmount-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/mount-overmount-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts a retained compressed leaf; `--wk-report` selects the
completed ranking report. Canonical IR, libbpf and image are read in place.
C++ transforms LLVM and controls libbpf; Python orchestrates and reports.
