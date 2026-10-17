# String comparison loop result

Raw `results/proto-strcmp-verified-steps-20261011-02/` retains the source,
generic cut, exact commands, generated objects, disassembly, frame sizes,
separate guest serial logs, oracle outputs and verifier streams. Both
`control.rc.gz` records are zero. Both guests use KVM, four CPUs/1 GiB and the
existing Linux 7.1.8 `b809cfaaf37b-dirty` #63 diagnostic image, built by GCC
13.3.0. Command records include its full hash. The actual LLVM compiler is
18.1.3, BPF v3; verifier limits remain unchanged. This is the stock verifier
in the existing diagnostic image, not WK's current L1 verifier context.

WK `175901` ranks `strcmp` second among the selected core loop/complexity
failures, with 12,344 compiled callers in its recorded graph; the parser's
[priority CSV](../integer-parser-verified-steps/priority.csv) retains that
ranking. Overlapping reach and other blockers prevent interpreting this as
an admission gain. Extraction by function name reads only this selected
function from WK `210138`'s prepared module; the complete canonical module
is never copied. Native LLVM compilation preserves the source's -1/0/+1
results and unsigned byte comparison.

The new adapter invokes the same C++ backedge cut as the parser prototype.
LLVM PHI demotion moves edge assignments before the return; all cross-block
values, including values needed at exits, enter the continuation record.
Resumption dispatch retains both advancing source addresses. Its twenty
64-bit slots consist of six adapter/completion slots and fourteen spill
slots. The record is intentionally a simple full-width layout, not packed
minimal liveness. The cut removes the only source loop. The sixteen-call
group makes finite calls and stops at the first non-pending result; userspace
re-enters until the original string comparison ends.

| Calls per entry | BPF slots / JIT bytes | Processed / total states | Pending returns | Test-run calls |
|---:|---:|---:|---:|---:|
| 1 | 97 / 541 | 142 / 11 | 214,582 | 215,704 |
| 16 | 160 / 826 | 2,010 / 146 | 13,232 | 14,354 |

The unsplit control rejects `infinite loop detected at insn 20`, after 151
processed instructions. Its failed-load size query is unavailable; zeros in
the extract indicate missing counts. The one-call body verifies in entry
context; only the sixteen-call group has a named independent global success
(`parser_group_16`, the shared helper's retained name). Source and group
stack frames are zero bytes, and the diagnostic read helper uses eight.
The work limit is 1,000,000 for all three loads.

All 374 native original results match an independent byte-order model.
All 748 completed JIT results match that native guest. Equal strings, unequal
lengths, first/middle/final differences, bytes 1/127/128/255 and deterministic
random pairs cover long prefixes through 8,191 bytes. All helper-read, input,
result, completed-phase, invalid-phase and test-run errors are zero. The
230,058 test runs include two additional phase checks per comparison. No
measured timing or proof beyond this finite input set is claimed.

Original byte loads use the diagnostic `bpf_probe_read_kernel` transport;
resumption addresses are scalar record fields. No helper read fails on the
tested mapped storage. This cannot establish the original typed pointer,
arbitrary fault, memory-mutation or lifetime contract. Re-entry uses a
userspace controller rather than a compiled kernel runtime. It supplies zero
whole-image admission credit and no closure-complete `strcmp` claim.

Attempt `-01` has two actual input errors and returns 6. Its 8,192-byte
extension plus NUL exceeded an 8,192-byte input slot and overwrote the next
input. Every scalar comparison still matched; that does not excuse the
mutation. The retry keeps every input plus terminator within its slot and
adds a check before copying. The program objects and compiler cut are
unchanged; only these two fixture inputs and the controller check change.
Both attempts remain compressed and separately identified.
