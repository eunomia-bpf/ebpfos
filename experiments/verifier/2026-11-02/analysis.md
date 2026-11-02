# Rung-1 verifier rejection causes

## Question and setup

Why did the passing rung-1 AOT image retain 20,585 trusted functions? This table reuses the recorded November 1 01:50 cohort, not a new measurement of the six image numbers. The source image is the retained November 1 01:50 AOT image. Exact paths and joins are in [config.json](config.json).

Both final tier pages are required: their recorded partition is 849 verified, 20,585 trusted and 461 native. The export manifest has 802 verified and 20,583 trusted entries because aliases can share one exported body. Each final trusted row is associated with its actual exported body and the owning entry load, including compiler-created subprograms. All 20,585 rows have a recorded root rejection; none is inferred from EACCES alone. A subprogram inherits its containing program load rejection; that is not an independently checked failure in the subprogram.

The shared stateless parser ignores optional native-contract diagnostics when a later terminal diagnostic exists. Verifier statistics delimit the log before stderr for subsequent loads. The baseline log level was 4; missing instruction indices remain unknown. Fresh exports use level 5 and retain the rotating instruction tail, errno, root identity, terminal cause and class in every trusted manifest entry. Tier selection and the typed-store rule are unchanged.

## Recorded distribution

| Class | Count | Example function | Example message |
| --- | ---: | --- | --- |
| register_initialization | 5669 | `bin2hex` | R3 !read_ok |
| native_sequence | 5079 | `bpf_map_put` | native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |
| native_variadic_abi | 2802 | `bpf_patch_insn_data` | The function bpf_verifier_log_write with variable args is unsupported. |
| program_context | 1957 | `bpf_prog_stream_init` | invalid bpf_context access off=80 size=8 |
| native_call_contract | 1841 | `bpf_map_area_alloc` | native function __bpf_map_area_alloc requires a complete memory contract |
| pointer_provenance | 1569 | `bpf_get_file_flag` | R1 32-bit pointer arithmetic prohibited |
| btf_prototype | 832 | `bpf_check_uarg_tail_zero` | Arg#0 type STRUCT in bpf_check_uarg_tail_zero() is not supported yet. |
| context_memory_contract | 617 | `bpf_free_kfunc_btf_tab` | eBPFOS component context range crosses a forbidden or differently-permissioned region |
| no_diagnostic | 62 | `bpf_stream_stage_printk` | no terminating verifier diagnostic |
| call_structure | 42 | `pci_bus_add_devices` | recursive call from pci_bus_add_devices() to pci_bus_add_devices() |
| scalar_argument | 35 | `int_sqrt` | R1 is not a scalar |
| memory_bounds | 32 | `bpf_iter_map_fill_link_info` | access beyond struct bpf_iter_aux_info at off 84 size 4 |
| field_authority | 11 | `bpf_link_cleanup` | pointer store: field authority missing for func#0 type=28559 off=24 size=8 |
| pointer_member_access | 9 | `xas_init_marks` | cannot access ptr member xa with moff 0 in struct xa_state with off 4 size 4 |
| memory_write_authority | 7 | `bpf_link_inc_not_zero` | BPF_ATOMIC stores into R1 ctx is not allowed |
| stack | 7 | `acpi_map_cpuid` | invalid size of register spill |
| memory_alignment | 4 | `acpi_pci_choose_state` | misaligned context access off 0+149 size 2 |
| attachment | 4 | `__x64_sys_exit` | Attaching fexit/fsession/fmod_ret to __noreturn function '__x64_sys_exit' is rejected. |
| btf_metadata | 3 | `sysfs_kf_bin_open` | callx requires a non-NULL function pointer loaded from a trusted BTF field |
| loop_bound | 2 | `__get_random_u32_below` | infinite loop detected at insn 12 |
| offset_bounds | 1 | `put_callchain_entry` | R0 is ptr___percpu_layout invalid variable offset: off=0, var_off=(0x22c00; 0x3ff) |

## Validation and limits

The instrumentation passes 29 focused host checks (export, cached root positions and diagnostic parsing), then the updated export file passes 16 host checks. The existing real KVM cache test now includes two accepted and one verifier-rejected program: cold export records the refusal and instruction, trusted JIT export succeeds with compiler-derived frame metadata, and warm reordered export reuses all three actual outputs without another boot. The second accepted control has 140,002 instructions: detailed tracing exhausts the initial log buffer even though verification succeeds. Matching libbpf's ENOSPC expansion retains its verified tier; inspecting string length cannot detect this case because successful proof cleanup discards the instruction text. The first saturation control exposes that bug, and the corrected KVM run passes in 66.16 seconds. The first control lacked trusted frame metadata and failed; the corrected fixture derives it from LLVM stack-size records. A further KVM control retains a rejecting trace above 128 KiB through the CSV path and cold/warm cache replay (34.49s, four roots). A prior 140,000-instruction rejecting control hit the existing guest timeout; the corrected rejecting control uses 10,000 instructions while keeping the 140,002-instruction accepted saturation control. Raw results are under `results/verify-2026-11-02/`. No rejected body is executed.

The table is a complete first-terminal-cause partition, not proof that removing that cause will verify every affected function. Original stats-only logs can lack any terminal diagnostic; those rows remain explicitly no_diagnostic. Raw association records are retained under `/workspaces/verify-inputs/rung1-recorded/`. This step runs no whole-image export or NUMS measurement.

## Next mechanism

Take register_initialization first. A focused level-5 replay shows the old image entering ordinary C functions with R1=ctx and uninitialized later arguments. Main already contains the generic native C-entry contract implementation; validate it in a kernel built with the original rung-1 configuration before claiming a gain. Native byte sequences remain trusted until their actual semantics are proved; do not remove that class by weakening verification.


## Class replay in progress

The baseline here is the operator's exact old artifact path, not the later
Native49/AOT51 cohort retained under VERIFIER-inputs. No newer cohort replaces
the table's baseline. A new main-kernel build matches the old source
configuration after preserving the old disabled entry-link feature.

The existing generic C-entry implementation is present on main already
(kernel 953da4cd2 and subsequent repairs). Three original roots replayed from
the retained pre-pool objects give one verified root and two later pointer
rejections, rather than their former register-initialization errors. This
confirms a mechanism; it is not a complete 5,669-function class result.

The first full class replay cannot complete: retained compiled.o files
precede the production constant-pool re-emission, and the new native image
does not supply their old private extern names. No such load failure is
classified native or credited as a verifier rejection. Restore the selected
lowered LLVM from the retained archive, run the existing shared census and
prepare_image_inputs path, then repeat export. The three-root packaging
control has completed a fresh KVM export through that path.
