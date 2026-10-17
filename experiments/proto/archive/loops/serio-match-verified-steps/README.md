# ID-table matching with source short-circuit reads

**Question.** Can the unchanged generic loop cut admit `serio_match_port`
while preserving wildcard bypasses, comparison order and the two-field end
sentinel? WK `140427Z` records a loop rejection on **four BusyBox paths**.
Existing leading/next-layer loops are measured already; this additional
BusyBox lookup had no prototype. It is a metadata table search, not device I/O.

**Setup.** Extract one original canonical LLVM 18.1.3 function in place.
Reuse the existing C++ cut without changing carried-state encoding. Separate
native/BPF four-vCPU KVM guests run original-layout private tables and port
metadata on the existing Linux 7.1.8 #63 GCC-built diagnostic image; stock
verifier/JIT semantics and limits stay unchanged. Native runs the original
body and an observed clone. No assembly lowering or KOperation is needed.

**Result.** Unsplit rejects at instruction 70 after 208 processed instructions.
Step/group admit independently at **310/361**, limit **1,000,000**.
**4,480 comparisons** against 2,240 separate-native calls preserve
**687,072 ordered reads**, all input bytes and every pending trace prefix;
zero errors. Tables have 0/1/2/7/17/63/257 rows, all sixteen wildcard masks,
first/middle/last/absent matches and five byte-value profiles. Nonzero extra/id
fields on a sentinel and a full-wildcard row after it are ignored. Original
WK admission gain remains **zero**.

## Exact compiler shape for U

Every mismatching comparison goes to `serio_match_port.bb.10`. This block
advances the current ID pointer by exactly four bytes; cut its edge to
`serio_match_port.bb.1` **after that advance and its predecessor PHI stores**.
Save the advanced ID pointer, the four port-field addresses computed before
the loop, the generic source exit cells and phase. Resume at `.bb.1`, reading
the next record's type. Do not repeat the mismatching record, prefetch its
successor before the cut, or read port fields whose comparison is bypassed.
The read histories recover **68,720** taken back edges, exactly matching the
single-step pending returns, up to 257 per complete call.

The physical record is `{type, extra, id, proto}`; the comparison order is
**type → proto → extra → id**. Type/proto both zero ends the table, even if
extra/id are nonzero. A zero type first reads proto for this sentinel test;
if nonzero and type matches, source reads proto again for its comparison.
The histories retain 13,880 such repeated protocol reads. Each `0xff` wildcard
bypasses its corresponding port-field read. The first mismatch advances once;
a match returns one without advancing. Sentinel exhaustion returns zero.

The unchanged generic record has 160 bytes and fourteen saved source cells:

| Word | Saved `PRE_CUT` source value |
|---:|---|
| 0 / 1 | Original table pointer / port pointer. |
| 4 / 5 | Resumption phase / completed result; result stays sentinel while pending. |
| 6 / 7 | Captured table `capture.v1` / port `capture.v4`. |
| 8 / 9 / 10 / 11 | Port id/type/proto/extra addresses `.bb.0.v0` through `.bb.0.v3`. The byte values are not sampled here. |
| 12 / 13 / 14 / 15 | Current candidate type/proto/extra/id bytes `.bb.1.v3`, `.bb.4.v3`, `.bb.6.v3`, `.bb.8.v3`. |
| 16 | Advanced ID pointer `.bb.10.v0`. |
| 17 / 19 | Current-ID PHI `.bb.1.v0` and its cross-block reload; predecessor assigns the advanced pointer before pending. |
| 18 | Original return PHI `.bb.11.v0`. |

Phase 0 enters, phase 1 resumes the header, phase 2 is done. Status is pending
0, complete 1, invalid/null record 2. The sixteen-call wrapper stops on source
completion or returns pending after sixteen finite steps; it sets no table
length cap. Done and invalid-phase re-entry preserve every byte. This records
the existing representation for U without refining it.

[Short analysis](analysis.md), [measurements](measurements.csv),
[exact edge](boundaries.csv), [native edge/read counts](native-edges.csv),
[comparisons](cases.csv), [attempts](attempts.csv), [selection](priority.csv).
Compressed raw: `results/proto-serio-match-20261013-{preflight,01,02,03}/`;
`-03/` is complete. Earlier preparation/build stops and a repaired host extract
assertion remain distinct; they supply no verifier verdict.

Image SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`
is the existing dirty diagnostic image, different from WK's L1 image. Private
checked reads leave live object typing/lifetime and compiled re-entry open.
No product/kernel edit, native-set entry, new KOperation or whole-image run.

```sh
python3 experiments/proto/archive/loops/serio-match-verified-steps/run.py --out results/<fresh-run> --source results/proto-serio-match-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/serio-match-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract this function with the available WK linker;
`--linker` selects its path. C++ transforms LLVM and controls libbpf;
Python orchestrates KVM and extracts data.
