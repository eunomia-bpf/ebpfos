# Native-call contracts on the passing Native49/AOT51 cohort

## Question

Can one generic compiler repair turn members of the passing cohort's
`native_call_contract` class into **verified** functions, while retaining the
verifier's memory, write-authority and ownership checks?

## Setup

The membership is fixed to all **4,887 canonical C definitions** classified as
`native_call_contract` in the recorded Native49/AOT51 cohort. The passing
reference is NUMS's **2,042 verified of 21,236 C definitions**; this experiment
does not replace that record or run `tools.eval measure`.

Both arms use the same Native49 kernel, native object and configuration under
`/workspaces/VERIFIER-inputs/rung1-current`, its original linked source IR,
the same frozen v6 BPF backend and common compiler plugins. Both compile every
selected source definition, prepare every emitted body through the shared AOT
path, and load/export it in three sequential KVM batches with 2,048 MB guests.
Each final manifest contains every selected function by exact name. Extra
exported helpers/aliases do not enter this fixed C-definition denominator.
Inputs and compiler source captures are under
`/workspaces/verify-inputs/native-call-current`; raw receipts are under
`results/verify-2026-11-03-native-call`. [config.json](config.json) records the
actual paths, compiler variants, manifests and control receipts.

The before compiler omits the early importer invocation. The after compiler
adds the generic repair in `e40cb68700`; `07b1d9c89c` defers unused provider
debug parsing without changing eligibility or facts. Other compiler inputs
are common to the pair. This same implementation is used by every rung.

## Repair

The existing source-body importer already proves a restricted family of
actual Native C readers: exact definitions with a matching image BTF
prototype, scalar results, supported scalar/buffer inputs, an acyclic direct
reader closure and no unsupported memory effects. Its old late path only
exposed unsized `void *` readers. Importing typed readers after argument and
address decoding had previously regressed callers.

The ordinary type-recovery path now invokes that importer **before** those
source interfaces are decoded. The assembly stage has already retargeted the
IR to BPF, so the source-stage invocation is explicit. Captured source IR is
discovered through the existing canonical image/link recipe lookup. Actual
reader instructions are cloned and inlined, then face normal type recovery,
the upstream verifier and JIT. No dynamic bound, pointer capability or
complete Native contract is invented. Unsupported providers keep their
ordinary calls and may still require the trusted tier. The old late-path
restriction is preserved.

There is no function-name rule, manually added annotation, Native demotion,
verifier-rule relaxation or new runtime check. The typed-store rule is
unchanged. Exposing an original callee's body adds none of the checks or calls
forbidden on the ordinary Linux path.

To reduce input parsing and memory pressure, the replay uses a derived source
provider containing **every one of the 263 definitions** accepted by that
same production predicate over the complete Native IR. It preserves each
retained body, attribute, debug variable and referenced compile unit. This is
not a provider set chosen from passing results. Two real class members
(`io_delay_param` and `bpf_free_verifier_state`) produce identical lowered IR
and byte-identical BPF/BTF objects with full and compact providers. The
focused executable object's BPF/BTF bytes are identical too. The provider
derivation source and receipts remain with the experiment inputs.

## Whole-class result

| Fresh variant | Functions | Verified | Trusted | Native | Newly verified | Lost verified |
| --- | --- | --- | --- | --- | --- | --- |
| before | 4887 | 0 | 4887 | 0 | 0 | 0 |
| after | 4887 | 14 | 4873 | 0 | 14 | 0 |

**The gain is 14 newly verified functions, with zero losses.** Both arms
successfully emit and package all 4,887 functions. No function is dropped to
make a rejection class disappear. [newly-verified.csv](newly-verified.csv)
lists all 14, including `io_delay_param`, `btf_is_module`,
`acpi_tb_validate_rsdp` and `license_is_gpl_compatible`.
[transitions.csv](transitions.csv) retains every function's before/after tier
and final after diagnostic, including instruction and log level.

The original cohort membership and the fresh baseline's first-rejection
counts are different facts. With the common compiler/preparation used here,
474 members already have a different terminal diagnostic in the fresh before
arm, although every one remains trusted. Therefore the causal comparison is
**0 -> 14 verified**, not a claim that all historical rejection movement was
caused by this patch. Fresh terminal Native-contract rejections move from
**4,413 to 4,297**. The complete [cause transition matrix](cause-transitions.csv)
and [fresh before causes](before-causes.csv) preserve this distinction.

## What they fail on next

Of the 4,413 fresh-before Native-contract rejections, **141** leave that
terminal rejection: **14 verify and 127 fail next**. Another 25 functions
move into a Native-contract rejection from other earlier failures. These are
first-rejection movements, not additional verified gains.

