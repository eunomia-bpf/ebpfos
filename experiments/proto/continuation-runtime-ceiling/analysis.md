# A checked scalar ceiling admits without source truncation

Raw attempts: `results/proto-continuation-runtime-ceiling-20261012-01/` and
`results/proto-continuation-runtime-ceiling-20261012-02/`. Attempt one shapes
both objects but its controller build fails under `-Werror` for misleading
indentation in the invalid-ceiling loop. No guest runs. Explicit braces repair
the controller; attempt two passes builds, both guests and extraction. Actual
executable sections match between attempts. Frozen sources, selected IR,
objects, commands, complete read streams and verifier/guest logs remain
compressed. Scratch is archived and read back before removal, after push.
The inherited unused-main warning and nonfatal libbpf token diagnostic remain raw.

This follows [constant handoff ceilings](../continuation-global-handoff-bounds/README.md).
No earlier prototype README measures this field-derived ceiling for the cut
Linux loop. Historical source selection stays `strpbrk`, WK rank 20 with
12,263 recorded compiled callers in `wk-20261011T175901Z`. Only the named leaf
is extracted from canonical IR read in place; no whole-image run or product
admission gain is measured.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ with the
libbpf C API and canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM with
four CPUs and 1 GiB. Both fresh guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0, October 3. Image SHA-256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates the newer typed-store
and global-argument extension image. Verifier semantics, limits and kernel
code are unchanged.

The C++ wrapper loads a 64-bit ceiling once from its scalar field at byte
25,664. Unsigned comparisons require 1–128 before truncation to the 32-bit
loop counter type. Invalid configuration returns 5 before any helper call or
store. A register retains the accepted ceiling across the global handoff
calls. The loop returns on source completion or yields pending after exactly
that many calls. It never substitutes a source exit for pending work. This
range check belongs to the diagnostic entry's batch-size contract; it is not
a runtime validation of Linux source data or a source iteration cap.

The global helper, step, reader and aligned ten-word copy remain independently
verified by name in every complete log. Step/copy retain nullable 80-byte
argument bounds. There are two compiled objects, with five function definitions
each; the BTF CSVs repeat their interfaces and 36 record-field rows for each
of six loaded instances. Object 1000 is unchanged across its five selected
ceiling values; it is not five specialized compilations.

| Form | Loaded slots | JIT bytes | Processed instructions | Total/peak states |
|---|---:|---:|---:|---:|
| Constant 128 | 282 | 1,431 | 2,329 | 54/45 |
| Dynamic 1–128 | 290 | 1,473 | 2,592 | 61/40 |

The work limit stays 1,000,000. All five dynamic loads give the same sizes and
work. `bpf_prog_info` supplies loaded sizes and full logs supply work/states.
The 1,936-byte helper text is identical between both forms; the entry grows
176→240 bytes. LLVM reports zero local stack for entry/step/copy and eight
bytes for handoff/reader. Two record values stay 80 bytes; source/diagnostic
storage grows by only the eight-byte ceiling to 25,672. Map values total
25,832 bytes, excluding map overhead. No timing or cycle result is measured.

Fresh native execution compares original and observed Linux on 1,961 inputs.
All six loaded instances match 11,766 pointer results, both unchanged arrays
and every event in 2,781,420 ordered reads. Each completes 458,425 handoffs
and 464,308 inner calls. The dynamic ceiling stays unchanged across the call.

| Dynamic ceiling | Outer entries* | Pending returns |
|---|---:|---:|
| 1 | 464,308 | 458,425 |
| 8 | 62,773 | 56,890 |
| 32 | 19,984 | 14,101 |
| 127 | 9,388 | 3,505 |
| 128 | 9,325 | 3,442 |

*Includes two completed/invalid re-entry controls per input. Constant 128
matches every corresponding dynamic-128 row. Input 1832 completes 261,631
handoffs and 261,634 reads in every instance. NULL accept is tested only with
the two source-valid empty inputs. All 2,774,082 executing-address comparisons,
2,785,848 selector checks, 575,103 inactive-phase checks and 539,805 last-copy
comparisons pass, as do pending sentinels and completed/invalid re-entry.
Intermediate records are overwritten and not individually byte-compared.

All 150 guard controls pass: six raw ceilings crossed with phases 0/1/2/3/99
in each of five dynamic instances. Values are 0, 129, 2^32, 2^32+8, 2^63 and
2^64−1. Whole source/diagnostic and both record values stay byte-for-byte equal;
status is 5 and test-run errors are zero. This includes refusal before a valid
low-bit value could be mistaken for eight calls. These additional entries
are counted separately from the source-case table.

Source observations still use stock `bpf_probe_read_kernel`, not typed direct
kernel loads. Native code initializes maps, resets diagnostics and invokes
resumes without rewriting records between them. The ceiling stays fixed within
each tested source call; changing it between resumes remains unmeasured.
Typed source authority/lifetime, fault semantics, CPU/context retention,
concurrent switching and a completely compiled runtime remain open. Matching
finite cases do not prove arbitrary Linux loops or general memory safety.
