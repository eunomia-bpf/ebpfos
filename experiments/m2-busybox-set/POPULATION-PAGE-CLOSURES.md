# Original accounting and assembly page-copy closures

The checked private-caller headline increases **77→80/21,462 (0.3728%)**.
Two selections add **2,048 paired native/BPF cases, zero differences**.
All 42 completed selections total 71,744 pairs. These are source closures
admitted together in particular fixtures, not arbitrary caller admission.

| Selection | Complete source bodies in one admitted program | Fresh canonical stock load | Paired execution |
| --- | --- | --- | --- |
| Population accounting | `pcpu_chunk_populated`, `pcpu_chunk_depopulated`, repeated `__bitmap_set`, `__bitmap_clear` | 3,808 analyzed instructions; max/total/peak states 13/157/82; five named subprograms | 1,024 pairs; 42 reported words/case |
| Configured assembly page copy | `copy_page`, called by the compiled fixture | 19,995 instructions; states 4/195/195; two named subprograms | 1,024 pairs; 1,026 reported words/case |

Both exact objects passed a new four-vCPU KVM load on the saved canonical
`20261006-2d3e88d9f` image. Verifier limit remains 1,000,000. No verifier,
kernel or compiler change is made by this measurement step. C++ produces
code; the new Python files review recorded results only.

## Source and execution evidence

Population producer: `ed23fec2`. A fresh canonical extraction through the
recorded, hash-matched C++ component linker retains actual source bodies,
global definitions and initializers; selected source bitcode reproduces
byte-for-byte. Fresh read-only C++ body graphs match the producer's source
and final graphs. The source closure's four named bodies survive in the
actual admitted program, with no external implementation.

The unpublished fixture allocates 160 bytes: source `pcpu_chunk` is 128 bytes,
its zero-length populated tail starts at 120, and four bitmap words occupy
120–151. A report-only integer oracle checks intermediate bitmap masks,
chunk/global counts, every final storage byte, guard outputs and inputs.
Both operation orders, ordinary/isolated branches, eight zero-length ranges
and 760 word-crossing cases agree. The retained NULL reserved-chunk
initializer leaves that equality branch unexercised. No actual page
allocation/population, concurrent accounting or ownership proof follows.
The separate producer guests use clean upstream `e5604910b`, image
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.

Page producer: `277c14c5`. The saved configured assembly census identifies
matching `copy_page_64.o` instruction bytes and a REP_GOOD alternative at
feature 112 (original span two bytes, empty replacement). The native oracle
records that same choice. The recorded feature vector and original object
are retained. Freezing that commit's C++ lifter and headers reproduces the
driver, lifted IR, final IR, lift report and exact BPF object byte-for-byte.
REP MOVSQ becomes an ordinary 512-word memory loop under source C ABI DF=0.
A separate array oracle checks all 4 KiB of destination and unchanged
4 KiB of source per case. Fault recovery, other feature vectors, arbitrary
contexts and concurrent memory access remain unproved. The producer BPF
execution image identifies `b809cfaaf37b-dirty #63`; its historical image
hash was not recorded and is not replaced by a current file hash.

Object SHA256s:

- Population: `6c28ca2b7bcaba4f81c9eca80e2155575b2c3ed2ac4297bce679ccd54a27b916`.
- Page copy: `1c3b5034fb6138af9ec4af945e9f5b50e611da17ce150fb90ab00e69cb192a7a`.

## Retained rejection and closure-wide accounting

The original `__memcpy` → `memcpy_orig` tail-call closure compiles but fails
stock admission: `R1 32-bit pointer arithmetic prohibited`, at low-byte
address comparison. It analyzes 20,021 instructions, states 4/196/195, at
the unchanged limit; zero BPF cases execute. The lifted-native IR diagnostic
matches the original assembly oracle in 1,024 KVM pairs and establishes no
BPF admission. Accounting now retains **21 rejected fixture contexts** and
**five compiler attempts**; the population loader-size and inconsistent
counter fixture attempts are also preserved in raw data.

The read-only C++ idiom census now measures five lifted bodies: the earlier
two hweight functions plus `copy_page`, `__memcpy`, `memcpy_orig`. The full
emitted graph preserves every original defined body's call/assembly edges;
the compiler graph retains all incomplete target sets and 374 binding
nodes. Binding nodes are outside the original image denominator. Available
source bodies become 20,970; unavailable image root bodies become 492.
`folio_copy` and `fixup_bad_iret` now have closed direct graphs, but remain
unverified in their full entry contexts. `folio_copy` needs its own body and
caller/link proof despite `copy_page`'s scoped admission.

There are 5,934 closed direct graphs, 2,674 with no detected idiom; neither
condition implies admission. Conditional field-write handling still covers
518 more observed closure sets, then global writes/static-loop/per-CPU
handling covers 1,176 more. [IDIOMS.md](IDIOMS.md) is recomputed from whole
closures; population bookkeeping deficits disappear. Original-IR candidate
tables and [VIEWS.md](VIEWS.md) retain their scopes. Compiler candidate
envelopes have 20 scoped admitted members in pipes, 19 in tmpfs, 18 in
ramfs/tty; no complete subsystem is admitted.

The compiled subsystem, quiescent drain, direct-patch publication, migration
and independent handover closures remain open. **Complete subsystem,
switching and concurrent-view KVM tests remain zero.** The existing switching
model's conditional lemmas do not establish these missing implementation
premises. No native substitution or synthetic switch is credited.

## Reproduction and retained evidence

Raw: `results/m2-population-page-round-20261007.tar.gz`. It includes selected
IR/objects, frozen C++ sources/headers, replay command arrays, actual KVM
logs, source/final graphs, integer/array reviews, failure controls, fresh
census/closure tables and previous report inputs. Selected IR is cited here
for replay; no kernel image or whole linked IR is copied into results.
Every archived payload is hash-checked on readback before removing the
expanded directory. The adjacent `.archive.json` records the receipt.
Readback verified **277 payload files / 1,443,335,443 bytes**; compressed
archive 223,493,363 bytes, SHA256
`fe5cedc04b72329e1261f024307aa1bf94e165501cb25efa00796c52a3a8003a`.
Only this lane's expanded round was removed; other lanes' raw results remain.

Replay the saved command arrays, repeat `load-closure.py` for each selected
object, then run:

```sh
python3 experiments/m2-busybox-set/review-population-page.py --raw results/m2-population-page-round-20261007
```

Relevant host controls: **39 tests pass**, including matching native/BPF
arms with deliberately wrong counter/source bytes. These validate report
accounting and independent numerical checks, not kernel execution. The 82
removed product Python paths remain absent; none is restored or invoked.
