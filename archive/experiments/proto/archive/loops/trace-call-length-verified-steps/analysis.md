# Trace-call padding: measured consecutive scans

`results/proto-trace-call-length-20261014-preflight/` retains compressed focused extraction, actual source/layout receipts and the root plus Linux `strlen`. All 616 existing prototype READMEs were read before selection. WK's STATUS links the completed full run and BusyBox worklist: `get_call_len` appears on 841 overlapping closures, stopped by `blocked_subprogram: verifier_limit`, with its own body **not checked**. No isolated original admission or closure gain follows from this prototype.

`results/proto-trace-call-length-20261014-01/` retains frozen compiler/controller/reader sources and generic cut, focused source and emitted objects/IR, lowering receipts, native disassembly, and separate native/BPF KVM outputs, all compressed. First preparations and both guest controller exit receipts pass. LLVM is 18.1.3; QEMU is 8.2.2. Both guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, GCC 13.3.0 and GNU ld 2.42. Reused diagnostic image SHA256 is `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`; this differs from WK's historical `533673dfcfd0` image. Transport receipts identify separate KVM guests with four CPUs and 1 GiB memory. Canonical IR, BTF and images are read in place.

| Form | Admission | Processed instructions | Saved record | Compared calls |
|---|---|---:|---:|---:|
| Uncut | 8,193-jump complexity rejection | 98,326 | 48 bytes | 0 |
| Step | Admitted | 363 | 168 bytes | 368 |
| 16-step group | Admitted | 426 | 168 bytes | 368 |

All logs retain the 1,000,000 processed-instruction limit. Step/group contain 292/355 translated instruction slots and 1,467/1,752 JIT bytes. Both name the step as safe for arguments matching its prototype; the group is also checked independently. There are two source loops, two cuts, 15 spills and no remaining step loop. The 205,856-byte map includes trace capacity and private fixture memory, not just the continuation record. No new instruction lowering or native binding is needed.

All 368 native originals and observed clones match the independent result model. Both compiled forms match all 102,752 source reads, 200,904 total read/edge events, and every pending/final input byte, with zero errors. Single-step pending counts equal the 25,756 system and 23,320 event back edges; group pending totals 2,812. The report independently reconstructs all ordered pointer, flag and byte reads, including both NULs, selector precedence and overlapping buffers. Native, compiled, coverage, saved-state and boundary CSVs preserve the key results; the README maps every word and exact resume operation.

The compiler keeps a completed first scan as a terminating pointer plus its original base while the second loop advances. It computes both differences at the final return block, then preserves the original i32 truncation and signed comparison. Restarting the first scan or saving only the second cursor loses live values. All scans run fully even when the final answer is 1; 16 exact-column cases check the comparison boundary. Twenty overlapping-buffer cases and 296 nonempty/nonempty cases exercise state across both phases. Huge-length i32 wrap, live object/string lifetime, ownership, concurrent modification and production runtime completion remain unmeasured. This is a compiler handoff, with zero product or WK admission credit.
