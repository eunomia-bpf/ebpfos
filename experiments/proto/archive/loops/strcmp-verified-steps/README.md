# Returning steps for the real Linux string comparison

**Question.** Can a generic LLVM backedge cut admit and execute `strcmp`
without limiting the number of compared bytes?

**Setup.** One real function extracted by name from WK's prepared LLVM IR.
The generic parser prototype's cut spills PHIs and cross-block values, returns
pending at the latch, and resumes at the source header. Separate native and
stock-JIT KVM guests compare 374 inputs at one and sixteen calls per entry.
No full-image batch or product change.

**Result.** Unsplit rejects for an infinite loop after 151 processed instructions.
Both cuts admit; all 748 complete results and every checked input byte match
the separate native original. Inputs reach 8,191 bytes, include long equal
prefixes and unsigned bytes 128/255. The record is 160 bytes. One/sixteen-call
entries need 142/2,010 processed instructions and 541/826 JIT bytes.
The sixteen-call group receives a named independent verifier success.

**What it teaches.** This loop needs a returning verification boundary rather
than a made-up string limit. The same generic cut handles both the parser and
string comparison. The simple spill layout is costly; no cycle result is
claimed. Diagnostic nofault reads and userspace re-entry leave the original
typed pointer, lifetime and compiled-runtime contracts open.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native oracle](native.csv). Raw:
`results/proto-strcmp-verified-steps-20261011-02/` (successful retry);
`-01/` retains the actual fixture-overlap failure. All retained output is
compressed; canonical IR and images are read in place.

```sh
python3 experiments/proto/archive/loops/strcmp-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/strcmp-verified-steps/extract.py --raw results/<fresh-run>
```

## Exact compiler shape for U

Cut the taken source edge `12` → `3` after the two equal, nonzero bytes have
been read and both pointers advanced. Save the incremented pointers as the
incoming PHI values for block `3`; re-entry reads the next pair, rather than
restarting the equal prefix. A mismatch returns the source unsigned-byte
ordering result (-1 or 1); equal zero bytes return 0. Neither exit is cut.
The earlier byte reads are not replayed and no string-length cap is added.

The unchanged 20-cell/160-byte record has the initial pointers in 1/2, phase
in 4, result in 5 (0/3 unused), and fourteen full-width demoted cells in 6–19.
These hold current/incoming pointers, byte and exit/join values, including
redundant copies introduced by SSA demotion. Phase 0 captures, 1 resumes the
comparison header and 2 is complete. Incoming stores precede phase 1 and
pending return 0; completion stores the original 32-bit result's bit pattern
in the full-width result cell and phase 2, then returns 1. Consumers interpret
those low 32 bits as signed, as in the measured controller. Invalid/NULL
returns 2. The [shared cut](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
and sixteen finite ordinary calls are unchanged. Block labels describe the
canonical source before wrapping; the earlier prepared module may rename
them. This experiment checks results/input bytes, not a complete ordered
source-read trace, and leaves live string pointer lifetime open.
