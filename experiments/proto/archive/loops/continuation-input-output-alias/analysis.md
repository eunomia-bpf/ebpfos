# Measured compiler question

The previous [output-store prototype](../continuation-output-store/README.md)
used an output object separate from the input. This experiment asks whether
its generic caller/callee step transformation also preserves source aliasing.
It retains the original `_parse_integer` call to `_parse_integer_limit`, source
arithmetic, byte tests, output store and original `2147483647` maximum-character
argument. Only this two-function closure is extracted from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`; no whole-image batch runs.

The C++ transformation in [shape.cpp](shape.cpp), [call_steps.h](call_steps.h)
and [cut.cpp](cut.cpp) carries the eight-byte output object as a separate typed
pointer argument of every source step and group. The child writes through
that pointer after the original loop finishes. Its address is not recovered
from an integer record field. The caller's own record occupies 72 bytes and
its child occupies the following 272 bytes, totaling 344. The fourth source
argument occupies child word six, with spills starting at word seven.

Variants 101/116 preserve the output pointer. Variants 201/216 change only
the parent-to-child output argument to point to the diagnostic separate output
word. They retain the child body, source reads, source store instruction and
completion guard. The [object comparison](code-comparison.csv) confirms equal
child and observer bodies and different parent bodies, all global with default
ELF visibility. The wrong destination remains a valid bounded object: this is
a semantic negative control, not an expected memory-safety rejection.

# Setup and source-valid oracle

Thirteen strings, four bases and five output placements produce 260 cases:
separate output, first input word, word containing the first NUL, word before
the text, and a word after the NUL word. Strings include empty and invalid
prefixes, overflow, embedded NUL, a high byte and runs of 63/255 ones. Some
short inputs place the first-word and NUL-word outputs at the same address;
these are reported placements, not five distinct addresses per case.

The backing input area consists of 128 live eight-byte `Output` objects,
initialized by their actual word members. Text begins eight bytes into the
character representation of the whole array. The native parser receives that
character pointer and the address of an actual word member. Character access
may alias the word; no narrow integer pointer is cast over a wider integer
array. This avoids the invalid native-oracle case documented in the
[existing alias lesson](../../../../../archive/lessons/native-word-array-alias-oracle.md).

A separate native KVM guest runs the original Linux functions and a clone
observing their reads, store and call arguments. Their entire memory states
also match a small arithmetic reference. The compiled guest receives those
native records and runs all four admitted BPF forms through the kernel JIT.
Each comparison includes the 1,024-byte input image, requested output word,
separate output word, two guards, ordered input bytes, the source store value,
actual written word, requested word after the store and original call tuple.
The physical source output pointer stays typed in observer calls.

Pending entries must preserve the full initial input image and both output
locations. After completion, three further parent entries must preserve the
entire record and fixture, with no new read or store. Entries are sequential;
there is no concurrent mutation or replacement.

# Results

| Form | BPF instructions | JIT bytes | Verifier work | Native memory matches | Pending entries |
| --- | ---: | ---: | ---: | ---: | ---: |
| Preserve pointer, one step | 418 | 2,324 | 550 | 260/260 | 7,580 |
| Preserve pointer, sixteen steps | 497 | 2,664 | 619 | 260/260 | 420 |
| Redirect pointer, one step | 418 | 2,327 | 541 | 52/260 | 7,580 |
| Redirect pointer, sixteen steps | 497 | 2,667 | 620 | 52/260 | 420 |

All verifier logs retain the 1,000,000 work limit. Maximum states per instruction
is one; total/peak states are 30 for single steps and 39 for groups. The actual
BTF contracts admit the parent with 344-byte record and eight-byte output,
the child with 272-byte record and eight-byte output, and the sixteen-step
parent group with the parent contract. Each is independently checked, as are
all three observers. [BTF fields](btf-fields.csv), [functions](functions.csv),
[layouts](frame-layout.csv) and [measurements](measurements.csv) retain the
small extracted data. Source steps/groups use zero BPF stack bytes; the byte
reader uses eight. The fixture map occupies 4,712 bytes.

Native Linux performs 7,840 ordered byte reads, 260 stores and 260 source calls;
55 cases report overflow. Of its 208 outputs within the input area, 100 overlap
bytes actually read. The remaining 108 still require the correct destination.
Across both correct forms, all 520 numeric returns, full images, output values,
read sequences, stores and call tuples match. This includes 200 comparisons
whose output overlaps bytes actually read. Each compiled form performs exactly
7,840 reads, 260 stores and 260 calls, followed by 780 effect-free completed
entries. Maximum pending entries fall from 255 to 15 with sixteen steps.
No pending entry changes the source memory before its final store.

Both negative forms match the 52 separate-output cases each. Their other 416
comparisons leave the requested word and input image unchanged and write the
correct source value into the separate word instead. Nevertheless, all 1,040
numeric returns and ordered read/call streams match native Linux. Store value
and actual written value match too; the requested destination word exposes
the error. Every full image is compared, not a hash or final return alone.
[Store rows](stores.csv) and four per-variant case CSVs retain these distinctions.
All guards and completed re-entries pass; zero unexpected errors.

# Evidence and limits

Attempt 01, `results/proto-continuation-input-output-alias-20261012-01/`, fails
controller compilation because of misleading indentation in the case generator.
Neither guest runs. Attempt 02, `results/proto-continuation-input-output-alias-20261012-02/`, fixes that formatting and completes both guests and the extraction.
[Attempts](attempts.csv) includes both. Raw compressed evidence contains frozen
compiler/fixture sources, extracted source IR, native and BPF objects, compiler
and stack logs, QEMU commands/serial output, all four verifier logs, full native
and compiled memory images and ordered effect streams. The local raw scratch
archives are read back exactly before their expanded files are removed after
publication. No canonical IR, BTF or kernel image is copied.

LLVM/Clang 18.1.3 emits BPF v3; the controller uses the libbpf C API. QEMU 8.2.2
runs KVM with host CPU, four virtual CPUs and 1,024 MiB. Both guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63. The read-in-place image SHA-256 is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
No verifier budget or semantics changes are made by this prototype.

This measures sequential callers and externally supplied aligned output words.
It does not prove arbitrary pointer aliasing, source faults, input lifetime,
concurrent resumes, typed input access or caller-local object retention. Input
reads remain diagnostic nofault reads; their address is held as an integer,
so a full typed-memory compiler implementation remains open. Cycles are not
measured. This changes no product code and claims no new whole-kernel closure.

The next distinct question is retaining a caller-local output object through
its suspended real callee and then executing the caller's original load.
