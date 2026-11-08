# Native instructions in AOT bodies, 2026-11-08

Operator, 2026-11-08 07:05Z: "确保所有 native insn 发射都正常, 代码也要让 assistant review 寻找类似的问题, 让 contributor 分析现在的代码和能 work 的旧版本的差异, 尽可能在跑测试之前把所有可能的bug 都发现和修掉, 也要对比 binary. 因为重新编译太贵了. 记住."

The rung 1 AOT image of job 526 reached userspace; init died on a SMAP page
fault in `cp_new_stat__batch_001_entry_934` and `do_pipe2__batch_001_entry_963`,
where the native kernel runs STAC and CLAC around `rep movsb` and the AOT
bodies held NOPs.

## Method

`tools/aot/compare_bodies.py NATIVE AOT FEATURES --object build/vmlinux.o`
reads both images as booted on the captured CPU (`inputs/feature-bits.tsv`:
an alternative runs its replacement when its feature bit is set, or clear for
ALT_NOT). For every AOT entry `<function>__batch_<b>_entry_<n>` it compares the
effective special instructions (privileged, ordering, cache, state save, port
I/O, traps) with the native function's, counts the patch-table records of
every copy, and lists global names the AOT relocatable defines more than once.

## Rung 1, job 526

977 source functions are in the image as 3473 entries: a function exported as
a subprogram copy in several programs has one entry per program. 65 entries
differ from native; `native-insns-20261108.csv` lists them (INT3 padding
removed).

| Difference | Entries | Cause | Effect |
|---|---|---|---|
| STAC/CLAC missing in one copy, extra in another | 22 missing, 13 extra, in 13 functions | label collision below | SMAP fault on the first user copy |
| `__ex_table` records of all copies on one copy | user-copy functions among 17 functions with uneven counts | label collision below | a user-copy fault in the other copies has no fixup |
| `mfence` as a locked `xchg` on the stack | 7 (`change_page_attr_set_clr`) | `idioms/hardware_fences.cpp` | full barrier on write-back memory, as the native order requires here |
| `clflush` where native runs `clflushopt` | 6 | the copies' CLFLUSHOPT alternative records sat on entry 780 | equal effect, CLFLUSH orders more |
| two `ud2` merged into one | 2 (`sync_global_pgds`) | LLVM merges BUG traps | every BUG site still traps |

Root cause. `tools/aot/native_sequence.py` named the labels of a native
sequence `.__bpf_native_<function>_<sequence>_<symbol>` after the JIT
function's original name and made them global. `tools/aot/export.py` names a
subprogram copy `<function>__<batch>_<program>`, but every copy defined the
same labels: `build/vmlinux.o` held 161 global names defined more than once,
all `.__bpf_native_*`. The link bound every copy's `.altinstructions`,
`__ex_table` and goto relocations to one copy. `cp_new_stat` entry 933 owned
all 12 alternative records and 4 exception entries; entries 934 to 936 owned
none, so boot patching left their STAC/CLAC NOPs in place.

The images accepted on 2026-11-03 and 2026-11-04 (rung 2
`02-network-current-v6`, rung 4 `04-isolation-dynamic-matched`) replaced
functions in place by name, one body per function, with 3497 and 3659
native-sequence labels defined once each. Per-program subprogram copies came
later and met the per-function label names.

## Fixes

- `a5fe52afcb`: labels take the exported symbol's name; the finishing modules
  (`export.py`, `jit.py`, `native_sequence.py`, `elf.py`, `place_sections.py`)
  are the reload plan's collection inputs and the export rule's prerequisites,
  so an edit to them finishes every object again without a guest load.
- `a6d9d66ab9`: alternative-site replacement labels in `jit.py`, the same class.
- `374a909fbb` (kernel `649c05c60`): the user-window KOperation carries its
  token as an 8-byte relocation; it embedded the A guest's address. The
  emitter is built only with `CONFIG_EBPFOS_KOPERATION`.
- `8ac7dd9eb6`: `tools/aot/compare_bodies.py`.

A finish of the four `cp_new_stat` copies with the fix gives each copy its own
labels (`.__bpf_native_cp_new_stat__batch_001_entry_93N_*`).

## Reviews

assistant (one-shot, read-only, `lc/oneshot/nativeinsn-codex.md`) confirmed the
collision as the only duplicated-global class and the cause of the fault, and
found the `jit.py` labels and the window token above. Its other findings stay
open as decisions:

