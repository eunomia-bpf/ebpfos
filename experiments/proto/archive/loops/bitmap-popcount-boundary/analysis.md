# Outlining the real bitmap population count

Outlining `llvm.ctpop.i64` into an independently checked scalar helper reduced
verification work for a caller-bounded `__bitmap_weight` loop by 53.2%, from
1,936 to 907 processed instructions. Static outlining increased work to 2,203.
All three unrestricted global roots still exhausted the stock instruction-work
budget. This measures one ordinary arithmetic boundary inside a real Linux
loop; it does not establish a generic partition of arbitrary basic blocks.

## Source and setup

Raw evidence is `results/proto-bitmap-popcount-boundary-20261011/`.
[The saved WK row](selected-wk.csv) selects only `__bitmap_weight`, ID 15145,
from completed WK `wk-20261011T002309Z`; its 92-slot body previously reached
`BPF program is too large. Processed 1000001 insn`. WK recorded errno 28 and
`own_body_verdict=not_checked`; these new full-log controls record errno 7
and the named root's attempted verification. The different loader records
remain distinct. No whole-image compilation or admission batch ran.

The source is `kernel/lib/bitmap.c:339`. Its `BITMAP_WEIGHT` expansion counts
full 64-bit words, then masks and counts any partial last word. The saved
lowered body has one natural loop and two `llvm.ctpop.i64` call sites. One
parameter supplies the unsigned bit extent; its existing scalar-tail argument
supplies the bitmap address. The saved `__ebpfos_read_64_a8` helper is unchanged.
Neither its memory contract nor any verifier/store rule is broadened here.

[shape.cpp](shape.cpp) replaces each intrinsic call with a call to the same
one-argument `word_popcount` helper; that helper contains the same intrinsic.
It preserves each operand, call metadata, source loop edges, induction variable,
accumulator, partial-word mask and scalar-tail ABI. Its helper is `noinline`
and either global or static. LLVM verifies each transformed module; `llc-18`
emits BPF v3 with stack-size sections. No further optimization pass follows
outlining. This is a conventional LLVM operation, not bytecode restructuring
to conceal verifier-visible control flow.

The unrestricted controls keep the source root global with its full unsigned
32-bit extent. Diagnostic bounded callers compute `bits % 4097` or `bits % 65`
and call a static source root. Those caller edits change the test input domain;
they are not proposed edits to Linux or proofs about actual source callers.
Only the popcount operation changes within that root. [Shapes](shape.csv) and
[BTF linkage](btf.csv) record the resulting loop/call structure and descriptions.

[Guest records](guests.csv) retain three completed real KVM boots of the
canonical stock image `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`,
Linux 7.1.8 #10 SMP PREEMPT, each with four vCPUs and 4 GiB. The actual compiler
is Clang/LLVM 18.1.3; transport uses QEMU 8.2.2 and the canonical libbpf C API.
There is no verifier patch or budget change. Images and canonical BTF are
referenced in place. Only the selected cached unit, private objects and
executables are materialized. Full level-two verifier logs use a 256-MiB
diagnostic buffer; the three large final logs are 150,496,933, 131,817,830 and
192,056,691 bytes before compression, and each ends with the budget failure
and complete state summary.

## Stock admission

[Admission](admission.csv) contains the final eight-control comparison.
The five outlined controls use their corrected BTF loads; the three inline
controls retain their first physical loads. States below are total/peak;
maximum means `max_states_per_insn`.

| Object | Source root / caller bits | Population count | Root + helper slots | Processed instructions | States | Maximum | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | global / unrestricted | inline | 92 + 0 | 1,000,001 | 8,626 / 8,626 | 4 | instruction-work limit |
| 1 | global / unrestricted | global helper | 48 + 24 | 1,000,001 | 11,547 / 11,547 | 4 | instruction-work limit |
| 2 | global / unrestricted | static helper | 48 + 24 | 1,000,001 | 9,651 / 9,651 | 5 | instruction-work limit |
| 3 | static / 0–4,096 | inline | 92 + 0 | 1,936 | 23 / 23 | 4 | admitted |
| 4 | static / 0–4,096 | global helper | 48 + 24 | 907 | 20 / 20 | 4 | admitted |
| 5 | static / 0–4,096 | static helper | 48 + 24 | 2,203 | 32 / 32 | 7 | admitted |
| 6 | static / 0–64 | inline | 92 + 0 | 96 | 4 / 4 | 0 | admitted |
| 7 | static / 0–64 | global helper | 48 + 24 | 83 | 6 / 6 | 1 | admitted |

The independently verified root starts in all three unrestricted controls,
but none finishes; no named independent popcount check is reached there.
In objects 4 and 7, `word_popcount` has an explicit independent success after
the bounded caller/root analysis. In object 5 its static body is checked in
caller context, with no independent helper success. The unchanged global read
helper succeeds in each admitted object. [Named checks](named-checks.csv)
retain these distinctions. A reported zero `global_functions` on failed loads
means no successful function-info query occurred, not that emitted BTF was local.

