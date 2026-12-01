# Two string scans feeding a column calculation

Question: can `get_call_len` become separately verified steps while preserving the completed system-name scan during the event-name scan, then applying its original 32-column calculation? All 616 existing prototype READMEs were read; none measures this function. WK `wk-20261013T221458Z` records **841 overlapping BusyBox closures**, cause `blocked_subprogram: verifier_limit`, own body **not checked**. The historical worklist linked by STATUS lists the same stop. This prototype's control result is reported separately; no original-body admission gain is claimed.

Setup: extract the canonical Linux `get_call_len` and `strlen`, then inline both actual string calls in C++ and apply the existing generic back-edge cut. The consumed function returns i32 and takes one `trace_event_call` pointer. Actual layouts are call/class/tracepoint = 120/72/64 bytes; call class/name/flags offsets are 16/24/88, class system and tracepoint name offsets zero. Native retains the original root and real `strlen`, with a private symbol name to avoid libc substitution. A separately observed native clone records reads and loop edges; BPF runs in a second KVM guest with checked private field readers. No native algorithm fallback, new KOperation, native declaration, product rule, verifier change or budget increase is introduced.

Result: **368 native originals / 736 compiled comparisons, zero errors**. All **102,752 ordered source reads**, 200,904 read/edge events and every pending/final input byte agree. The uncut control rejects with **“The sequence of 8193 jumps is too complex.”**, after 98,326 processed instructions. The independently checked step / 16-step group admit at **363 / 426 processed instructions**, unchanged limit 1,000,000. Two cuts produce **21 words / 168 bytes**, including 15 spills, with no loop in the step. Single-step pending returns equal 25,756 system-scan plus 23,320 event-scan back edges; groups return pending 2,812 times. Maximum pending counts are 2,078 / 129.

Exact transformation for workstream U:

1. Capture the call pointer once. Load `call->class` and its system pointer, then scan that string to its NUL. Preserve the original field-read order: flags and the event-name selector are read only after this first scan finishes.
2. Cut **`strlen.bb.1.i1` → itself** only when the system byte is nonzero (`source.edge.1`, phase 1). The source has already advanced its cursor by one byte. Copy word 8 to the system-cursor PHI word 14 before setting phase 1 and returning pending (0). Resume at the same header and read the next byte, retaining the original system base in word 7. Do not reload the class or restart the scan. A NUL takes the original forward exit with no pending return.
3. Run the original event-name selection. Flag 512 selects the direct custom name; otherwise flag 8 selects a tracepoint name, and the ordinary path selects the direct name. Custom-name precedence when both bits are set remains intact. Selected fields and the chosen event base are saved before the second loop. Valid fixtures supply non-NULL names; source NULL-name paths are retained in IR but not executed because the subsequent original `strlen(NULL)` is invalid.
4. Cut **`strlen.bb.1.i` → itself** only when the event byte is nonzero (`source.edge.2`, phase 2). Copy advanced cursor word 13 to event-cursor PHI word 17 before setting phase 2 and returning pending. Resume at that header, retaining **system start word 7 and its terminating cursor word 18**, plus event start word 19. Do not rerun the first scan or reselect the name. LLVM's simplification postpones both pointer subtractions until the final block; there is no saved numeric first length in this actual output.

| Word | Actual saved value |
|---:|---|
| 0 | Call argument |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 system scan, 2 event scan, 3 complete |
| 5 | Completed i32 result, zero-extended as a diagnostic token; sentinel while pending |
| 6 | Captured call pointer |
| 7 | Original system-string start |
| 8 | Advanced system cursor |
| 9 | Loaded call flags |
| 10 | Address of the direct/custom name union field |
| 11 | Union value loaded on the ordinary/tracepoint path |
| 12 | Name loaded through the selected direct-field/tracepoint address |
| 13 | Advanced event cursor |
| 14 | System-cursor PHI: original base or advanced cursor |
| 15 | Name-address PHI: direct field address or tracepoint address |
| 16 | Chosen event-name PHI, including the source's unexecuted NULL path |
| 17 | Event-cursor PHI: captured event start or advanced cursor |
| 18 | Current system cursor copied at its loop header; its NUL address survives the second scan |
| 19 | Captured selected event-string start |
| 20 | Current event cursor copied at its loop header; its NUL address reaches the final subtraction |

5. On the second NUL, preserve the source IR exactly: compute `(word18 - word7) + 1 + (word20 - word19)` in i64, truncate to i32, compare **signed greater than 31**, and select 1 or the i32 subtraction `32 - len`. Store the zero-extended i32 result in word 5 and phase 3, return complete (1). Do not cap either string at column 32 or replace the signed comparison with an unsigned one. Fixtures exercise ordinary lengths; very large strings causing 32-bit wrap are not measured.
6. Pending leaves word 5 untouched. Completed re-entry returns complete without effects; phase 99 returns invalid (2) without effects. Both are executed and checked byte-for-byte. NULL state rejection exists in IR but is not executed. The group makes at most 16 ordinary calls to the same independently checked step, with no total source-length cap. The controller's 65,536-entry diagnostic guard fails if exhausted.

[saved-state.csv](saved-state.csv) maps every stored definition and [source-values.csv](source-values.csv) preserves the actual pre-cut expressions. These are the generic pass's 21 words, not a minimum-liveness claim. [boundaries.csv](boundaries.csv) records the two headers, PHI copies and header reads (14/18/18 and 17/20/20). The first scan's cursor must survive an unrelated later loop even though its length arithmetic occurs only at the final join.

Cases cross system/event lengths 0/1/14/15/29/30/31/32/63 and all four selector combinations; extra cases use lengths 127/1023/2047 and 20 overlapping string-buffer cases. Bytes include `0x80` and `0xff`. There are 92 calls below column 32, 16 exactly at it and 260 above; 296 original calls scan a nonempty event after completing a nonempty system. All 368 originals and observed clones agree with an independent result model. The report reconstructs every field/byte read and edge; the controller checks the entire read prefix and all 8,192 input bytes after every pending and complete return. No source write occurs. For lengths A/B, native edge counts are A/B, step pending is A+B and grouped pending is `floor((A+B)/16)`; all cases satisfy those counts.

What it teaches: splitting consecutive scans requires retaining completed work from the first scan across the second. With the actual optimized IR, that work is represented by the original base and terminating pointer, not a length accumulator. Keep those values until the original final width conversion and signed comparison. The finite comparisons and per-step admission leave live field bounds, string lifetime, locking, runtime resumption and whole-call completion open.

Compressed raw: `results/proto-trace-call-length-20261014-preflight/` and `results/proto-trace-call-length-20261014-01/`, described in [analysis](analysis.md) and [attempts.csv](attempts.csv). First host preparations and KVM pair pass. LLVM 18.1.3 and the reused diagnostic image are identified separately from WK's image. Canonical IR/BTF/images are reused in place; no whole-image batch runs.

```sh
python3 experiments/proto/archive/loops/trace-call-length-verified-steps/run.py --source results/proto-trace-call-length-20261014-preflight/source.bc.gz --out results/proto-trace-call-length-repeat
python3 experiments/proto/archive/loops/trace-call-length-verified-steps/extract.py --raw results/proto-trace-call-length-repeat
```
