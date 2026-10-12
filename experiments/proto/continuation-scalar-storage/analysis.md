# Original-width saved values in the real parser

All 496 comparisons match separately executed Linux, including signed results,
complete outputs and ordered reads, stores, call arguments and local loads.
The compact record changes only transport of carried loop values. This is the
final storage refinement; it does not answer admission of the nofault hub.

Only the named `kstrtoll` closure and `_ctype` initializer are extracted from
canonical IR in place. Original `kstrtoll`, `_kstrtoull` and
`_parse_integer_limit` bodies remain, with the preceding shared child storage
and required-field initialization. The original source reads, radix and local
initialization, sign and overflow checks, arithmetic and 64-bit output remain.

`scalar_storage.h` records each carried SSA value's original integer width
before demotion. It assigns naturally aligned byte offsets, uses 8/32/64-bit
storage here (one-bit predicates use eight bits), and rounds the final record
to eight-byte alignment. Pointer transport and the seven header words remain
64 bits. Narrow loads zero-extend into the existing transport operations;
the original truncations and signed source operations reconstruct the source
value. Narrow stores truncate only the transport representation. Non-scalar,
volatile and atomic transport are unsupported. Both controls use byte-addressed
records, so the measured difference is width and layout rather than addressing
syntax. Fourteen of the 27 carried values narrow; loop storage falls
272→232 bytes, inner storage 400→360, whole call 536→496.

| Storage | Steps/entry | BPF instructions | JIT bytes | Verifier instructions |
|---|---:|---:|---:|---:|
| Eight-byte cells | 1 | 607 | 3,142 | 819 |
| Eight-byte cells | 16 | 686 | 3,482 | 917 |
| Original scalar widths | 1 | 585 | 3,007 | 792 |
| Original scalar widths | 16 | 664 | 3,347 | 890 |

The loop body alone changes in paired ELF objects; caller, observer, group and
entry bodies remain byte-identical. Two real outer-to-inner call sites remain.
Independent BTF records and verifier checks report the actual record sizes and
field offsets/widths. Both parents' own storage remains 136/128 bytes, output
arguments eight bytes, and initialization two phase stores plus five argument
stores per invocation. The diagnostic map stays 7,352 bytes. No cycle or
whole-image admission gain is measured. Stock budgets remain unchanged,
including the one-million-instruction work limit; no bytecode rewrite occurs.

Native KVM runs extracted original Linux separately, with an observed clone
checked against its input/output/guard images. The 62 inputs cover both signs,
integer limits and overflow, four radices, malformed endings and long zeros.
Native outcomes remain 27 successes, 23 `-ERANGE` and twelve `-EINVAL`.
Four compiled forms each run all inputs forward then backward, reusing child
storage without clearing it. Of 496 calls, 492 retain prior child data. All
36,120 reads, 2,056 source stores, 992 call tuples and 704 local loads match.
All 20,428 entry observations and 1,488 completed re-entries pass with zero
unexpected errors. Python compares saved streams; it does not execute BPF.

Attempt 01 was interrupted after initial shaping, before KVM. Attempt 02
completed both guests successfully while its tool session disappeared during
user steering. Attempt 03 was launched before that completion was recovered;
it repeats the same compiler and corpus and also passes. Tables use attempt
03 only; the repeat does not expand coverage. The report initially assumed
parent machine bodies changed along with record bounds; actual ELF comparison
showed only the loop body changes, and extraction now checks that result.

All three raw directories are cited here:
`results/proto-continuation-scalar-storage-20261012-01/`,
`results/proto-continuation-scalar-storage-20261012-02/`, and
`results/proto-continuation-scalar-storage-20261012-03/`.
They retain compressed sources, commands, LLVM/ELF, native and compiled guest
logs and source-event streams. Each adjacent CSV is under 1 MB. Private build
files are compressed, read back and removed only after publication is pushed.

Clang/LLVM 18.1.3, BPF v3, canonical static libbpf, QEMU 8.2.2/KVM with host
CPU, four vCPUs and 1 GB. Both guests use the existing image in place, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3. No canonical IR, BTF
or image copy and no whole-image batch.

This is a fixed private-record experiment on a pure parser. Typed input
lifetime, faults, escaping aliases, unknown callees, recursive and concurrent
entry remain open. Source widths cannot be inferred from the final output
width. The next prototype applies loop splitting to the real nofault copy;
its partial stores and page-fault-disable lifetime must remain source effects.
