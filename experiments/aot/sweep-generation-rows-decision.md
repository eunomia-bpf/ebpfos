# The 33 "generated or normalized" sweep rows: what the isolation and filesystems builds need back

CORE, 2026-11-20. Task (coordinator 20:37, item 2): for VERIFIED's list of 33 removals that **generated or
normalized rather than refused** (`30ba7735c5`, from half-hour audit 18 item 2), decide which the **03-filesystems**
and **04-isolation** builds need back, as forward commits like `c6426300d8`, and nothing else; then the pin moves once.

Method: for each row I asked one measured question -- *does this rung's image or its compiled bodies depend on what
that code produced?* -- and answered it from the rung's own artifacts, not from the row text. The two rungs differ by
one fragment (`aot-isolation.config`), so a decision that holds for isolation holds for filesystems unless stated.

## What these two rungs actually are, since that decides most rows

`level_fragments('04-isolation')` = busybox-minimal, aot-minimal, aot-network, aot-filesystems, aot-isolation;
`03-filesystems` is the same minus aot-isolation. From the built `kernel.config`:

- **`# CONFIG_EBPFOS_PLT is not set`**, and **no fragment in `configs/` enables it** (`grep -l 'EBPFOS_PLT=y'
  configs/*.config` is empty). So the entire PLT path is compiled out of both images.
- `CONFIG_PREEMPT_RT` is not set either, so the RT-specific arms of that same code are moot twice over.

## Decision