- Rung configs leave `CONFIG_EBPFOS_KOPERATION` unset, so units bind no
  KOperation and user windows, faults, MSRs and fences reach the JIT as native
  sequences with their alternative records, patched at boot. That route keeps
  the native semantics once the labels are distinct. Enabling KOperations
  needs a full rebuild and brings the next point.
- A lifted alternative is selected from the captured features at compile
  time, and KOperation emitters choose bytes in the A guest (`-cpu host`). An
  image built on one machine runs as built on another only with the same CPU
  features; building once and distributing needs matching features.
- `replace.py` runtime sites and `capture_sites.py` attribute by function
  spelling; `src/index.json` has no duplicate names today.

contributor compares the NORULE removals with the accepted versions; its report goes
to `/workspaces/.agent-state/claude/oneshot-review/norule-omp.md`.

## Rebuild

On phobos-vt, job 32 (USECASE, `a90f3808bf`) lowers every unit with the
grouped stages and runs A; job 33 (`REV=origin/main`, targets `export aot
boot`) follows it. With the collection inputs changed, job 33 finishes every
object again from the raw JIT exports, links and boots; units and guest loads
are reused.

## NORULE removals against the accepted versions

The NORULE commits removed refusals that kept functions native. Their removed
lines, filtered to refusal statements, are in
`/workspaces/.agent-state/claude/oneshot-review/norule/{compiler,aot-runtime,kernel}-refusals.txt`
(514, 255 and 744 lines). A assistant cross-check of them
(`norule-codex-20261108.md`) found one more class for the rung 1 boot path
already covered above and these for dynamic publication, which the runtime
and live-replacement rows exercise:

- caller-site publication rewrites short, prefixed and conditional branches
  as an unconditional five-byte branch (`kernel/kernel/ebpfos/function_entry_calls.h:35`,
  `function_entry_slots.h:102`, `arch/x86/kernel/text-poke-epoch.c:66`);
- retirement and migration wait only for grace periods, while a sleeping
  native invocation can resume in retired code (`function_lifetime.h:59`,
  `function_entries.c:311`);
- callable binding selects an address by name without the callable ABI
  (`function_contract.h:44`, `function_entries.c:117`);
- tracing trampolines keep RAX only of a two-word result
  (`arch/x86/net/bpf_jit_comp.c:3974`), and an added fentry changes replacement
  mode (`kernel/bpf/trampoline.c:633`);
- generated migrations clear guarded pointers, union leaves and added fields
  (`tools/componentizer/migrate/contained_graph.cpp:182`).

`arg:nonnull` and `ret:arg` contracts stay as verifier facts. `arg:nonnull`
comes from the mandatory-access analysis (`btf_type_pass.cpp:1590`): the body
accesses the object on every path, so a NULL argument faults in native code
as well. `ret:arg` covers 49 units.

## Rung 1 B on a compiled image, 2026-11-08 13:07Z

Job 47 (main `498967a686`, kernel `7dedb6d85`, phobos-vt) is the first B of
the current compiler on an image with compiled bodies: counts verified 5987,
trusted 70276, native 485; 14907 functions in `inputs/tiers.csv`, of them
3451 verified, 11189 trusted and 267 native; BusyBox, virtio and the console
match native (output and stderr) and the serial log has no Oops or warning.
`compare_bodies.py`: 5843 functions in 54453 entries, 0 duplicated globals.
Step times: units 1245 s after a compiler plugin edit, A 1222 s, link 146 s,
boot 76 s. Jobs 32 to 34 also matched native, on images with no compiled
function: read `inputs/counts.json` and `export/receipt.json` with every B.

Each failure between the first boot to userspace and this result was one
generic defect:

| Failure | Cause | Fix |
|---|---|---|
| SMAP fault in init | native-sequence labels shared by subprogram copies | `a5fe52afcb` |
| A guest oops in every batch | object BTF refused for nameless FWD records from unit debug-type pruning; programs loaded without BTF reached NULL dereferences | `88e5bc4e80`, kernel `687d03ce2`, `10c8dba0f` |
| `rest_init` finds no task | verifier kept stack values across native calls and removed the branch on an out parameter of `idr_replace` (found by `make bisect` in 15 trials, 18 min) | kernel `31dd7af6a` |
| `__d_lookup` far address | capture of a runtime constant skipped when the AOT image left its patch section empty | `16a9e1fd7c` |