| Next outcome for the 141 | Count | Example function | Example diagnostic |
| --- | --- | --- | --- |
| pointer_provenance | 74 | __bdi_set_max_ratio | R1 type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_ |
| verified | 14 | acpi_enforce_resources_setup | accepted by the verifier |
| field_authority | 14 | __hrtimer_get_next_event | pointer store: field authority missing for func#0 type=44760 off=56 size=1 |
| verifier_limit | 9 | acpi_handle_list_equal | The sequence of 65537 jumps is too complex. |
| memory_bounds | 8 | btf_record_equal | access beyond the end of member cnt (mend:4) in struct btf_record with off 0 size 8 |
| btf_prototype | 6 | __free_pages_memory | Caller passes invalid args into func#1 ('memblock_setclr_flag') |
| no_diagnostic | 4 | acpi_get_subtable_type | no terminating verifier diagnostic |
| memory_write_authority | 3 | queue_wc_store | pointer store: destination is not writable |
| offset_bounds | 3 | kstrdup | R1 unbounded memory access, make sure to bounds check any such access |
| native_argument_width | 2 | __within_kprobe_blacklist | R0 native input has only its low 8 bits initialized |
| pointer_member_access | 2 | regex_match_front | cannot access ptr member match with moff 264 in struct regex with off 264 size 1 |
| loop_bound | 2 | compare_pnp_id | infinite loop detected at insn 46 |

Across all **4,873 remaining trusted functions**, the final distribution is:

| Final class | Count | Example function | Example diagnostic |
| --- | --- | --- | --- |
| native_call_contract | 4297 | kstrdup_quotable | native function string_escape_mem requires a complete memory contract |
| pointer_provenance | 289 | strim | R2 pointer arithmetic on mem_or_null prohibited, null-check it first |
| field_authority | 161 | cmdline_proc_show | pointer store: field authority missing for func#0 type=55395 off=24 size=8 |
| no_diagnostic | 43 | vmalloc_array_noprof | no terminating verifier diagnostic (last instruction: instruction) |
| btf_prototype | 37 | memblock_mark_hotplug | Caller passes invalid args into func#1 ('memblock_setclr_flag') |
| memory_bounds | 14 | lookup_constant | access beyond struct constant_table at off 16 size 8 |
| verifier_limit | 11 | kernfs_name_hash | BPF program is too large. Processed 32000001 insn |
| native_argument_width | 6 | n_tty_receive_buf_closing | R0 native input has only its low 8 bits initialized |
| pointer_member_access | 4 | regex_match_front | cannot access ptr member match with moff 264 in struct regex with off 264 size 1 |
| memory_write_authority | 3 | queue_wc_store | pointer store: destination is not writable |
| offset_bounds | 3 | show_vfsmnt_opts | R3 unbounded memory access, make sure to bounds check any such access |
| loop_bound | 3 | simple_xattr_space | infinite loop detected at insn 2 |
| no_diagnostic_store | 2 | tsc_enable_sched_clock | no terminating verifier diagnostic (last instruction: memory store) |

The **4,297** remaining Native-contract failures include mutation,
allocation/release, locking, opaque bodies and other interfaces this reader
proof does not establish. They remain trusted. Pointer-provenance and ABI
barriers are exposed as evidence for their owning workstreams, not repaired here.
No diagnostic is fabricated for a silent verifier refusal.

## Focused validation and execution evidence

- **19 executed controls** from the retained existing reader fixture and
  early-source cases pass: ordinary late behavior, unsupported effects,
  weak/interposable providers, prototype mismatch, source-reader exposure,
  argument-producer effects and idempotence.
- Native49 KVM reproduces a complete-memory-contract rejection before the
  repair and a verified load afterward. **256 executions** match the unchanged
  Native49 C body compiled as the oracle, comparing actual result words.
- The NULL and one-byte/unterminated-buffer callers are load-only negative
  controls. Both still reject: invalid scalar memory access and the Native
  stack argument/local boundary, respectively.
- The compact-provider KVM run repeats the same 0 -> 1 focused admission,
  256 oracle matches and two negative rejections; emitted object bytes match
  the full provider. These focused counts are not substituted for the
  whole-class result above.

The shared test-cut migration removed the old standalone fixture from the
checkout while work was in progress. Its saved input is retained, and the
final invocation explicitly calls `main()` and requires the 19-control
receipt. Earlier zero-assertion CLI exits are not counted as tests.

One before row (`resolve_222`, source ID 10419) was interrupted when input
retention briefly replaced a plugin symlink. The other 4,886 completed rows
were preserved, that one input was retried through the ordinary compiler,
and the final complete set was checked by exact source ID/name. SSH loss,
controller resizing and the historical Workspace build pause are not
classified as compiler or verifier failures. No Workspace or foreign job was
restarted for this recovery.

## Retention, limits and conclusion

Before/candidate compilers used four workers. Memory was checked with
`free -g`, and the planned heavy phase included the maintainer's 12 GB
availability check. No whole-kernel build was run. Own inactive, already
recorded Native-sequence build outputs were retired after checking active
process references: **29,766 files, 16,297,203,624 logical bytes**. The volume
then had 30 GB free; logical bytes are not physical space reclaimed because
of hard links and concurrent workstreams. Analysis, CSVs, receipts, compiler profiles
and proof providers were retained. Protected passing/rung-2 inputs were not
touched. The cleanup receipt is named in the config.

This is a paired class load/export experiment, not a newly linked passing
image, full boot proof or update to NUMS's six numbers. Native49 still has its
old helper-address emitter; these objects are not promoted to a new image.
Image production must use the previously repaired symbolic emitter.

The generic early-reader repair contributes **14 actual verified admissions**
from this class. Most members still need complete interfaces for effects
outside a read-only reader proof; the tables show the next barriers without
weakening memory or ownership rules to reach a count.
