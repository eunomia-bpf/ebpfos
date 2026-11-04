# Question and compiler change

The preceding [alias prototype](../../../../../../experiments/proto/archive/loops/continuation-input-output-alias/README.md)
passed an externally supplied output object. This experiment uses original
Linux `_kstrtoull`, which passes its own local value to the parser and reads it
only after validating the parser's return and the remaining text. It extracts
that caller, `_parse_integer_fixup_radix`, `_parse_integer`,
`_parse_integer_limit` and the real 256-byte `_ctype` table from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. No whole-image run.

C++ LLVM code in [local_objects.h](local_objects.h) puts fixed scalar local
objects into the saved caller record: the original four-byte radix at byte 48
and eight-byte value at byte 56. Source loads/stores retain their widths.
The saved IR includes a zero-initialization store for the local value; it is
preserved and observed. Lifetime intrinsics become record storage bookkeeping.
The radix helper and parser wrapper are normally inlined, leaving the real
loop body as an independently checked child step.

[cut.cpp](cut.cpp) retains constant record-relative addresses as pointer
expressions of the current checked record argument. It places those expressions
at the dispatcher so they dominate all resumed blocks, rather than spilling
local object addresses as integers. [call_steps.h](call_steps.h) cuts both the
child polling backedge and the successful child-return edge. Phase one waits
for the child, phase two resumes the original caller after the child returns,
and phase three is complete. The caller then executes its original overflow,
empty-input and trailing-text checks, local load and external output store.
The original maximum-character argument remains `2147483647`.

Variants 101/116 preserve local storage; 201/216 add one zero store when phase
two resumes, recreating the initial local value. This does not change the child,
source initialization, source store or input reads. The negative store itself
is compiler-added, not an original source event. [Object comparison](code-comparison.csv)
confirms equal child/observer bodies and different parent bodies. This is a
safe-memory negative control, so admission is expected.

# Setup and results

Twenty-five strings at bases 0/2/8/10/16 make 125 cases. They cover automatic
radix selection, prefixes, empty/invalid text, trailing newline, overflow,
embedded NUL, high bytes and runs of 63/255 digits. `_kstrtoull` itself does
not consume a leading plus; that case correctly rejects. The source-valid
native fixture uses a character array and a separate actual eight-byte output
member. Native original and observed-clone execution also match an arithmetic
reference and the complete input/output/guard state.

Separate native and compiled KVM guests compare ordered input reads, source
stores, actual call arguments, original local loads, source return bits and
external output. Pending entries retain the input and external output.
Returned-phase snapshots require the parsed value in the local object, two
source local stores, no caller load and no final result. Three completed
re-entries per case leave the entire fixture unchanged.

| Form | BPF instructions | JIT bytes | Verifier work | Output/load/store matches | Pending entries |
| --- | ---: | ---: | ---: | ---: | ---: |
| Retain local, one step | 494 | 2,657 | 649 | 125/125 | 4,586 |
| Retain local, sixteen steps | 573 | 2,997 | 703 | 125/125 | 271 |
| Recreate local, one step | 496 | 2,663 | 651 | 83/125 | 4,586 |
| Recreate local, sixteen steps | 575 | 3,003 | 705 | 83/125 | 271 |

All four verifier logs retain limit 1,000,000. Parent/child contracts cover
400/272-byte records and a separate eight-byte output; the parent group uses
the same parent contract. Parent, child, group where present and all four
observers receive named independent checks. Caller storage is 128 bytes,
including its local objects and eight spill words; the child begins at byte
128 and occupies 272 bytes. Steps/groups use zero BPF stack; the byte reader
uses eight. The diagnostic map is 4,784 bytes; the original `_ctype` table
also occupies read-only storage. No total allocation or cycle claim follows.

Native outcomes are 52 successes, 59 `-EINVAL` and 14 `-ERANGE`. Each compiled
form performs 4,833 reads, 302 original stores, 125 calls and 52 local loads.
All 250 correct comparisons preserve their complete streams and outputs.
The two correct forms expose 125 and 20 returned-phase handoffs to the
controller. Groups may consume the returned phase inside an entry; the
20 grouped handoffs include long inputs. All 290 returned snapshots across
the four forms pass. Maximum pending returns fall from 256 to 16.

The negative forms return the correct source status in all 250 cases.
Their 73 error cases per form never read the local value or write the external
output; ten successful zero values are unchanged by recreation. The remaining
42 successes per form load and store zero instead of the parsed nonzero value:
84 expected failures, despite equal input reads, call tuples and both original
local stores. All 500 source returns match, and all 1,500 completed re-entries
preserve their completed state. Zero unexpected errors. Adjacent case, load,
store, handoff, BTF, layout and execution CSVs retain these distinctions.

# Evidence, failures and limits

Raw `results/proto-continuation-caller-local-output-20261012-01/` retains an
incomplete runner setup: controller source was absent; no build or KVM.
Its scratch also retains the inspected `kstrtoull` closure, never compiled or run.
Attempt 02 rejects the reader's missing C `struct` tag. Attempt 03 rejects a
fixed source allocation because ABI cloning inserted a new first block;
LLVM's `isStaticAlloca()` classification was therefore unsuitable at that
stage. The revised prototype checks fixed scalar size and excludes allocation
inside loops. Attempt 04 emits valid IR but BPF assembly rejects the global
`license` sharing its section name. Renaming the symbol to `parser_license`
repairs emission. No guest runs in attempts 01–04. Attempt 05 completes both
KVM guests and extraction. [Attempts](attempts.csv) cites every raw directory.

LLVM/Clang 18.1.3 emits BPF v3; C++ uses libbpf's C API. QEMU 8.2.2 runs KVM
with four virtual CPUs, host CPU and 1,024 MiB. Both guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63. The image is read in place:
SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Frozen source, scoped IR/objects, command/stack logs, native/compiled binary
streams and all verifier logs remain compressed. Expanded scratch is removed
only after publication and exact archive readback. Canonical IR, BTF and images
are never copied.

This measures sequential fixed scalar locals in one real caller. Aggregate or
dynamic locals, recursive calls, escaping aliases, source faults, lifetime,
concurrent resumes, CPU/context retention and a compiled runtime remain open.
Input observations use diagnostic nofault reads, with source addresses held as
integers. No product code or verifier semantics/budget changes are made, and
no new whole-kernel admission/closure count is claimed. Next: move this caller
and child together while retaining the child's caller-local destination.
