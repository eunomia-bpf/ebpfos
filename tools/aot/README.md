# Ahead-of-time image linking

AOTLINK owns the native section replacement and image build. AOTJIT owns
emission from the upstream x86 BPF JIT. Neither path runs a second JIT.

The input between them is x86-64 ELF ET_REL, using the original native function
symbol and one executable section per function. The ordinary section is
`.text.<function>`. Boot-only bodies use `.init.text.<function>`; the kernel
linker already collects these into `.init.text` and frees them after boot.
The original symbol's calling convention and binding must be preserved.
Relocations use ELF RELA and name native symbols; instruction addresses must
not be frozen to addresses in the verification guest. JIT output must also
carry its patch-site and unwind records. A section with another native body
cannot be discarded on behalf of just one function.

Run a complete source-to-A/B rebuild in the project test environment with:

```sh
python3 -m tools.eval measure --rung 01-minimal \
  --work /workspaces/repro-inputs --out experiments/measure/repro --raw results/repro-rung1
```

Without `--config`, this builds the encoder, matching native/source inputs,
compiler and exporter, captures guest CPU features, prepares the complete
corpus, and gives B the exact manifest produced by A. Source commits and drafts
are retained with the raw records. Explicit `--config` keeps the existing
recipe-driven measurement path. A standalone source compiler consumes
`feature-bits.tsv` beside its matching `--native` ELF; the rung command creates
that table in its own native guest.

For a fresh configuration, `rung.py` resolves tinyconfig with the BusyBox and
AOT fragments through Kbuild's `allnoconfig`. This keeps requested choices and
their dependencies without enabling unrelated defaults in newly opened menus. The AOT fragment enables virtio PCI, native symbol tables and
the tracing program type used by the build-time verifier. `build.py --native-only
--native-ir PATH` retains the native image and optimized LTO source. It follows
the native archive and saved Kbuild commands to retain C inputs excluded from
LTO. The existing namespace tool applies objcopy prefixes to their symbols and
assembly references. `source-modules.json` keeps the modules separate so early
position-independent C retains its own code model.

Use `python3 tools/compiler.py whole-kernel compile-source` with every
`--source` module from that list, the matching `--native` image and the current
`--compiler` directory. It compiles every definition through the shared stages
without a census or historical recipe. Its per-invocation native type data is
independent of older image aliases in the compiler directory.
Completed extractor outputs enter those existing compiler workers immediately;
compiler results do not wait for the remaining module to be extracted.
The extractor remaps function scopes and values while sharing unchanged source
debug types, then retains the output's live compile units.
Extracted source copies use node scratch (`TMPDIR`, default `/var/tmp`);
the configured modules stay with the image inputs. Each invocation gets its
own scratch directory, and `source.bc` refers to its immutable extracted input.
Retained lowered inputs and emitted objects remain in the compilation output.
`census.py --census COMPILATION_DIRECTORY` consumes `compilation.json` and the
retained lowered inputs through the existing packaging and export path. A
failure before backend emission stays a pipeline failure; an actual backend
refusal retains its raw command result.

After a backend-only repair, add `--reemit-codegen` to the source compiler
command. It retries every completed backend attempt from its retained input,
keeps earlier source failures, and preserves prior backend logs. Earlier LLVM
stages and extraction are not repeated.

Packaging also carries the native source module's PIC setting as an `aot:pic`
function BTF tag. The upstream AOT JIT emits RIP-relative address loads for
those functions, so early C can access source globals before virtual mappings
are installed. Literal integers and explicit assembly relocations keep their
original meaning. This changes exported code only.

Prepare AOT source with `batch_units --native-pointer-results` before
optimization. Its module flag keeps pointer results in the native ABI through
the shared finite-result and cursor passes, preserving all pointer and scalar
observations. Legacy census codecs still need ABI restoration; a lost codec
view is a pipeline bug requiring source recompilation, never a native tier
decision. `census_unit --imports PROVIDERS_JSON NATIVE_SYMBOLS` closes absent
native callees with their retained compiled definitions before native import
spelling. Providers can supply whole dependency groups. The real verifier and
JIT decide the resulting tier and emission.

Until those objects exist, identity replacement uses the native section's own
bytes and relocations. These bodies remain **native** in the tier record;
successful offline verification of a different BPF body never upgrades an
identity replacement. Offline census results are inputs, not a reason to
repeat the census. Only a supplied, successfully rewritten JIT object can
become trusted; a verifier rejection alone does not supply such an object.

