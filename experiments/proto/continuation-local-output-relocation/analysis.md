# Compiler question and setup

The [preceding prototype](../continuation-caller-local-output/README.md)
retained original `_kstrtoull` locals through a suspended child return at a
fixed address. This asks whether its live child destination follows a moved
record. Only that caller, radix helper, parser wrapper, `_parse_integer_limit`
and the real `_ctype` table are extracted from the canonical
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. No whole-image batch.

The C++ transformation retains the original local radix at byte 48 and value
at byte 56, including the source IR's zero initialization. Source helpers are
normally inlined around a separately verified real parser child. The caller
uses 128 bytes; its child starts at byte 128 and uses 272, total 400. Constant
local addresses are formed from the current checked record argument, without
recovering a write pointer from an integer field. Parent phase one polls the
child; phase two resumes after its return; phase three is complete.

[shape.cpp](shape.cpp) selects either 512-byte record slot in one map and reports
its actual address. Variants 101/116 pass the current caller-local destination;
201/216 pass the original slot-zero local word instead. Child and observer
bodies match between correct/negative objects. Source arithmetic, reads, stores,
return tests and the original `2147483647` character limit are retained.

The C++ controller compares three schedules per loaded form: no move; one move
at the first externally visible child-pending phase; one move at the first
returned phase. If the selected phase is never exposed, that call stays fixed.
At a move, it copies exactly 400 bytes, compares the copy, marks old phase 99,
marks the old local word with the sentinel and selects slot one. Both slots
remain allocated. Each later entry checks the real address difference, the
whole inactive 512-byte slot and both slots' padding. This is native orchestration
of compiled BPF entries, not a compiled copying/runtime implementation.

Twenty-five strings at five bases give 125 native cases and 1,500 compiled
comparisons. Original native Linux IR and an observation clone run separately
in a KVM guest and match an arithmetic reference and complete fixture state.
The compiled guest compares returns, output, ordered input reads, original
stores, call arguments and original caller-local loads. Native storage is a
character array and a separate actual eight-byte output member. Store observations
also record current/original local words. Marking the retired word exposes a
wrong destination even when the parser computes zero. Three completed entries
per comparison must preserve the entire fixture.

# Measured results

| Form | BPF instructions | JIT bytes | Verifier work | States | Wrong outputs | Stale local stores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current destination, one step | 511 | 2,768 | 661 | 40 | 0 | 0 |
| Current destination, sixteen steps | 590 | 3,108 | 753 | 51 | 0 | 0 |
| Original destination, one step | 511 | 2,775 | 672 | 41 | 42 | 101 |
| Original destination, sixteen steps | 590 | 3,115 | 740 | 49 | 12 | 31 |

All work limits remain 1,000,000. Parent/child/group and all four observers
receive named independent checks. BTF contracts cover 400/272-byte records and
eight-byte output arguments. Steps/groups use zero stack bytes; the byte reader
uses eight. The diagnostic map is 4,912 bytes, plus the original read-only
256-byte `_ctype` table. Code size and verifier work are measurements, not a
cycle or total allocation claim.

All 750 correct comparisons preserve outputs and complete effect streams,
including 28,998 reads, 1,812 source stores, 750 calls and 312 local loads.
Correct forms make 277 moves; all forms together make 554: 264 during the child
and 290 after its return. Every observed address delta is 512 bytes. Pending
counts stay equal to fixed placement: per schedule/form 4,586 single-step or
271 grouped returns, maximum 256/16. All 870 returned-phase snapshots pass.

Negative fixed and after-return schedules match native Linux. During-child
moves leave 132 live destinations in the old slot. Their child store values
remain correct, but they overwrite the marked retired word and leave the
current local word zero. This produces 54 wrong nonzero-success outputs and
loads. The other 78 stale stores still preserve external output: 63 calls return
source errors, and 15 succeed with zero. Thus matching final output alone also
misses some stale writes. All 1,500 return values and 57,996 ordered input reads
match. All 4,500 completed entries are effect-free. Each of 35,142 entries passes
its address check and whole inactive-slot check; negative checks require exactly
the known stale local-word change. Zero unexpected errors. Adjacent CSVs retain
per-schedule counts, copy/address checks, stores, loads, BTF and case results.

# Evidence and failures

Raw `results/proto-continuation-local-output-relocation-20261012-01/` stops on
controller nested-loop indentation; no guest. Attempt 02 runs 125 native cases
but its first BPF load rejects at 302 processed instructions: the diagnostic
store observer reloads the selector after checking it, losing the scalar bound.
Attempt 03 keeps that checked SSA value and verifies the observer, then rejects
at 335: the byte observer subtracts a known map pointer from an integer source
address. Neither attempt executes a BPF entry. Attempt 04 restores the observer's
saved integer input base and completes both guests. That field in the retained
old slot remains unchanged; input objects do not move. Native streams in
attempts 02/03/04 are identical. No source access or verifier rule is changed
by the diagnostic repairs.

The first report wrongly assumed every source function's retry bytes would
match. One single-step parent swaps register materializations of offsets 56/128,
changing six instructions with unchanged size. The corrected [retry extract](retry-code.csv)
records actual equality; the failed report is retained. Report repair uses the
same completed KVM output. It does not rerun guests or claim byte identity there.

LLVM/Clang 18.1.3 emits BPF v3; libbpf's C API loads it. QEMU 8.2.2 runs KVM with
host CPU, four virtual CPUs and 1,024 MiB. Both guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. The image is read in place, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Frozen sources, scoped IR/objects, native and compiled streams, command/stack
logs and raw verifier failures remain compressed. Scratch is removed only after
publication and exact archive readback; no canonical IR, BTF or image is copied.

This establishes one sequential move between two live slots, not reclamation,
repeated moves, arbitrary escaping aliases, aggregate/dynamic locals, recursion,
concurrent resumes or CPU/context retention. Integer source addresses and
nofault observations remain diagnostic; typed input lifetime and a compiled
runtime are open. No product code, verifier budget/semantics or whole-kernel
admission/closure count changes. Next: interleave two suspended parser calls
with distinct caller-local output objects.
