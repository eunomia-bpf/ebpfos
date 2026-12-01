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

## Whole-class result

All **3,471** original passing-cohort pointer_provenance definitions compile and
receive an actual original-verdict KVM load in each arm. No root is filtered.
Each arm uses 55 batches of at most 64 and the same 2048-MiB guest, compatible
Native49 relink, config, native object and frozen codegen. The final config is
byte-identical to the recorded Native49 config. Both arms share each root's input:
47 reuse the focused checkpoints above, and the others start at the previous
scalar-alias replay's retained source checkpoint. Their compiler recipes and root
identities are preserved in `whole-class-config.json`.

The captured SDK semantic difference is the scalar-fragment projection. When the
control module contains no LLVM fragment expression, that new rule is unreachable:
3,049 after-arm modules reuse the exact control module after LLVM disassembly
checks the expression's absence. Other compiler byte-identical outputs reuse the
retained objects. This skips duplicate compilation, not verifier decisions: all
6,942 root loads are real. Raw preparation/command markers remain under
`/workspaces/vpointer-inputs/fragment-class3471`.

| Same 3,471 definitions | Verified | Trusted | Native |
| --- | ---: | ---: | ---: |
| Matched before | 126 | 3345 | 0 |
| Scalar-fragment repair | 128 | 3343 | 0 |

There are **two newly verified functions and zero verified losses**:
`amd_nb_num` and `amd_nb_has_feature`. These names identify observations; the rule
recognizes none. All **3,471 before/after executable section sets are
byte-identical**. Only nine source modules differ. The recorded passing cohort
had zero verified definitions in this selected class; the preceding daily replay
reached 126. The controlled gain of this repair is two. This is not a new
whole-image M2 total, and the passing rung's six whole-image numbers are unchanged.

The pointer_provenance count moves **2,109 to 2,106**. The third cleared first
pointer rejection, `hpet_disable`, next fails memory_write_authority:
`R2 cannot write into rdonly_untrusted_mem`. It remains trusted. The typed-store
rule is not weakened to admit it. Of the other changed modules,
`cache_get_priv_group`, `hpet_cpuhp_online`, `hpet_late_init` and `node_to_amd_nb`
still reach scalar-pointer accesses; `amd_get_subcaches` and `amd_set_subcaches`
still reject pointer arithmetic with an unbounded minimum. Their old and new
causes are retained in the config and rejection CSVs.

| Remaining first class | Before | After |
| --- | ---: | ---: |
| pointer_provenance | 2109 | 2106 |
| native_call_contract | 379 | 379 |
| btf_metadata | 335 | 335 |
| field_authority | 277 | 277 |
| memory_write_authority | 88 | 89 |
| offset_bounds | 57 | 57 |
| memory_bounds | 51 | 51 |
| Other retained classes | 49 | 49 |

The next pointer work is incoming-argument and loaded-pointer provenance, including
the still-scalar incoming `R1` in `bpf_for_each_map_elem`; the bounds successors
remain explicit. VERIFY's native_call_contract work and the other workstreams' classes
are not modified here. A separate host-only complete-object ABI-alignment probe
produced the same 11,020 descriptions and **zero new symbols**. It was withheld;
no extra kernel or claimed admission gain follows from that probe.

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