`function_sections.cpp` splits explicitly placed kernel functions during Clang
and whole-image LTO. Use it with `-ffunction-sections`; linker families keep
the original init/exit lifetime and noinstr, scheduler and entry placement.
The full Kbuild objtool pass retains its section classification and checks.

Extraction retains the native LLVM section in `ebpfos.native.section` before
the BPF load sections are assigned. Packaging emits non-allocated
`.BPF.native_sections` records for the BPF backend. The export collector reads
those records per input program, including derived helpers, and restores each
native section before linking. `place_sections.py` also supports retained
older objects using their original source IR and actual helper callers.

`ld.py` wraps the relocatable `vmlinux.o` link, before the kernel's existing
objtool command. Set `AOTLINK_CONFIG` to a JSON file naming `native_object`,
`tiers_csv` and `counts_json`, and pass its absolute path as Kbuild's `LD`.
Other invocations go directly to `ld.lld-18` (override with `AOTLINK_LD`).
Use an IBT or LTO configuration, which already uses `vmlinux.o` for the final
kernel link. The build keeps the normal kallsyms, BTF and boot compression.

The table is read-only image data in `.rodata.ebpfos.aot.tiers`, bounded by
`__ebpfos_aot_tiers_start` and `__ebpfos_aot_tiers_end`. It records all named,
nonempty ELF function definitions entering the replacement step, including
aliases and boot functions. Generated functions linked after that step and
functions removed by the final kernel linker must be reconciled before
reporting counts for a booted image. Objtool's `__pfx_*` padding labels are
not additional callable function bodies and are excluded from that count.

