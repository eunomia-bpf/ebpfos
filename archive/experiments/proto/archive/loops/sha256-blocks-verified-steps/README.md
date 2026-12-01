# SHA-256 compression with saved schedule and round state

Question: can `sha256_blocks_generic` become separately verified steps while its private message schedule, partial rounds and block chaining remain intact? Completed WK `wk-20261013T221458Z` records `verifier_limit` on **841 overlapping BusyBox closures**. All 609 existing prototype READMEs were read before selection; none measured this function. Current scoped blockers were checked first; the remaining candidates include the previously recorded preemption-boundary preflight and exit-group closures. This is recorded-graph selection evidence, with zero original admission credit.

Setup: one actual canonical Linux body, transformed by a C++ LLVM pass using the existing generic back-edge cut. There are no algorithm replacements, machine-operation additions, product changes or verifier changes. The original already contains the input-loading, schedule-expansion and round loops, in groups of eight, plus the outer block loop. Its initial chaining-state reads have already been hoisted before that outer loop. The compiler also inserted a one-time 256-byte schedule initialization; source cleanup clears the same schedule after the last block.

Separate KVM guests execute the original native Linux body and BPF. A native observed clone retains the actual algorithm, relocates the private schedule to observable test storage and records ordered memory effects and back edges. The original and clone must agree on every externally visible input byte, including all chaining words. BPF uses checked private address encodings, never native fallback. The report additionally checks each original digest against `hashlib.sha256`, computes a separate serial-round reference, checks every schedule/chaining write and replays every native read against the memory at that point. It does not interpret BPF or LLVM.

Result: **40 original calls / 80 compiled comparisons, zero errors**. Both compiled forms match 115,840 reads, 35,200 write events and every pending/final input byte. All final SHA-256 digests match `hashlib`; all four cut phases execute. Uncut verification reaches **1,000,001 processed instructions** and rejects at the unchanged limit 1,000,000. Step/group objects independently admit at **2,331 / 2,394** processed instructions; 2,074/2,137 BPF slots and 8,657/8,942 JIT bytes. Four cuts retain **92 words / 736 bytes plus a 256-byte private schedule: 992 saved bytes**. This is a conservative record, not a minimal live-state result. Native executes 3,320 back edges, exactly the single-step pending count; grouped pending returns total 184. Maximum pending counts are 237/14.

Exact transformation for workstream U:

1. Capture the arguments once: chaining-state pointer, data pointer and 64-bit block count. Preserve the source's positive-count calling contract and `do ... while (--nblocks)` behavior; no new zero-count return or total block cap is added. Derive the eight-u32 state layout and 64-u32 private schedule from the consumed IR. The private schedule belongs to this invocation and must survive every cut. The fixture relocates it to input offset 6144 and the unchanged 64-word constant table to offset 4096. Production must retain typed object extent and lifetime; scalar fixture addresses grant neither.
2. Phase 0 performs the compiler-inserted schedule initialization once, computes addresses and reads the initial eight chaining words once. On each block, the canonical outer PHIs carry the previous block's sums rather than re-reading the state object. Preserve this ordering, including when state and input overlap. Loading data, expanding the schedule and executing rounds each retain their own source induction and incoming PHIs.
3. Cut exactly the following edges, after that iteration's original reads/writes and after the source continuation condition. Store **all incoming PHIs before** writing the phase and returning pending (0). [boundaries.csv](boundaries.csv) records every assignment and every header load.

| Phase | Cut edge | Saved incoming values and resumption |
|---:|---|---|
| 1 | `sha256_blocks_generic.bb.5` → `bb.1` | After all eight chaining stores, data += 64 and count -= 1, only when the decremented count is nonzero. Copy 57→60, 56→61, 55→62, 54→63, 53→64, 52→65, 51→66, 50→67, 58→68, 59→69. Resume the next block using those sums, data cursor and count. Do not repeat entry initialization or initial state reads. |
| 2 | `bb.2` → itself | After loading and byte-swapping the first eight input words and writing W[0..7]. Set 70=0 and 71=8. Resume loading W[8..15] using the saved data pointer. The canonical two-iteration loop uses a boolean PHI; retain that boolean as well as its index. |
| 3 | `bb.3` → itself | After writing eight expanded schedule words, when another group remains. Copy 40→72. Resume expanding at the saved next index, using the already written schedule. Do not rebuild or clear earlier W words. |
| 4 | `bb.4` → itself | After eight rounds, when another group remains. Copy 49→73, 48→74, 46→75, 44→76, 42→77, 47→78, 45→79, 43→80, 41→81. Resume with next round index and updated a..h, retaining the block's initial chaining values for feed-forward. Do not restart rounds or publish partial chaining words. |

