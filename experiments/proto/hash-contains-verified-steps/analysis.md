# Combined hash-membership result

Raw: `results/proto-hash-contains-verified-steps-20261012-01/`.
Both separate KVM controllers return zero. Frozen source dependencies,
selected IR, objects, disassembly, stack sizes, the complete native read
oracle, compiled comparison tables, verifier logs, guest commands and serial
output are compressed there. LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2,
KVM/four CPUs/1 GiB. Both guests run Linux 7.1.8 `b809cfaaf37b-dirty` #63,
GCC 13.3.0, built October 3; commands retain the actual image hash. This is
the diagnostic image's stock verifier, distinct from WK's current L1 context.
Native execution runs the extracted Linux leaf in userspace in its separate
Linux guest, not live ftrace callers.

The fixed [priority CSV](../integer-parser-verified-steps/priority.csv) ranks
`hash_contains_ip` tenth: WK `175901`, load ID 6838, loop-bound failure,
12,267 overlapping compiled callers. Other blockers remain in those closures;
this is not an isolated admission-gain prediction. The earlier
[ftrace lookup](../ftrace-lookup-verified-steps/README.md) measured one bucket
walk and its returned entry. This root combines two walks and returns a
Boolean; that composition was unmeasured.

Both native and BPF start with the same named extraction from
`.build/wk-whole-kernel/20261011T235356Z/prepared/linked.bc`.
Its lookup helpers are already inlined: one filter walk followed conditionally
by an exclusion (`notrace`) walk. No assembly or additional callee lowering
is needed. Native construction exposes the private function with the C
calling convention; its original loads, branches and Boolean return remain.
A second clone observes every source load after clearing inherited effect
attributes. BPF uses the same source graph and diagnostic nofault reader.
Unsplit and cut forms share that reader. This selected recipe is not a
compiler-wide comparison with WK's pipeline.

An absent or empty filter accepts any address for the next test; a nonempty
filter must contain it. An absent or empty exclusion table permits the
address; an exclusion match rejects it. `count` and the modified flag decide
emptiness, while linked next pointers control the walks. A filter miss returns
before reading the exclusion-table pointer. Aliased tables still perform
the second walk when the first finds a match. These reads and exits remain.

The reused C++ cut redirects both actual backedges to pending returns and
resumes at the corresponding header. Six adapter slots plus twelve
conservative spills use eighteen eight-byte slots: 144 bytes. Phase 1 resumes
the filter walk; phase 2 resumes the exclusion walk; phase 3 is complete.
The primitive has no loop. The group makes sixteen finite calls, stopping on
completion. No source traversal bound, counter mask or verifier budget
changes. Step, group and entry use zero stack bytes; the reader uses eight.

| Calls per entry | Loaded BPF slots / JIT bytes | Processed / states | Filter / exclusion pending | Test-run calls | Reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 231 / 1,133 | 287 / 26 | 26,592 / 20,337 | 54,021 | 113,550 |
| 16 | 294 / 1,418 | 406 / 33 | 1,502 / 1,185 | 9,779 | 113,550 |

Unsplit returns -EINVAL: `infinite loop detected at insn 134`,
181 processed instructions, 16 states. Failed-load translated/JIT sizes
are unavailable and recorded as zero; its constructed record is 48 bytes.
Both accepted logs independently verify `contains_step` and `probe_read`;
the sixteen-call log also verifies `parser_group_16`. Every processed-instruction
limit is 1,000,000. Work totals include the entry and diagnostic reader.

All 2,364 uninstrumented native results match the fixture's independent
membership expectation: 825 true, 1,539 false. The observation clone agrees
with each original result. Every JIT completion agrees with native and every
ordered read triple: object-relative byte offset, pointer/scalar kind, and
value with non-NULL pointers normalized to that same allocation.
Inputs remain unchanged; read, trace, result, phase and test-run errors are
zero. Total: 4,728 completions, 227,100 reads, 49,616 pending returns and
63,800 test-run calls, including completed/invalid-phase checks. CSVs retain
both resume-phase counts.

The main set crosses sixteen table states on each side, three bucket sizes
(0/3/8 size bits) and addresses 0/UINT64_MAX/2^63. States include NULL,
empty, modified-empty, unrelated flags, empty selected buckets, first/middle/
last/duplicate matches and misses. Forty-eight alias cases share the same
table. Twelve long cases use 257/1,024/2,048 entries, with declared count one,
and cover both walks, filter-only rejection and exclusion-only search.
The longest trace has 8,201 reads. These deliberately private count-one
fixtures show the source's use of the field, not a valid live Linux producer
protocol. They justify no count-sized cap or all-input equivalence claim.

The entry exposes its private input allocation once so the controller can
construct actual pointer fields before source execution. A 128-event
diagnostic buffer is drained between entries; its bounds protect observation
storage without limiting source progress. No overflow or nofault read fails.
Encoded addresses leave original pointer type, extent, fault behavior and
RCU lifetime open. Actual preemption protection, concurrent publication and
a compiled re-entry runtime are untested; userspace test-run calls resume here.
There is no timing, product change or whole-image admission result.

One executed attempt succeeds. The shared helper's renamed unused entry
emits its existing host return-value warning. A copied comment about pointer
results was corrected to Boolean results after execution; rebuilding that
constructor emits byte-identical native and all three BPF modules, retained
in `final-comment-check.json.gz` and `shape-final.cpp.gz`. No second guest
run is claimed. Expanded work may be removed only after this analysis and
the CSVs are pushed and their compressed archive checked.
