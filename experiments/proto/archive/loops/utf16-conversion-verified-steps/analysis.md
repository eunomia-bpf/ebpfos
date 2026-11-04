# Preserve ignored-input progress and partial multibyte output

`results/proto-utf16-conversion-20261013-05/` retains compressed frozen sources,
the unchanged shared cut, scoped extraction, derived objects, commands and
separate native/eBPF KVM reports. Both four-vCPU, 1-GiB guests finish with zero
status. All 1,976 original and observed native calls match an independent
converter model in length and full output bytes. Fresh state separates the
original and observed calls. All 3,952 compiled comparisons preserve **255,416
ordered reads**, **122,008 writes**, full output and all input/table/guard bytes,
zero errors. Every pending prefix reproduces native writes even in the middle
of a multibyte character; final length remains unpublished. Done and invalid
phases leave storage unchanged. [Measurements](measurements.csv).

WK `140427Z` records this verifier-limit body on 841 overlapping BusyBox paths.
The private unsplit form likewise rejects its 8,193-jump sequence, after 49,197
processed instructions and 740 states. Step/group admit after 804/867 instructions
and 46/54 states, with named independent checks for the primitive, group,
reader, writer and outlined byte store. The limit stays 1,000,000. Their
549/612 BPF slots produce 3,088/3,373 JIT bytes. Both retain 62 full-width spills
in 544 bytes; the 200,800-byte map also holds source bytes/history. No timing
or different carried-state encoding is measured. [Priority](priority.csv).

The README records all four exact edges, source PHIs and required retained
state. A native-history parser checks UTF16 byte order, peeks, source table
mask/shift/value reads, UTF8 bytes and every store address. It recovers
27,144/4,868/33,160/14,988 completed-character/ignored-input/width/continuation
edges and independently reconstructs the two forms' pending phase counts.
Its output reconstruction also matches every raw native buffer.
[Native histories](native-edges.csv), [boundaries](boundaries.csv).

There are 936 short-input plans, 208 negative-output-capacity plans, 64
nonpositive-count guard plans and 768 longer-input plans. Coverage includes
288 character-capacity overflows, 152 incomplete pairs, 248 lone-low-surrogate
and 328 malformed-high histories, 344 valid-pair histories and 452 histories
with continuation cuts. Forty-eight NULL-argument guards touch no source bytes.
There are 192 plans with 257 input units; the largest call returns pending
1,027 times in the single-step form. Maximum signed input counts are backed
by a NUL terminator; no huge buffer or source cap is substituted. Categories
overlap. The retained helper's `-EILSEQ` route is not exercised by these valid
16-bit units/pairs. [Coverage](coverage.csv).

`results/proto-utf16-conversion-inspect-20261013/` retains successful host-only
scope/layout inspection. Attempt `-01/` fails before KVM because the diagnostic
layout edit accidentally truncated its C++ lambda. Attempt `-02/` completes
native but finite admission rejects the private output writer after 751
instructions: its guard narrows a relative temporary while the map addition
uses an unbounded offset. Attempt `-03/` rewrites the relative expression but
Clang emits the same lost correspondence and the same refusal. Attempt `-04/`
outlines the store behind a bounded-index argument; debug cleanup mistakenly
removes that added function's description, so libbpf returns `-ENOENT` while
relocating both objects, with empty verifier logs. Attempt `-05/` preserves
that C function's existing BTF info and completes both guests. All failures
remain compressed and receive no compiled-execution credit. [Attempts](attempts.csv).

The original `utf32_to_utf8` call remains native; only observed/split forms
inline it. Its original 224-byte constant table supplies both transports.
The fifth initial argument is staged separately in private map data and
captured once; all saved values use the unchanged generic cut. The writer
repair affects only private bounded storage, not source conversion, output
capacity, loop cuts or verifier semantics. Existing lessons record the
[checked-operand recurrence](../../../../archive/lessons/px2-guarded-count-range-lost-before-loop.md)
and [function-info recurrence](../../../../archive/lessons/unnamed-btf-function-parameters.md).

LLVM/Clang 18.1.3 and QEMU 8.2.2 use the existing GCC 13.3.0 Linux #63 dirty
diagnostic image, distinct from WK's L1 context. Unrelated module assembly is
removed during scoped reduction; selected code has no assembly. Verifier/JIT
semantics and budgets stay unchanged. Buffer authority/lifetime, aliasing,
concurrency and compiled re-entry remain open. No product change, native-set
entry or KOperation, whole-image batch, or original WK admission gain.
