# Two nested local objects and the original unsigned range check

All 88 comparisons of the correct compiled forms match separately executed
Linux, including the full histories of both 64-bit locals. Premature narrowing
also admits but loses 34 range errors and overwrites the requested outputs.
This answers the recorded question following the interleaved-call prototype;
that earlier experiment had one caller-local value per independent call and
no outer width check.

The input is the named `kstrtouint` closure extracted from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, including `_ctype`'s
initializer. No canonical IR, BTF or kernel image was copied. C++ LLVM code
inlines only the ordinary prefix, radix and parser wrappers. It retains real
`kstrtouint`, `_kstrtoull` and `_parse_integer_limit` bodies as three separate
global functions. Each polling backedge returns pending; each completed child
call also returns pending before the caller's original result use.

The outer record occupies 104 bytes, followed by the inner caller's 128 bytes
and the loop's 272 bytes. The outer 64-bit local lies at byte 48; the inner
64-bit local at byte 160. Both original zero stores remain. Each child receives
its actual caller-local output as a separate bounded pointer argument, derived
from the current checked record. Original writable pointers are not serialized
as integers. The loop's original fourth argument remains `INT_MAX`. Error
results are reconstructed as original 32-bit integers before source checks.

Actual ELF/BTF reports and named verifier checks establish independently
verified bounds of 504/400/272 bytes for the three records and 4/8/8 bytes for
their output arguments. The outer source still compares the complete 64-bit
local with `UINT_MAX`, then performs its original four-byte store. A neighboring
four-byte marker and surrounding eight-byte guards detect wider writes.

The negative control changes only compiler-generated transport: after the
inner call returns, it truncates the outer local to 32 bits and extends it back
to 64 bits. The original source check remains. All observer, child, inner,
group and entry function bodies are byte-identical across correct/negative
pairs; the outer body gains four BPF instructions and sixteen JIT bytes.

| Form | Steps/entry | BPF slots | JIT bytes | Processed instructions | Native matches |
|---|---:|---:|---:|---:|---:|
| Preserve both full values | 1 | 673 | 3,646 | 836 | 44/44 |
| Preserve both full values | 16 | 752 | 3,986 | 921 | 44/44 |
| Narrow before range check | 1 | 677 | 3,662 | 840 | 27/44 |
| Narrow before range check | 16 | 756 | 4,002 | 925 | 27/44 |

The work limit remains 1,000,000 instructions. The fixture data map is 7,344
bytes; the separate read-only character table is 256 bytes. The loop and inner
caller use zero backend stack bytes; the outer caller and byte observer use
eight each. These costs include observation code and are not runtime timing
or product compiler measurements.

Forty-four inputs cover `UINT_MAX` and neighboring values, `ULLONG_MAX` and
its overflow, leading plus/newline, decimal/hex/octal/binary, malformed endings,
and 255-character leading-zero inputs. Native results are sixteen successes,
twenty `-ERANGE` and eight `-EINVAL`. Seventeen range failures fit in 64 bits
but exceed 32 bits. Each negative form incorrectly accepts exactly those
seventeen; for example `4294967296` becomes success with output zero.
Errors from parsing or 64-bit overflow remain unchanged.

The native guest executes the extracted original Linux code as a standalone
executable and separately executes its observed clone. Their complete input,
output and guard images agree. The observed clone supplies the ordered reads,
64-/32-bit stores, two levels of call arguments and original local loads.
The correct BPF forms preserve 5,626 reads, 362 stores, 176 call tuples and
132 local loads. Negative forms preserve every original 64-bit store, inner
local load, read and call argument but alter 34 outer loads and add 34 final
four-byte stores. Python compares these streams and entry observations;
it does not execute or interpret BPF instructions.

The one-step forms use 2,756 source entries each; sixteen-step forms use 196.
All 6,432 entries check source input, output guards, frame padding and expected
source effects. There are 88 outer and 106 inner returned-phase snapshots;
groups can consume handoffs within one entry. All 528 completed re-entries
leave the entire saved state and diagnostics unchanged after resetting the
entry's read-event count. Zero unexpected errors; both first builds, both
KVM guests and extraction pass.

Raw evidence is compressed under
`results/proto-continuation-nested-local-output-20261012-01/`: frozen compiler
and controller sources, extracted closure, commands, emitted LLVM/ELF,
separate `native/` and `compiled/` outputs, verifier logs and full event/entry
streams. The CSV files here retain counts, failures, layouts and selected
entries; each is below 1 MB. Expanded private build files are archived and
read back before removal after this analysis and its extracts are pushed.

Clang/LLVM is 18.1.3, BPF target v3; libbpf is canonical `libbpf-current-cc0b.a`.
Both QEMU 8.2.2 guests use KVM, host CPU, four vCPUs and 1 GB. Both use the
same image in place, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
reporting Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0.
No verifier budgets, verifier code or bytecode were changed for this experiment.

This is a small fixed-local, pure-parser test. Source byte observations use
the stock probe-read helper and a diagnostic saved input address; typed input
lifetime and actual source faults remain open. Sequential test-run entries do
not establish SMP, interrupt context, recursion or compiled task switching.
The full source closure's original unsplit admission is not remeasured here.
The result supports retaining live scalar objects and widths across nested
calls; it is not a proof for general Linux stack objects.