The outlined helper's 24-slot body is byte-identical in all outlined objects,
including the static/global pair. Root plus helper shrinks by 20 slots (21.7%),
excluding the driver and existing read helper. LLVM's root stack measurement
falls from 24 to 16 bytes. The admitted translated program sizes are 99 slots
inline and 79 outlined; failed loads report libbpf's assembled size, not a
queried translated program. These are code/stack measurements, not cycle costs.
There are still two static helper call sites and one dynamic call per full word
plus one for a nonempty partial word: at most 64 calls in the 4,096-bit fixture,
and at most one in the 64-bit fixture. That call overhead is not benchmarked.

The unrestricted loop permits up to 67,108,863 full-word iterations from its
unsigned bit count. Outlining a fixed arithmetic sequence does not supply a
smaller extent. The first observed limit remains 1,000,001 processed instructions;
this body does not first report jump-sequence complexity or an infinite loop.
Neither the byte-size reduction nor the bounded fixture's lower work admits
the unrestricted root under unchanged limits.

## Native output check

The native KVM guest runs separate x86-64 builds of the selected saved Linux
LLVM body and its outlined form. [native.cpp](native.cpp) supplies a private
65-word bitmap through the same scalar-tail ABI, then compares both answers
to an independent per-bit oracle. This is native userspace execution of the
selected compiled code on Linux, not a live kernel bitmap operation.

[8,192 case rows](native-cases.csv) cover every extent from 0 through 4,096
and 16 pattern classes: zero, all-one, alternating masks, single-bit,
one-bit-cleared and ten deterministic random classes. [Summary](native-summary.csv):
all 8,192 original/outlined/oracle results agree, with zero mismatches. A negative
control that counts the complete final word without the source mask gives
7,266 wrong answers. Thus the fixtures exercise the tail-mask behavior;
finite input coverage is not a proof over all bitmaps or extents.

The native build preceded the BTF correction below. That repair only supplies
a helper argument name/debug description; [code comparisons](metadata-code.csv)
confirm identical BPF root/helper instruction bytes before and after it.
No BPF entry is attached or executed, and no BPF/native cycle ratio is measured.

## Retained failures and corrected metadata

The initial eight-load stock guest completed, but all five outlined objects
had an unnamed helper parameter. Libbpf rejected their BTF and discarded it.
The unchanged read helper then received a scalar in caller-context verification
and failed `invalid mem access 'scalar'`, after 23 or 24 processed instructions.
[Initial loads](initial-loads.csv) retain these results. This earlier failure
cannot be counted as reduced loop verification work or independent admission.

The C++ generator now creates the actual argument name `word` and its retained
LLVM parameter debug variable. It changes no executable instruction bytes.
The separate [direct BTF diagnostic](check-btf.cpp) runs both descriptions in
the corrected stock guest. [Metadata results](btf-metadata.csv): the old helper
has parameter-name offset 0 and receives `Invalid arg#1`, rc -22; the corrected
helper has name `word` at offset 533 and BTF load succeeds. The remaining
`errno=22` after a successful call is stale; rc determines success. Successful
program loads likewise retain a stale errno field in the frozen loader.

During preparation of that diagnostic, one host-only C++ build failed because
a `size_t` initializer narrowed into the 32-bit BTF log-size field. An explicit
conversion for the same fixed 1-MiB buffer repaired it. [Host attempts](host-attempts.csv)
retain both build outcomes; that failure ran no additional guest.

The corrected stock guest performed five replacement program loads and two
BTF-only calls. Therefore the campaign contains **13 physical program-load
attempts**, **two direct BTF-load attempts**, **one native execution** and
**zero BPF entry executions** across **three completed KVM guests**.
`loads/` is a report cohort, not another guest: it combines original objects
0/3/6 with corrected objects 1/2/4/5/7. `initial-loads/`, `corrected-loads/`,
their serial logs and completion records retain the actual attempts. The
compressed failed build, old objects and original generator remain in raw.

## What this gives the compiler

The experiment extends the earlier
[repeated static-call measurement](../repeated-loop-calls/analysis.md) to one
real Linux arithmetic loop. A pure scalar operation whose independent contract
needs no caller extent can share a useful verification boundary. The same
emitted body with static linkage need not share verification work. A bound on
the surrounding loop remains a separate obligation, and independently checked
roots lose a caller-only range. No product pass, source annotation, memory
rule or WK verdict is changed by this prototype.

The existing [repeated-proof lesson](../../../../../archive/lessons/px2-repeated-loop-proof-work.md)
and [unnamed-parameter lesson](../../../../../archive/lessons/unnamed-btf-function-parameters.md)
record this result and the metadata trap. All 12 adjacent CSV files total
261,485 bytes in the original extract (each below 1 MB). Raw includes selected
inputs, compiler logs, final/initial objects, BTF/stack/disassembly reports,
complete verifier logs, native comparisons and transport archives.
`initial-work.tar.gz` and final `work.tar.gz` preserve private scratch bytes;
raw is retained compressed. Scratch is removed only after the analysis and
extracts are pushed and its archive is compared byte for byte.
