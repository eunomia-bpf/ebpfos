# Keep comparison flags across protection-batch scan steps

## Question

Can the unchanged loop cut admit `mprotect_folio_pte_batch` while preserving
its per-request writable/dirty comparison flags and its early folio exits?
BusyBox's [executed trace](../../../../../../experiments/m2-busybox-set/canonical-executed.tsv)
records **56 exact events** in `mm/mprotect.c`. Retained WK `212637Z` records
a compiled, unadmitted row and a `verifier_limit` stop on six overlapping
BusyBox paths. Its named body is **not checked** before that stop; this is
not a measured independent rejection of the original WK body.
[priority.csv](priority.csv) preserves the selection. No earlier README
measured this function. The previous folio scan used fixed comparison rules;
this question concerns caller-selected comparison rules and wrapper exits.

## Setup

Extract this actual canonical LLVM 18.1.3 leaf. Its batching helper is already
inlined. Reuse the existing C++ backedge cut and private folio/PTE read adapter.
No source loop bound, new KOperation, native registration, product rule or
carried-state encoding is added. This reads page-table data and changes no
installed page table. LLVM transformations and libbpf control are C++; Python
builds, runs KVM and reports results.

Separate four-vCPU, 1-GiB guests run 2,686 requests natively and in each compiled
form. Native executes the original extracted function and an observation clone.
A separate model checks physical page numbers and logical write/dirty states.
Cases cover NULL/small/large folios, folio ends, PTE-page boundaries, maximum
counts through 512, high PFNs, ordinary and inverted-PFN representations,
and differences in young, hardware dirty, saved dirty, writable, required
permission, PFN and NX bits. Caller policies 0/1/2/4/5/7 are compared on the
same arrays. Seventy early-exit controls include NULL PTE pointers, zero and
UINT_MAX extents; twelve large-folio zero extents are separate diagnostics.
Private bit patterns include combinations beyond normal producer states.

## Result

| Form | Admission / processed instructions | Comparisons | Pending returns |
|---|---|---:|---:|
| Uncut, compact load | 8,193-jump limit; 351,946 processed | unrun | unrun |
| One step per entry | admitted; 454 processed | 2,686 | 48,306 |
| Sixteen steps per entry | admitted; 517 processed | 2,686 | 2,696 |

Both steps receive complete named global successes; the group also verifies
independently. The processed-instruction limit remains 1,000,000. Accepted
forms have 313/376 final BPF slots and 1,577/1,862 JIT bytes. All **5,372
comparisons and 118,930 ordered reads** match separate native execution with
zero errors. All 2,686 original and observation results match the independent
model. Source arrays remain unchanged; every pending prefix preserves the
result sentinel and source read order. Complete/invalid re-entry preserves
the entire record. Maximum pending returns are 510/31, without a scan cap.

For a 512-entry present-PTE array whose first differing entry is 256:

| Difference | Ignore write/dirty | Respect dirty | Respect write | Respect both |
|---|---:|---:|---:|---:|
| Hardware dirty bit | 512 | 256 | 512 | 256 |
| Writable bit | 512 | 512 | 256 | 256 |
| Writable + hardware dirty becomes read-only + saved dirty | 512 | 512 | 256 | 256 |

Fifty input families change result under different policies; see
[policy examples](policy-examples.csv). Bit 1 of the request flags is inactive
in this retained IR, and the tested policies 0/2 produce equal counts/reads.
NULL folios perform no source reads; small folios read only their flags once.
Large folios retain both volatile flag reads, the page-array-base read and
the order read before scanning. The diagnostic map is 40,960 bytes, mostly
input/trace storage; it is not the continuation size.

## Exact compiler shape for U

There is one taken backedge: source block `71`,
`mprotect_folio_pte_batch.bb.7`, to source block `56`,
`mprotect_folio_pte_batch.bb.6`. After a matching PTE, the source advances
the expected physical-page encoding, retains the current PTE pointer and
increments the i32 count. If the new count equals the captured end, it
completes normally; otherwise predecessor/PHI stores execute, phase becomes
1 and the step returns pending. A mismatching PTE exits from block `56`
without a cut. Initial entry into block `56` also runs normally.

Phase 1 resumes at that loop header. The source header advances the saved
pointer once and reads the next PTE. It compares against the saved normalized
expected PTE using the previously captured dirty/write selectors. It does not
reload the first PTE argument, resample folio metadata, recompute the clipped
end or recapture request flags. The expected PTE advances from the preceding
expected value, preserving normal and inverted physical-page encodings.

The unchanged record has **31 cells / 248 bytes**. Cells 0–3 carry the private
input base, folio pointer, initial PTE pointer and first PTE word. Cell 4 is
phase and 5 is result. Cells 6–30 retain the existing full-width cross-block
demotions and PHIs: captured requests, folio-derived extent, clipped end,
dirty/write selectors, current scan pointer and count, normalized expected
PTE, loaded PTE and exit values. Request extent and flags initially arrive
through the fixture's control words 4/7; they are captured before the source
prefix, rather than substituted for phase/result cells. The page-array base
uses control word 5. This is private request transport, not a product ABI.

The source's READ_ONCE scratch store remains volatile in private control word
6; its lifetime intrinsics are discarded as allocation hints. Its address is
derived directly from the checked fixture storage and is not carried as an
integer pointer. Original source reads use the previous prototype's nofault
adapter; pointer authority and memory ordering remain separate obligations.
No representation is refined.

Phase 0 captures arguments and executes the original NULL/large checks and
folio/PTE prefix. Early returns still produce one; a large zero-extent
diagnostic returns zero. Pending returns 0 without storing the answer.
Completion stores the source count, sets phase 2 and returns 1. Completed
re-entry returns 1; NULL/invalid phase returns 2. Sixteen finite ordinary
calls share an entry and stop at completion; no source extent cap is imposed.

## What it teaches

Flags must survive resumption as the source's comparison predicates. A scan
that starts afresh can lose its original end or change what constitutes a
matching PTE. Treating dirty bits as one unqualified mask also loses the
source's hardware-to-saved-dirty conversion when ignoring write permission.
These finite private-array results leave typed live folios/PTEs, page-table
locks, concurrent mutation and same-context compiled re-entry open. No live
`mprotect` operation, whole-image gain or timing is claimed.

[Short analysis](analysis.md), [measurements](measurements.csv),
[native controls](native.csv), [comparisons](cases.csv),
[boundary](boundaries.csv), [selection](priority.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-mprotect-pte-verified-steps-20261013-01/` and
`-02/`. The first uncut verbose load returns ENOSPC with 67,108,863 bytes;
an identical-object statistics-only KVM reload confirms E2BIG with the same
work/states and executes no source entry. Future runs use compact negative
logs; both actual original outcomes remain retained.

Actual existing image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`. This dirty image differs from pristine upstream and
current WK's image; verifier/JIT and budgets are unchanged. Canonical IR,
BTF and images are read in place; expanded derived work is removed.

```sh
python3 experiments/proto/archive/loops/mprotect-pte-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/mprotect-pte-verified-steps/extract.py --raw results/<fresh-run>
```

The published extraction additionally uses `--retry ...-02`. The runner
records WK/BusyBox selection; `--wk-archive` chooses the completed table.
Use `--source results/<retained-run>/source.bc.gz` if the small preflight
unit has retired. `retry.py --raw <run> --out <fresh-negative-run>` loads
only that run's exact uncut object if its diagnostic log saturates.
