# Scalar fragments of retained native globals

The generic repair recovers exact integer subobjects split out of a C aggregate
by native optimization. Native DWARF `DW_OP_piece` locations must cover the whole
original object, with exact, unique ELF allocations for admitted fragments. The
DWARF and native BTF aggregate layout must agree. Only whole integer members are
exported: no padding, union alternative, bitfield, pointer or pointee proof.
Known ABI-alignment annotations are composed; other contracts retain refusal.
Comparing a pointer slot for scalar projection preserves its width and tags but
does not require the unrelated pointee's complete graph. Full-object comparison
still follows that graph. Retained VAR schemas stay unchanged when new fragment
VARs receive storage views.

The source binder projects an exact `DW_OP_LLVM_fragment` onto the same integer
member. Its closed, full-width, read-only use graph must have no writes, atomics,
escapes or opaque assembly. It retains the original source witness and uses the
existing native allocation, lifetime, physical-layout and source/native contract
checks. The verifier and typed-store rules are unchanged. No ordinary-path
instruction is added and no function name is recognized by the mechanism.

## Focused real-load result

Use VERIFY's retained-root replay and original-verdict exporter on the same fixed
47 roots in both arms. Both use the same compatible Native49 relink, containing
additional debug storage descriptions, and the same config, native machine object,
source inputs, census packager, constant pools and frozen BPF codegen. The captured
compiler SDKs differ in the scalar-fragment source projection. The kernel relink
reuses the retained native machine object; no C kernel or whole BPF image is built.
The changed metadata is common to both arms, so its independent contribution is
not credited to this matched comparison. The previous daily whole-class result
remains in `../whole-class/`; this focused result is not an image-wide count.

| Same 47 roots | Verified | Trusted | Native | pointer_provenance |
| --- | ---: | ---: | ---: | ---: |
| Before source projection | 15 | 32 | 0 | 28 |
| After source projection | 16 | 31 | 0 | 27 |

`amd_nb_num` is newly verified, clearing `R1 invalid mem access 'scalar'` on its
16-bit read. There are no verified losses. The remaining 31 functions fail next
on pointer_provenance (27), field_authority (2) and return_abi (2); none is silently
reclassified as native. All 47 before/after objects have identical executable
sections. `focused-results.csv` retains each actual verdict and rejection;
`focused-config.json` retains commands/inputs and raw KVM receipt locations.

The focused host unit/load-contract suite passed **2 tests in 57.09 seconds**.
It checks native piece recovery, nested integer reads, source witness preservation
and idempotence, unchanged LLVM functions and existing VAR schemas, and negative
controls for pointer/write/escape access, wrong fragment offset/width, unknown
contracts, and a mismatched pointer-pointee graph on a complete object.

## Recovered setup failures and input timestamp impact

The first diagnostic kernel recipe rewrapped existing retained flat-array VARs.
The actual load exposed a schema mismatch before class verdicts were available.
The final incremental completer preserves every old VAR schema, and the compatible
recipe starts from the frozen raw BTF. The failed setup is retained separately
and receives no native or verifier credit.

While reading the original native ELF's BTF, an `llvm-objcopy --dump-section`
command without a separate output ELF unexpectedly rewrote that input's timestamp.
No restoration or service disruption was attempted. The retained original boot
image was independently unpacked: all **40 allocated sections**, including BTF,
have identical names, flags, types, addresses, sizes and bytes (where present).
The check receipt is embedded in `focused-config.json`. The timestamp was touched;
no loadable code/data difference was found. Later reads use a separate ELF output
or the read-only section parser.
