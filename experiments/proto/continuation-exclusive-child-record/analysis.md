# Sharing child storage without merging source calls

All 248 compiled comparisons match separately executed Linux. Sharing the
record saves 400 bytes, while the original sign checks, range failures and
both emitted call sites remain. This answers the question recorded after the
nested-local-output prototype. The earlier branch-loop toy measured merged
calls; this experiment measures storage allocation for two retained real calls.

Only the `kstrtoll` closure and `_ctype` initializer are extracted from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. C++ LLVM code inlines
the ordinary prefix, radix and parser wrappers, then retains `kstrtoll`,
`_kstrtoull` and `_parse_integer_limit` as three separate global functions.
The original 64-bit locals, initialization, loads, stores, sign application,
range checks and 32-bit error results remain. The loop's original fourth
argument remains `INT_MAX`. Each writable output is a separate checked
pointer argument; local addresses derive from the current record.

Before inserting polling loops, the compiler uses LLVM's conservative
`isPotentiallyReachable` query on the original caller graph. It permits a
shared record only for the same callee and when neither site can reach the
other. Uncertain reachability keeps records separate. Here both queries are
false: one source invocation takes either the negative branch or the positive
branch. The compiler assigns one storage offset to both sites. Each site
retains its own pending/returned phases and source continuation. This changes
record placement, not call arithmetic, control flow or source memory effects.

The caller owns 136 bytes. Each inner invocation needs 128 bytes plus its
272-byte parser-loop record. Separate sites receive offsets 136 and 536,
total 936 bytes. Shared sites both receive offset 136, total 536. The outer
local stays at offset 48. The inner local lies at offset 192 or 592 in the
separate form and 192 in the shared form. The complete active child is
initialized by its call site; inactive storage begins filled with a marker.

Actual ELF relocations retain two `parser_outer`→`parser_inner` calls and one
inner→loop call in every object. Actual BTF and named verifier checks retain
independent record bounds of 936/536, 400 and 272 bytes, with eight-byte output
bounds. All child, inner, observer, group and entry bodies are byte-identical
between matched pairs. The outer body loses one BPF instruction. There is no
bytecode rewriting, verifier change or raised budget.

| Storage | Steps/entry | Record bytes | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|---:|
| Separate | 1 | 936 | 746 | 4,074 | 922 |
| Separate | 16 | 936 | 825 | 4,414 | 1,011 |
| Shared | 1 | 536 | 745 | 4,067 | 921 |
| Shared | 16 | 536 | 824 | 4,407 | 1,019 |

The work limit remains 1,000,000 instructions. This is a 400-byte reduction
in the compiled record requirement; the diagnostic data map stays 7,352 bytes
in all forms, with a fixed 1,024-byte record area and reporting space. The
character table is a separate 256-byte map. Inner/loop functions use zero
backend stack bytes; the outer caller and byte observer use eight each.
The sixteen-step verifier count rises by eight despite smaller storage and
code. These observations support no cycle or load-time claim.

Sixty-two inputs exercise thirty-one executions of each source branch.
They cover `LLONG_MAX`, `LLONG_MIN`, neighboring values, `ULLONG_MAX`, unsigned
overflow, negative zero, plus signs, newline, four radices, malformed inputs
and 255-character leading-zero numbers. Original native Linux returns
27 successes, 23 `-ERANGE` and 12 `-EINVAL`. Signed output bit patterns are
compared across all eight bytes. Negative values retain the source's unsigned
negation before its signed range test, including the minimum signed value.

The native KVM guest runs the extracted original code as a standalone
executable and its observed clone separately. Their complete input/output/
guard images agree. The observed clone records ordered reads, source stores,
two caller levels' argument tuples and original local loads. All compiled
forms together preserve 18,060 reads, 1,028 stores, 496 call tuples and
352 local loads. Each invocation observes exactly one selected outer call
and one loop call. Python compares these effects and entry observations;
it does not interpret BPF or substitute for Linux execution.

One-step forms use 4,414 source entries each; sixteen-step forms use 321.
Maximum pending counts are 257 and sixteen. All 10,214 entries check source
input, output markers, unused frame padding and expected local values. The
separate forms perform 5,107 full 400-byte inactive-record checks: none changes.
There are 124 outer and 154 inner returned-phase snapshots. All 744 completed
re-entries leave the entire state and diagnostics unchanged after resetting
the per-entry read-event count. Both first builds, both KVM guests and
extraction pass, with zero unexpected errors.

Compressed evidence is under
`results/proto-continuation-exclusive-child-record-20261012-01/`: frozen C++
compiler/controller and headers, named extracted IR, commands, emitted LLVM/
ELF, native and compiled streams, full entry traces and verifier logs.
Adjacent CSVs retain key counts, actual calls, layouts, source effects and
selected entries; each is below 1 MB. Expanded private build files are
archived and read back before removal after publication.

Compiler: Clang/LLVM 18.1.3, BPF v3, canonical `libbpf-current-cc0b.a`.
Both QEMU 8.2.2 guests use KVM, host CPU, four vCPUs and 1 GB. The same kernel
image is used in place, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
reporting Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0.
Canonical IR, BTF and images are not copied; no whole-image batch is run.

This establishes storage sharing for these mutually exclusive real call
sites under sequential test-run entries. It does not establish sharing for
reachable sites, recursive/interrupt re-entry, concurrent invocations or
escaping references. Source byte observations use the stock probe-read helper
and a diagnostic input address; typed source lifetime and real faults remain
open. Fresh caller records are used for each case. Minimal child initialization
and reuse across successive invocations are the next separate question.
