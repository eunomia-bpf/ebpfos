# Counted character search retains matching NUL and NULL failure

**Question.** Can the unchanged generic loop cut admit Linux `strnchr`, keeping
its match-before-NUL order, full-width count and NULL failure result?
Completed WK `084455Z` records this jump-limit blocker on **838 overlapping
BusyBox paths**. Earlier string prototypes do not measure this root.
[Selection](priority.csv) records source reach, not predicted admission gains.

**Setup.** Extract the original canonical LLVM 18.1.3 leaf. Reuse the existing
[C++ loop cut](../integer-parser-verified-steps/shape.cpp) unchanged. Separate
four-vCPU native/eBPF KVM guests run 1,004 plans: counts 0–2,049 around entry-group
boundaries, both starting offsets, first/last matches, NUL before a later match,
all 256 target bytes, negative/wider integer characters and 64-bit counts through
UINT64_MAX with early terminators or matches. Original native and observation
clone match an independent scan; compiled execution checks every ordered read
prefix and all input bytes.

**Result.** Uncut rejects at 8,193 jumps after 61,461 processed instructions.
Primitive and group admit independently at unchanged limits. All **2,008
compiled comparisons** preserve **192,440 ordered reads**, exact returned pointer
or NULL and unchanged input, zero errors.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 103 / 556 | 140 / 8 | 95,352 |
| 16 | 166 / 841 | 196 / 15 | 5,846 |

Both forms use the existing full-width representation: eleven spills in a
136-byte record. No carried-state encoding is refined.

**What it teaches.** Matching a zero target returns the terminator's pointer;
a NUL reached for another target returns NULL. Count exhaustion also returns
NULL. Here the source checks count at the loop header, so exhaustion returns
pending after the final nonzero nonmatching byte, then resumes with count zero
and performs no further read. A matcher whose count test is on the backedge
has a different returning boundary.

## Exact compiler shape for U

Cut **`strnchr.bb.3` → `strnchr.bb.1`** only when the read byte differs from the
cached target byte and is nonzero. The retained `PRE_CUT` listing names:

| Saved source value | Meaning at the cut | Use after resumption |
|---|---|---|
| `strnchr.bb.3.v0` | Current pointer plus one | Becomes the header's current pointer. |
| `strnchr.bb.1.v2` | Full 64-bit count minus one, computed before this byte read | Becomes the header's pre-decrement count; zero returns NULL without a read. |
| `strnchr.bb.0.v0` | Original integer target truncated to its source byte type | Compare after the next read, before testing that byte for NUL. |

The source header PHIs are `strnchr.bb.1.v0` (pointer) and
`strnchr.bb.1.v1` (count). The unchanged cut stores predecessor values before
returning pending and conservatively spills every cross-block SSA/PHI value,
including exit joins. It retains the target conversion done at the original
entry. Word 4 selects phase 0 (entry), 1 (saved header), or 2 (complete);
word 5 stays unpublished through pending returns. Invalid phases refuse
unchanged. The sixteen-call group stops on completion and otherwise returns
pending after sixteen finite calls; it imposes no source count limit.

The header computes `count - 1` with source wrapping, tests the saved
pre-decrement count, and reads only when that count is nonzero. The taken edge
can therefore carry zero remaining bytes. There are **95,352 executed source
backedges**. A target or NUL terminal read contributes no backedge; each byte
before count exhaustion contributes one, including the last byte. Native
histories independently recover that distinction and match every pending count.
[Boundary](boundaries.csv), [exit extract](exits.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv). Compressed raw: `results/proto-strnchr-20261013-01/`.
The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Its verifier/JIT and 1,000,000-instruction limit are unchanged; WK uses a
separate L1 context. Private checked readers leave live buffer authority and
compiled re-entry open. No original admission gain, product change, native-set
entry, new KOperation or full batch.

```sh
python3 experiments/proto/archive/loops/strnchr-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/strnchr-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` can consume the retained compressed leaf; `--wk-report` selects the
completed ranking report. The runner reads canonical IR, libbpf and image in
place. C++ transforms LLVM and controls libbpf; Python orchestrates/reports.
