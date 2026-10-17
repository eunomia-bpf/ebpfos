# Compiler question and setup

The [relocation prototype](../continuation-local-output-relocation/README.md)
tested one live call moving between slots. This asks whether two live calls
can retain distinct local output objects while sharing the compiled parser.
Only `_kstrtoull`, `_parse_integer_fixup_radix`, `_parse_integer`,
`_parse_integer_limit` and the real `_ctype` table are extracted from canonical
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. No whole-image batch.

C++ LLVM code retains the caller's four-byte radix at byte 48, eight-byte value
at byte 56, original zero initialization and original loads/stores. Ordinary
inlining of the radix helper/wrapper leaves the real loop as an independently
checked child. Each call owns a 128-byte caller record followed by its 272-byte
child record. Parent phase one polls the child, phase two resumes after its
return, and phase three is complete. The original character limit remains
`2147483647`. Local addresses derive from the current checked record argument.

Each call has its own record, immutable input, external output and observation
buffers, in two 4,400-byte regions of one diagnostic map. The compiled entry
selects one region and supplies its record and eight-byte output argument.
Variants 101/116 retain that call's local destination; 201/216 instead pass the
first call's local word to every child. Child/observer bodies match between
correct/negative objects. Earlier global loop-poll counters are removed from
this fixture; source events and per-call entry counts supply the observations.

Eight pairs contain equal-length 63/255-digit successes with different values
and bases, zero values, automatic hexadecimal prefix handling, overflow,
trailing invalid text and empty input. Source-valid native fixtures use character
arrays and separate actual output members. In a separate KVM guest, each original
native call and observation clone matches an arithmetic reference and complete
fixture state. Their private input/output objects have no shared mutable source
state; the read-only `_ctype` table is shared. These isolated native calls supply
the expected per-call results and streams for each compiled interleaving.

The native controller compares four schedules: finish the first call before
starting the second; alternate starting with the first; alternate starting
with the second; run two entries of each call in turn. Completed calls are
skipped until both finish. There are no simultaneous CPUs executing these
entries. After every entry, the whole other 4,400-byte call region must retain
its state, except the exact local-word change of the negative control. Inputs,
outputs, guards and record padding are checked. Actual record addresses remain
stable and differ by 4,400 bytes. Three later completed entries per call must
preserve its completed state and add no source effect.

# Results

| Form | BPF instructions | JIT bytes | Verifier work | States | Wrong outputs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Separate destinations, one step | 537 | 2,877 | 737 | 47 | 0 |
| Separate destinations, sixteen steps | 616 | 3,217 | 773 | 52 | 0 |
| Shared destination, one step | 537 | 2,884 | 722 | 44 | 32 |
| Shared destination, sixteen steps | 616 | 3,224 | 820 | 56 | 32 |

All work limits remain 1,000,000. Parent, child, group where present and all four
observers receive named independent checks. Actual BTF contracts describe the
400/272-byte records and eight-byte outputs. Source steps/groups use zero stack
bytes; the byte reader uses eight. The map occupies 8,816 bytes, plus the original
256-byte read-only `_ctype` table. No cycle or total allocation claim follows.

All 128 correct call comparisons preserve outputs and full read/store/call/load
streams: 22,848 reads, 360 original stores, 128 source calls and 104 original local
loads. All 256 comparisons retain native return values and 45,696 ordered reads.
Per sixteen-call schedule, pending counts are 2,821 single-step or 176 grouped,
maximum 256/16. Scheduling changes neither source work nor these pending counts.

| Schedule, per negative form | Wrong first outputs | Wrong second outputs |
| --- | ---: | ---: |
| First call finishes before second starts | 0 | 5 |
| Alternate, first call starts | 6 | 5 |
| Alternate, second call starts | 0 | 5 |
| Two-entry bursts | 6 | 5 |

Across both negative forms, 40 second-call outputs are wrong because their
local word stays zero. Another 24 first-call outputs become wrong when the
second callee overwrites the first local word after the first child finishes
and before the first caller loads it. Reverse-order execution hides that first-
call failure. All 64 second-child destinations are wrong; 58 visibly change
the other call's word. Six write a value already there. The store observer
compares its actual pointer with the selected call's expected local/output
pointer, detecting those six too. This equality observation executes in the
privileged KVM fixture under ordinary verifier permissions; it does not provide
new pointer authority or change the source store.

Wrong destinations occur while the first caller is not started (3), polling
its child (21), awaiting its original post-return load (24), or complete (16).
[Phase counts](cross-write-phases.csv), [stores](stores.csv),
[loads](local-loads.csv) and [selected entries](selected-entries.csv) retain the
observations. The report checks original local stores in all 25,000 entry rows
using native parsed values and the selected destination, then compares each
later local load/output.
All 25,000 whole-other-call checks and address checks pass, with exactly the
expected negative changes. All 768 completed entries are effect-free. Zero
unexpected errors; builds, both guests and extraction pass on the first attempt.

# Evidence and scope

Raw `results/proto-continuation-interleaved-local-output-20261012-01/` retains
frozen C++/fixture sources, scoped source IR, emitted native/BPF objects,
compiler/stack logs, both KVM commands and serial output, all verifier logs,
complete native/compiled event streams and the full entry table. Adjacent CSVs
are at most 1 MB each. Scratch is removed only after publication and exact archive
readback. No canonical IR, BTF or image is copied.

LLVM/Clang 18.1.3 emits BPF v3; C++ uses libbpf's C API. QEMU 8.2.2 uses KVM,
host CPU, four virtual CPUs and 1,024 MiB. Both guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63. The image is read in place, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.

This measures controlled sequential interleavings of two calls with private
immutable inputs. It does not prove SMP concurrency, IRQ/preemption context,
recursion, escaping aliases, lifetime/reclamation, faults or a compiled runtime.
Source addresses and nofault observations remain diagnostic. No product code,
verifier budget/semantics or whole-kernel admission/closure count changes.
Next: retain two caller-local outputs through nested real parser calls and
execute the outer caller's original width/range check.