| commit | rows | what it produced | needed by 04-isolation / 03-filesystems? | why |
|---|---:|---|---|---|
| `5b6c74a6e` | 1 (+ its verifier arm) | `insn_aux_data.probe_load` marking, and `fixups.c` converting an admitted read to `BPF_LDX \| BPF_PROBE_MEM` so a bad address yields zero | **YES -- restore** | Case study 2 on this rung is exactly those reads. Measured at the pin: `probe_load` occurs **0** times in `verifier.c`, `fixups.c` and `bpf_verifier.h`, and the JIT-side `BPF_PROBE_MEM` conversion appears nowhere outside the arena interpreter's own `PROBE_MEM32` cases. So an address-word read the verifier admitted is now emitted as a **plain load**: a bad address faults the guest where it used to yield zero. The isolation image's five injected-variant runs and the `address_word` branch analysis in `experiments/usecases/component-composition/analysis.md` are written against the probe behaviour (that file's own words: "`insn_aux_data.probe_load = true` ... `BPF_LDX \| BPF_PROBE_MEM`"). Without it the injections measure a different mechanism. |
| `9de9c2943` | 16 | `normalize_storage_vars`: rebuild VAR/DATASEC cells from the ELF allocation, drop stale or oversized declarations | **NO, with one measured nuance** | Of 15,681 datasec members whose name resolves to an ELF OBJECT, **3** VAR sizes differ from the ELF: `bpf_empty_prog_array` 16 vs 40, `init_struct_pid` 128 vs 144, `init_mm` 1280 vs 1288. All three are flexible-array tails. **The datasec sizes themselves are exact** -- every one of the 11 datasecs' `max member end` equals its `size`, so the kernel's own datasec check is satisfied -- and the *compiled unit* declares `@bpf_empty_prog_array` at the real 40-byte extent (`{ %struct.list_head, [1 x %struct.bpf_prog_array_item] }`), with the 7 units referencing it using it by **address** (`icmp eq ptr %0, @bpf_empty_prog_array`), never reading through `items`. `init_mm` and `init_struct_pid` are referenced by **0** units at all. So the pass corrected VAR-level sizes rather than the datasec geometry the kernel validates, and the tree's completer already supplies the real extent where a compiler reads one. |
| `66bc070c2` | 3 | modpost text-section widening | **already restored** | `c6426300d8` put it back; verified at the pin: `scripts/mod/modpost.c` contains 6 `.text.*`-family patterns. Nothing to do. |
| `c66b19d34` | 3 | generated PLT redirects for interrupt, softirq, kernel-thread and RT-softirq contexts | **NO** | PLT is compiled out of both rungs (`CONFIG_EBPFOS_PLT` not set, no fragment enables it), so this generated code is not in either image. |
| `9b38a2924` | 1 | PLT branch for targets outside 32-bit displacement | **NO** | same: PLT compiled out. |
| `d779779a6` | 4 | per-CPU DATASEC layout **generation** (split BTF, missing per-CPU DATASEC, member-count and extent limits) | **NO, and the opposite is true** | This is the commit the coordinator asked me to look at for the duplicate-VAR defect, and it is not the cause: the duplicate came from pahole 1.31's `global_var` emitting one VAR per DWARF DIE, already fixed in `35f60a0548` by merging same-name-same-offset datasec members. The image's BTF now reads **0** duplicate pairs and **0** datasec ordering violations, and its guest boot captured features. Restoring this generator's pre-flight limits would add back a step the current path does not need. |
| **`23cff3f50`** | 4 | the same generator's predicted-ID cross-checks, **and 19 validity conditions in `bpf_native_seq_get`** | **YES -- restored** | I first called these "checks on a generator whose output measures clean". Half is (four `if (err != <expected id>)` comparisons in `percpu_layout.c`). **The other half is not a check**: it left `bpf_native_seq_get` returning `aux->native_seqs + offset` unchecked. `kernel/bpf/syscall.c:3091` fills that array with `kvmemdup_bpfptr(attr->native_seqs, attr->native_seqs_size)` -- **a userspace pointer at a loader-stated size** -- and `verifier.c:3309`, `cfg.c:459`, `liveness.c:264/2289`, `core.c:420` all walk its offsets, counts, masks and reserved bytes. Without the magic/version/size/bounds tests those reads trust whatever the loader wrote, and these images use native sequences throughout. |

Group B (26 rows, weaker by VERIFIED's own reading) was checked the same way and has **no candidate** for these
rungs beyond the one above: they are emission of particular runtime code (`bd94d027c` fixed storage for 32 rule
versions, `eab6ab21d` a domain predicate, `3a91bbd61` syscall kfunc declarations), precision/derivation residue in
`verifier.c` (`16e97161f`, `2ea0b11ad`, `049112935`), and one publication-time nullable-mask derivation. None of them
is a generator whose absence changes what these images contain: the images build, boot, capture features and read
their own BTF cleanly, which is the measurement that would show a missing generator.

## Net

**Two rows need restoring for 03-filesystems and 04-isolation:**

1. **`5b6c74a6e`** -- the verifier's `probe_load` mark plus `fixups.c`'s conversion to `BPF_LDX | BPF_PROBE_MEM`,
   which case study 2's injected reads on this rung are written against. Restored as kernel `060c7643a4`.
2. **`23cff3f50`** -- the 19 validity conditions `bpf_native_seq_get` applies to a **userspace-supplied** record
   array, plus the four predicted-ID comparisons. Restored as kernel `d99ff0423f`, which also adds the guard that the
   accessor's return value needs at `core.c:419-430` (the only one of its four callers that dereferenced it
   unconditionally).

Both are forward commits on `c6426300d8` in the sweep's own style, and the pin then moves **once** for both builds.

The other 31 rows are either already restored (`66bc070c2`), compiled out of these rungs (`c66b19d34`,
`9b38a2924`), already performed by the tree's completer (`9de9c2943`), or checks on a generator whose output the
image measures clean (`d779779a6` and group B).

**The `23cff3f50` reversal is worth stating plainly, because it is the kind of error this exercise exists to catch:**
I read VERIFIED's own summary ("the same generator's predicted-ID cross-checks") and classified the whole commit from
that sentence. Four of its lines are exactly that; the other nineteen are a validation gate on data that arrives from
userspace through `attr->native_seqs`, and deleting them left the verifier walking loader-chosen offsets and masks. The
row text was not wrong, it was partial -- so the rule I should have applied to every row is the one that caught it:
read the diff, not the row.

## The restore is complete and scoped, checked end to end

Chaining the four sites rather than trusting that a revert is coherent:

1. **Mark:** `verifier.c:10147-10152`, inside `reg->type == SCALAR_VALUE && reg->address_word &&
   env->prog->aux->ebpfos_component` -- so **only compiled component definitions** are marked. Plain trusted and
   verified loads elsewhere in a program are untouched, which is the narrow scope these images need.
2. **Gate on faultability:** a constant address of the linked image (`tnum_is_const` and `>= 0xffffffff80000000`)
   costs no fixup, matching Native loading it plainly; a store is left plain.
3. **Convert:** `fixups.c:970-983` turns a marked `BPF_READ` into `BPF_LDX | BPF_PROBE_MEM` (or `PROBE_MEMSX`) and
   increments `prog->aux->num_exentries`.
4. **Emit:** `arch/x86/net/bpf_jit_comp.c:2748-2760` has explicit `BPF_LDX | BPF_PROBE_MEM` and `PROBE_MEMSX` cases
   for B/H/W/DW, and populates extable entries at lines ~2706/2832 bounded by `num_exentries`.

So the JIT can encode what the verifier marks, and the exception table has an entry for each -- there is no half
restored. The proof of behaviour remains the isolation image's next boot plus the five injected-variant runs reading
the probe mechanism again. If the restored commit's own report needs a different shape than the sweep's, that shows in
the boot, not here.