For JIT objects, see [A1's object interface](../../runtime/aot/a1-format.md).
`manifest.py` reads the exporter's `objects.csv` and its ELF objects. It uses
the original ELF function name and the program's actual verified/trusted
tier. Export failures stay in the original CSV. Pass the resulting JSON as
`--manifest` to `link.py` or `build.py`, or as `manifest` in `AOTLINK_CONFIG`.
Functions without a supplied object retain their whole native bodies.
`prepare.py --source PREPARED_IMAGE --output INPUTS` prepares every retained
source entry for export, using the production loader's verifier-first tier
selection. `--limit` supports the initial pilot. Export uses the source
configuration and the matching native guest; changing record layouts can
otherwise leave compiled field offsets pointing inside the wrong object.
For the complete census rather than the after-boot live-entry plan, build
`census_unit.cpp` against LLVM and run `census.py --census RUN --native
NATIVE_OBJECT --compiler CENSUS_UNIT --codegen CENSUS_CODEGEN --output INPUTS`.
This uses the retained lowered units, independent of component or patchable
entry eligibility. Each original body keeps its native call meaning. Aggregate
results use their recorded native value/buffer ABI; finite pointer-result
indices become their original pointer PHIs and selects. Census cursor results are
restored from their recorded offset codec to native pointers, and matching
compiled callers lose their existing decoder, while direct offset users keep
the source pointer difference. Unsupported callable interfaces refuse packaging.
Unrelated native boot retention is removed from load-only objects;
the added caller is used only for build-time admission and is never linked
into the image. `--init-only` starts with boot code. Compiler stack sections
supply trusted-frame sizes. `prepare_imports.py` links actual census-compiled
callees when no native BTF target exists. Then `prepare_image_inputs.py
--inputs INPUTS --names-tool CONSTANT_NAMES --bindings TARGET_BINDINGS` prepares
constant pools and target KOperation IDs in that same directory. The backend
re-emits retained `load.bc` with `--koperation-bindings=CSV` and
`--aot-pool-namespace=NAME` before native pool preparation. The shared LLVM
emitter encodes IDs and payload fields; its BTF emitter describes actual
constant allocations, source copy permission and binding tags. Compiler records
in `.BPF.aot.pools` select the native data sidecar. Python links that native
data and its relocations, leaving the complete BPF object, including BTF,
byte-for-byte unchanged. `--codegen BACKEND` selects the updated backend explicitly;
otherwise preparation uses `bpf-codegen` beside the supplied constant-name tool.
Retained compiler objects and LLVM inputs let interrupted preparation restart
without rebinding an already changed ID. Frozen compiler snapshots used for
binding need this backend option.
Only source constants whose addresses may be copied enter private pools;
LLVM's anonymous pools also require the source constants to permit copying.
Retire the earlier preparation once its active files and CSV extracts are
retained. Reuse one native/AOT build directory per variant and delete it when
replaced. The exporter records each load refusal and frees
each load instance after export. Supply enough guest memory for the complete
input object set with `export.py --memory-mib`; all source/image layout and
native section rules still apply. The final Kbuild objtool invocation sees the
whole image; individual exports supply instructions and link metadata, without
using a live replacement entry or an incomplete caller graph as a gate.
Use `manifest.py --native VMLINUX_OR_OBJECT --limit 300` for the first staged
image. This excludes the census program's build-only entry wrappers and
retains additional source definitions absent from optimized native text. Repeated exports of
one original function supply one body; an actually verified export is
preferred. The selection CSV keeps the omitted and replaced records. Omit
`--limit` to use all available matching objects. Build the native baseline
from the export guest's kernel source and configuration, including its JIT.

`replace.py` joins the JIT sections and relocations to the native link
context. Aliases keep their common body, and reserved native entry padding
stays before its original symbol. Native patch records for removed
instructions are removed; the JIT supplies the new records. The normal
vmlinux objtool pass regenerates ORC, return, call, static-call and sealing
tables over the final code, including its native callers. A grouped native
section or an unresolved interior instruction reference is reported as a
link failure, rather than keeping a native body behind a trusted tier.

Native patch-table compaction also moves references from retained code to
retained records. Record widths come from the image BTF where needed.
`x86_length.c` calls the upstream kernel x86 decoder to find the instruction
end for PC-relative fields, including displacements followed by immediates.
Stale native instruction annotations are removed with the old instructions.
No decoder or extra check runs in the booted image.

`boot.py` boots the two images separately through the shared KVM launcher,
runs the existing evaluation commands, compares their stable outputs, and
records their own per-operation timing windows. It checks the image's tier
table against its final ELF function definitions before reporting counts.
The per-function CSV is split into files below 1 MB when needed; `tiers.csv`
and `tiers-001.csv`, etc., form one table. The image contains the full table.

Materialized BTF IDs use A1's `__ebpfos_btf_id_<kind>__<name>` symbols.
`btf_ids.c` resolves them with libbpf against the image BTF; the linker binds
them as absolute scalar symbols. `build.py` compares the used IDs with final
BTF and relinks against that BTF if its ordering changed. It refuses to emit
a completed image with mismatched IDs. Guest IDs are never copied as final
constants. The lower-level `link.py` accepts `--btf-image` and `--btf-tool`.

`build.py --link-only` reuses the native relocatable input in `INPUTS/native.o`
and runs the normal final Kbuild stages again. It reuses the prepared native
frontend outputs, including its linker script and module lists, without
rebuilding unused archives or objects when compiler pass paths change.
Use the build prepared with the matching kernel configuration. Saved compiler
flags are retained; `--function-pass` supplies the original pass path for
older inputs without that record. Retain the matching native
images beside that input; only the new AOT images and tier files are replaced.
The initial native build captures that input before the ordinary objtool pass.
Pass the source recipe's encoder with `--pahole`; older encoders can omit the
ordinary global-variable BTF needed by native data imports.

`boot_bisect.py` splits a prepared body set and compares each boot with native
BusyBox and the configured workloads. It links selections serially in one
build directory, then boots the saved images. A failed link remains a link
failure; passing halves leave a failing combined selection recorded as an
open interaction. A failing combined remainder is split again after known
bad bodies are removed. Passing a
workload does not establish that every selected function ran.

```
python3 -m tools.aot.boot_bisect --config experiments/aot/a3b/config.json \
  --raw results/aotbisect-a3b/repaired --records experiments/aot/a3b/runs.csv
```

Use `--functions names.txt` for a smaller named subset and `--resume` only
with unchanged prepared inputs. `bisect_inputs.py` copies exported objects so
the exporting lane can retire or regenerate its directories. Preparing again
replaces previously copied objects and constant pools. `capture_sites.py`
binds runtime constants to the function containing their target instruction;
neighbours in a shared text section do not inherit those captures.
`place_sections.py` restores
original source sections and derives private helper lifetimes from their
actual callers. `bisect_imports.py` diagnoses missing imports after a real
link failure; its optional subset is a diagnostic rather than an image tier
policy. Output-only bisections skip timing clock requirements and do not
collect coverage figures. MEASURE owns the coverage command.
The resource, evidence and publication rules are in [AGENTS.md](../../AGENTS.md).

After a backend repair, `census.py --reuse-prepared PREVIOUS
--reemit-codegen` emits fresh objects from the retained `load.bc` files.
It also re-emits when `--refresh-symbols` finds no packaging change. Continue
with the ordinary constant-pool and KOperation preparation and KVM export;
an earlier exported JIT object still contains the earlier backend's output.
