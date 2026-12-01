# G: bind anonymous original/native storage by source provenance

## Repair and original allocation

Anonymous constant debug descriptions retain the C source position even without a C name or scope. The original reference `.str.12.20089` in `acpi_ut_get_region_name` records `utdecode.c:89`; native DWARF records the same position with `DW_OP_addr 0xffffffff81724da3`, the unique 18-byte ELF object `.str.12.20100`. Numeric suffixes differ across the two compilations. They are not declaration identities.

Extend the shared `SourceStaticVariables` binder for immutable, global-unnamed-address primitive sequential data. Original source file/checksum or existing DWARF-4 absolute-path identity, nonzero line, compile unit, unique native location and complete ELF allocation must agree. The entire initializer is checked **after** that identity lookup; no allocation is searched for by equal contents. Wrong contents, changed location, mutable storage, duplicate source claims, overlapping allocations, changed extent, address space, thread-local storage and unsupported descriptions retain an unresolved ordinary reference. Multi-location descriptions remain conservative. No string spelling, function name, guessed suffix translation, private initializer allocation or function annotation selects a binding.

Named declarations retain their existing identity and compile-unit selection: anonymous descriptions merged alongside an actual C declaration do not replace it. Typed storage still passes the existing BTF/source type, layout, extent, access and lifetime checks. Ordinary address relocation grants no new typed memory permission. No verifier rule, typed-store check, tier rule or ordinary call path changes.

## Focused production result

| Outcome in the 28 previously blocked functions | Before | After |
| --- | ---: | ---: |
| Original/native binding failure | 28 | 19 |
| Trusted, reached verifier | 0 | 9 |
| Verified | 0 | 0 |
| Native | 0 | 0 |

Newly verified **0**. Nine functions clear G and expose these next barriers:

| Function | Actual next barrier |
| --- | --- |
| `adr_show` | pointer_provenance: R2 bitwise operator &= on pointer prohibited |
| `acpi_ut_get_region_name` | return_abi: At subprogram exit R0 is not a scalar result (ptr_) |
| `print_other_cpu_stall` | native_sequence: native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |
| `alloc_pci_root_info` | native_call_contract: native function __kmalloc_cache_noprof requires a complete memory contract |
| `msi_setup_device_data` | native_sequence: native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |
| `bpf_validate_kop_proof_seq` | btf_metadata: callx requires a non-NULL trusted BTF function pointer |
| `idle_threads_init` | native_sequence: native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |
| `rcu_tasks_bootup_oddness` | native_call_contract: native function vprintk_emit requires a complete memory contract |
| `devt_from_partuuid` | native_call_contract: native function strchr requires a complete memory contract |

The next classes are three Native memory contracts, three native sequences, one pointer provenance, one pointer-return ABI and one callback/BTF-metadata rejection. Their owners retain those mechanisms. [results.csv](results.csv) records all 28 deciding barriers, including the remaining 19 actual unresolved symbols. This is not a claim of 9 newly verified functions or a whole-class/whole-image admission gain.

The final arm uses the same frozen Native49 source bodies, matched kernel `1891ea03e9496adcbdf9d227d85d8cb2728ef8a9`, native preparation and seven original capture allocations as the preceding G replay. Only the owned binding repair is overlaid on the frozen compiler SDK. Both affected focused consumers (`kernel-globals.so`, `field-tool`) are rebuilt; all 28 roots are freshly lowered, packaged, emitted and loaded in one new canonical KVM batch. The final replay repeats after preserving named-declaration compatibility. It independently yields 28 -> 19, verified 0 -> 0. Source bodies and native storage are not substituted, and no proposed source literal is copied into production memory.

## Unit and load evidence

The existing merged-storage host fixture now renames and promotes anonymous byte and 16-bit literals. It recovers their original native objects by the production method, then verifies that changed bytes, mutation, duplicate locations and unchanged bytes at a false location cannot recover identity. Its earlier named/anonymous ConstantMerge controls remain. The native fixture runs the existing production native-linkage pass so local labels survive as ELF objects.

The existing guest node passes on final code: **4096 comparisons, 0 errors**, ordinary verified `alias_step`, one validation. The host checks exercise anonymous relocation; the differential execution adapter extracts the original named-array leaf and uses independent map storage against the native oracle. It does **not** demonstrate in-place native/Linux object access. The previous promoted-storage report's stronger wording is corrected in this commit. Native identity and actual kernel symbol resolution are separate evidence from that execution control.

All final offered roots join uniquely to 28 raw production load rows. Exporter rc 1 reflects the 19 preserved binding failures. Verifier refusals use trusted, not Native. The initial fixture compilation error and a stale completed guest-directory setup are retained as test infrastructure failures with no admission credit; the corrected final fixture check passes. [config.json](config.json) records commands, inputs, original DWARF witness and final receipts. No full test suite or `tools.eval measure` is run.

## Limits and next step

G has fallen again, so continue the remaining anonymous/merged-location obligations before E extents and offsets. A single-location source proof does not establish a pooled literal with several distinct origins; unresolved or ambiguous cases stay visible. No E9 refresh is run. Respect the maintainer's own-G/E-only, at-most-once-per-six-hours cadence.

This turn reclaimed **838586368 allocated bytes**: completed owned caches, duplicate immutable inputs, obsolete fixture filesystems and a superseded expanded IR diagnostic dump. Original source units, final production binaries, final fixture inputs and raw receipts remain. No peer scratch was removed.