Block names after the first row have the same `sha256_blocks_generic.` prefix. `source.edge.N` is the emitted marker for phase N. Edge totals are 200 outer / 240 input / 1,200 expansion / 1,680 round; all equal single-step pending counts. A B-block call has `14*B - 1` pending returns. The group makes at most 16 ordinary calls to the same independently checked step; it adds no total source-work cap.

The complete conservative scalar record is below. [saved-state.csv](saved-state.csv) gives the exact stored definitions and [source-values.csv](source-values.csv) the original expressions/PHIs, including the additional reloads introduced by demotion.

| Words | Saved values |
|---:|---|
| 0, 1, 2 | State argument, data argument, block-count argument |
| 3 | Unused |
| 4 | Phase: 0 initial; 1–4 as above; 5 complete |
| 5 | Void-source completion token 0; sentinel until completion |
| 6, 7, 8 | Captured state, data and block count |
| 9–24 | Schedule-derived pointers W plus word displacements −2, −7, −15, −16, −1, −6, −14, −5, −13, −4, −12, −3, −11, −10, −9, −8, respectively; subsequent indexed accesses form valid schedule addresses |
| 25–31 | State-word addresses H[1] through H[7] |
| 32–39 | Initial H[0] through H[7] samples |
| 40 | Next expansion index (current index + 8) |
| 41–48 | After-eight-round h, d, g, c, f, b, e, a, respectively |
| 49 | Next round index (current index + 8) |
| 50–57 | Feed-forward sums H[0] through H[7] |
| 58, 59 | Next data pointer and decremented block count |
| 60–67 | Outer chaining PHIs H[7] through H[0] |
| 68, 69 | Outer data-pointer and remaining-count PHIs |
| 70, 71 | Input-load boolean PHI and word-index PHI (initial 1/0; resumed 0/8) |
| 72 | Expansion-index PHI, initial 16 or word 40 |
| 73 | Round-index PHI, initial 0 or word 49 |
| 74–81 | Round a..h PHIs |
| 82, 83 | Demoted reloads of words 69 and 68 |
| 84–91 | Demoted reloads of words 67 down to 60: block-initial H[0] through H[7] |

4. Preserve all 64 four-byte schedule entries across inner cuts and all eight round words across round cuts. Chaining stores occur only after all 64 rounds; the next block overwrites the schedule in the source order. The explicit final 256-byte zeroing and compiler memory barrier execute only at source completion. The initial compiler-inserted zeroing and final source zeroing together write 512 schedule bytes per call. The fixture logs each zeroing as four 64-byte write events; there is no cut inside the diagnostic accessor.
5. Completion stores token 0 in word 5, sets phase 5 and returns complete (1). Completed re-entry changes nothing; phase 99 and NULL state return invalid (2) without source work. Pending preserves the result sentinel. The controller fails if its 65,536-entry diagnostic guard exhausts; it never substitutes completion.

Cases cross 1/2/3/7/17 blocks, data shifts 0/1/3 and zero/mixed message bytes. Ten additional aligned cases place state in the first 32 data bytes; the report hashes that actual modified message. There are 20 unaligned-input cases and ten alias cases, covering 240 original blocks in total. All messages include complete SHA-256 padding, so the final original state has an independent library digest. The report also checks every expanded W word, each block's eight chaining sums, both zeroings and phase positions. The controller checks the native effect prefix against **all** input bytes after each pending/complete return, including private scratch, constants and untouched bytes.

The first KVM pair's original/clone passes, and its step itself is independently safe, but a private zeroing accessor rejects after address reassociation loses its checked offset. No BPF entry executes in that attempt. A separately checked word-index accessor repairs that diagnostic shape; the second complete pair passes. This is scratch instrumentation, not a memory-routine product change. [Attempts](attempts.csv), [measurements](measurements.csv), [coverage](coverage.csv) and [analysis](analysis.md) retain the failure and scope.

What it teaches: a block loop with fixed inner bounds can still exhaust proof work. Separate source back edges expose small finite paths, but correct resumption must retain the complete private schedule, partially updated round words, original block chaining words and the source's boolean induction. Saving only the block cursor loses ongoing work; restarting initialization destroys it. Per-program proof and these finite comparisons leave live pointer authority, invocation-private allocation, production runtime resumption and whole-call completion open.

Compressed raw: `results/proto-sha256-blocks-20261014-preflight/`, `results/proto-sha256-blocks-20261014-01/` and `-02/`. LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are identified separately from WK's image. Canonical IR/BTF/images are reused in place; no whole-image batch, native-set addition or new KOperation.

```sh
python3 experiments/proto/archive/loops/sha256-blocks-verified-steps/run.py --source results/proto-sha256-blocks-20261014-preflight/source.bc.gz --out results/proto-sha256-blocks-repeat
python3 experiments/proto/archive/loops/sha256-blocks-verified-steps/extract.py --raw results/proto-sha256-blocks-repeat
```
