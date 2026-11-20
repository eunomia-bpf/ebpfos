# A verifier edit must recompile nothing (the corpus's facts, not the image file)

Operator, 2026-11-18: "verifier 要确保不允许重新编译." Coordinator, 2026-11-18
12:18Z: "a verifier change rebuilds the verifier in the kernel the verify-only
guests boot and nothing else; the census reuses the packaged units. Done when,
after a verifier-only kernel change, `make -n` of the census shows no lower,
package or link step and the census starts within minutes."

## The two ways the image file stood for the corpus

The tree's packaged corpus (`units/*/lowered.bc`, `inputs/prepared/*`) is made
from facts about the Native image, but three rules take the image *file* as
their prerequisite, so a relink of the same facts wakes them:

| rule | before | wakes on relink |
|---|---|---|
| `$(T)/units/stages.mk`, `src/index.json` (`units.mk:35,66`) | `$(NATIVE)` = `inputs/native.vmlinux` | every unit edge re-runs; `extract_units` re-extracts the Source |
| `$(IN)/prepared/preparation.csv` (`tree.mk`) | `$(IN)/native.o` | `tools.aot.census` re-packages all 71,948 units |
| `$(IN)/prepared/pools.json` | `$(IN)/native.btf` | `prepare_image_inputs` re-runs |

`Inputs.current` in `tools/aot/census.py` also compared `native.vmlinux`'s
mtime against every unit's `inputs.json`, so all 71,948 were invalid at once.

## What the corpus actually reads

- **Section names, nothing else, out of `native.o`**: `census.py` built
  `functions` by walking `ELF(native).functions()` and kept the section name.
- **The `.BTF` section** out of `native.vmlinux`: `EBPFOS_TYPE_BTF` and
  `--type-btf` hand the image to `libbpf`'s `btf__parse`, which reads `.BTF`.
- **The per-CPU layout**, already a `write_if_changed` table
  (`inputs/percpu-layout.tsv`).

Measured on this machine, the type facts survive both a verifier edit and the
whole sweep cut: `llvm-objcopy -O binary --only-section=.BTF` of the 11:58
image equalled `inputs/native.btf` byte for byte (4,776,372 B) *before* the
kernel changed; after the sweep cut the section differs (4,772,018 B), which
is a real type change and correctly invalidates the corpus.

## The fix

1. **`tree sections`** (new step in `tools/aot/tree.py`): writes
   `inputs/native-sections.tsv`, one `function<TAB>section;section` line per
   function found in `inputs/native.o`, through `write_if_changed`, so equal
   bytes keep the file and its time. 32,899 lines, 2.3 s.
2. **`census.py`** reads that table when it sits beside the object, and falls
   back to the ELF walk when it does not. The per-unit `inputs.json`
   `entry` field is unchanged in shape, so existing records stay comparable.
3. **`units.mk` / `lower_unit.make_rules`**: the stage edges that named
   `$(NATIVE)` name the base's *facts* instead — `inputs/native.btf`
   (`cmp`-guarded), `inputs/native-sections.tsv` (`write_if_changed`),
   `inputs/percpu-layout.tsv` — so a relink that changes no fact re-runs no
   stage, and a real type change still re-runs every stage that reads it.
4. **`tree.mk`**: `preparation.csv` and `pools.json` take the sections table
   and `native.btf` instead of `native.o`'s mtime.

Unchanged: the image paths (`$(IN)/native.bzImage`, `$(IN)/native.vmlinux`)
stay as they are for phobos-vt, `native` still relinks, and every verify-only
batch still re-runs because its receipt compares the image mtime — so a verdict
is still measured on the image that holds the verifier that produced it.

## Verification owed

`make -n -f tools/aot/tree.mk T=<tree> verified-census` after a verifier-only
touch of the kernel must list no `extract_units`, no `lower_unit --compiler`,
no `tools.aot.census` (package) and no `census_export` re-run beyond the census
itself. Recorded in `verifier-only-census-20261118.md` and in
`coordination.md` for CORE and CONFIGS.