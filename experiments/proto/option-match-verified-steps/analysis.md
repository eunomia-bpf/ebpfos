# Four-loop option matcher result

Raw: `results/proto-option-match-verified-steps-20261012-01/`. Frozen sources,
shared generic C++ cut, selected IR, native/BPF objects, native disassembly,
commands, stack reports, complete byte-read streams, verifier and guest logs
remain compressed. One native KVM guest and one separate BPF KVM guest ran;
both controllers returned zero. Expanded work is archived and checked before
removal, after this analysis and its CSVs are pushed.

The [fixed priority list](../integer-parser-verified-steps/priority.csv) ranks
`parse_option_str` nineteenth: WK `20261011T175901Z`, ID 20421, loop-bound
cluster, 12,263 overlapping compiled callers. Existing prototype READMEs did
not measure this root and its two real callees together. This question is
preserving the option length and the distinct comparison/scan positions in
one cut closure. Other blockers remain; this earns no isolated image-function
admission credit. The source is the named recursive extraction from durable
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`, read in place. The
later prepared WK module is pruned; its pipeline is not measured here.

The actual IR first reads the list's initial byte. Only a nonzero byte enters
`strlen`, whose result is hoisted before the token loop. Each token calls
`strncmp` with that saved length. Equal prefixes advance the list pointer
by the option length and test the following byte for NUL or comma. A failed
boundary starts the comma scan from this advanced position; a mismatched
prefix starts from the original position and reuses its cached first byte.
The scan stops on comma/NUL, conditionally advances past comma and reads the
next token's first byte. After inlining, there are four loops: length,
comparison, comma scan and token iteration.

The native original retains the real two helper calls, renamed internally
to `linux_strlen`/`linux_strncmp` to avoid libc symbol collisions. Its
disassembly records both calls. A separate observation clone inlines those
same bodies and logs each actual source byte read. Four diagnostic roles
distinguish option length, comparison list, comparison option and parser
control reads. BPF inlines the same bodies and replaces byte loads with
one-byte `bpf_probe_read_kernel` calls on private stable map strings. All
branches, pointer advances and helper arithmetic come from the source IR.

The generic cut returns on each backedge and resumes at the corresponding
header. Thirty-nine conservative spills plus six adapter slots use 360
bytes. The length, remaining comparison count, pointers and cached bytes
remain saved; there is no source iteration cap. A sixteen-call group reduces
re-entry count while retaining independently verified steps. Step/group/entry
stack usage is zero; the diagnostic byte reader uses eight stack bytes.
Private inputs and observation occupy a 19,520-byte map, distinct from the
360-byte construction record.

| Calls per entry | BPF slots / JIT bytes | Processed / states | Reads | Pending | Test-run calls |
|---:|---:|---:|---:|---:|---:|
| 1 | 274 / 1,550 | 431 / 27 | 368,037 | 271,233 | 275,646 |
| 16 | 337 / 1,835 | 506 / 35 | 368,037 | 16,623 | 21,036 |

The uncut adapter rejects with `-7` after 36,914 processed instructions,
828 states and the exact message `The sequence of 8193 jumps is too complex.`
Its four loops remain. Failed-load sizes are unavailable and recorded as
zero; its construction record is 48 bytes. Both cut logs independently verify
`option_step` and `probe_read`; the group also verifies independently. All
processed limits are 1,000,000; no verifier or kernel changes were made.
Sizes and verifier work include diagnostic observation, not production costs.

The corpus contains 156 small list/option combinations, two NULL-option
controls guarded by an initial list NUL, 105 long-prefix/boundary cases,
36 repeated-comma cases, 1,024 byte-value cases, twenty embedded-NUL cases
and 128 seeded random cases. All 1,471 uninstrumented native results equal
both the observation clone and an independent string model. Each BPF form
matches every native result and the entire ordered read stream: 84,872 length
reads, 73,432 list comparison reads, 73,432 option comparison reads and
136,301 parser control reads. The longest stream has 32,767 events.

The extractor checks each role's count, the single contiguous length scan
through its first NUL, adjacent list/option comparison pairs, and full event
equality. Inputs stay unchanged. Pending returns retain the result sentinel;
completed/invalid phase checks preserve the record and produce no extra reads.
Each case's grouped pending count equals its single-step count divided by
sixteen and rounded down. Test-run totals include the two phase checks.

[Selected cases](selected-cases.csv) retain boundary behavior. Empty list
returns false without touching the option, including the two NULL controls.
Empty option matches a leading/interior empty token, but the trailing empty
token after `a,` is not examined. For `abc,abc,ab` / `abc,ab`, the first equal
prefix advances to byte six; the failed boundary scan skips the token start
at byte four. The result is false, unlike a search restarted at every token.
The initial extractor used example index 151 instead of 149 for the ordinary
`abc` match; its assertion failed. `extract-initial.log.gz` preserves that
report error. Correcting the example leaves all guest sources/results intact.

LLVM/Clang 18.1.3, BPF v3, QEMU 8.2.2, KVM/four CPUs/1 GiB. Both guests use
Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0, built October 3. Recorded
stock-verifier diagnostic image:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This differs from WK's current L1 context. Native runs the extracted closure
in guest userspace; BPF runs in the test-run context.

This is finite evidence, not an all-input proof. Pointer values saved as
integers and nofault helper reads do not establish typed string authority,
extent, lifetime or Linux fault behavior. The fixture strings stay stable
across entries. Diagnostic storage bounds and a controller timeout do not
bound the source loops or solve scheduling/context preservation. Typed imports,
general helper closures and compiled re-entry remain open. There is no cycle
measurement, product change or kernel-boot claim. Next unmeasured ranked root:
`strpbrk` (12,263 overlapping compiled callers).
