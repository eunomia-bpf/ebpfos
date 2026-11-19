# Loading an eBPF image transaction

`image_link.c` keeps the prepared component entry programs resident, creates
one entry-replacement `bpf_link`, runs a command and detaches to restore the
native entries. A load or preparation failure publishes nothing. Workload
failure still detaches, and its exit status is returned. This uses the shared
entry-link client and journal, with no new call-path code.

Entry JSON can carry `field_authority`, the path to the original image's
source-write table. Preparation retains it as `field-authority.tsv` beside
the unchanged load plan; AOT export and its census batches preserve that file.
The table is produced by the existing field tool from original source and
original lowered units, never from proposed replacement writes. AOT census
preparation discovers that original table beside its native object input.
The shared loader uses the existing field-authority binder against the final
libbpf `func_info` before loading each program. Absent tables grant no source
writes; empty tables grant no rows. Exact function ownership, BTF identity,
stored-value, bounds and modeled-lifetime checks remain in force. Under the
existing option F policy, a row can authorize other fields of the same type.
This transports producer metadata; it does not authenticate it against a
malicious author.

With `--result`, each `functions[].copies[].load` record carries the loaded
`program_id`, resolved `target_btf_id`, and `publication` outcome. Native target
binding has a separate `target_binding` record: null when unattempted, otherwise
its actual `error` (zero on success). `publication_attempted` records whether
the owning publication API was invoked; before that call, every copy has null
publication even if it loaded successfully. The publication record
names `entry_link` or `kernel_rule` and records `published` and `restored`
separately from the workload exit status. A failed workload may still have
both outcomes true; a load or publication failure has neither. Unbound load-only
callables have a null publication record; prepared table bindings can publish
through the same transaction. When all compiler-recorded source sections of
an entry are retired init text, its loaded copies also carry
`reason: "retired_init_text"`. This records a known lifetime cause without
turning arbitrary unbound programs into successful live replacements. These are transaction records, not coverage totals.
MEASURE must join source members and every required holder to the same booted
AOT image before using them for measurement number 5. A verifier/JIT load
alone, or publication in a different kernel, does not establish that number.

For an initial image, `image-link --keep-native IMAGE.tsv -- COMMAND` can
retain an entire component when its final program load is refused. This
option follows `--result PATH` when a receipt is requested. Independent
components still publish in one transaction; the receipt counts the refused
component's functions as native and preserves its final load error and log.
Open, relocation and resource failures still abort. Updates that require all
holders of a changed member use the default strict transaction. The shared
`image-workloads` recipe enables this option with `keep_native: true`.

For whole-source runtime inputs, `python3 -m runtime.link.image ENTRIES.json
--out image --pack-objects` retains every object as gzip in the same plan.
Packing uses gzip level 1 after the real-input A/B in
`experiments/aot/liveaot/current-rungs/compression.csv`. An unchanged packed
object is reused by comparing its decompressed stream with the current source;
partial or stale output is rebuilt. The loader reads ordinary and packed
objects through the same libbpf path,
opening the original ELF bytes in memory. It retains that buffer across normal
verification and trusted retries, then releases it after closing the object
and retaining its program descriptors. AOT exporter inputs remain ordinary
ELF by default. Packing changes neither transaction membership nor compiler,
verifier or JIT decisions. It avoids unpacking every ELF object into the guest
rootfs before the first load.

The input is a JSON array of `object`, `program`, `target` and `tier` records.
Each record names a compiler-produced entry program and its native function.
`target_btf_id` can name the exact target in the running kernel's BTF when
several local functions share a name. It is used for both program loading and
the entry link; the name must match that BTF function.
Load policies are `auto`, `verified` and `trusted`. `auto` tries the normal
verifier first and uses the privileged trusted path only after a program-load
rejection. Accepted programs keep the kernel's verified tier. A failed open,
relocation or resource allocation aborts preparation. Explicit tiers remain
available for diagnostics. Native exceptions stay in place. The
privileged tracing-source retry uses the existing unbound native context for
its load-only caller. The component's actual callable globals retain their
source BTF. Every publication checks the actual target ABI and execution
context through the entry journal or task-view preparation. Normal
verification still uses the original attachment context, and its rejection
remains in the receipt.
The
compiler's complete component membership, source/ABI checks and dependency
bindings must already be prepared; this loader does not discover components
or turn a partial list into a whole-image claim.

Table methods can set `text_target: false` and carry `operations_bindings`
records (`table`, `slot`, `function`). Source-component compilation derives
these from the component's complete `entry_bindings` list and table bindings.
Preparation writes `operations.tsv` beside `image.tsv`; keep both with the
prepared objects. The image owner uses the provider BTF and the shared component
map helpers to merge fields for the same original table across objects. It
loads the callable programs, then publishes text targets and tables together.
`--module NAME --cgroup PATH` resolves module BTF while selecting through the
existing cgroup rule path. A missing field or conflicting replacements for one
field leave the transaction unpublished.

For final compiler-produced component IR, records can instead give `ir` and
`function`, alongside `target`, `tier` and an optional `target_btf_id`.
Entries sharing an IR file belong to one component. Pass `--driver PATH`
(the shared whole-kernel load driver) and optionally
`--codegen PATH`. Preparation uses the compiler's `--trusted-entry` mode and
emits one object per IR file, with one program per entry. These records must
use the trusted input mode; the resulting transaction uses `auto`. The generated callers only make source members
reachable for JIT preparation; the entry link calls the source subprograms
directly. The callers never run. Source components are checked without a
tracing runner's implicit RCU scope; explicit locks still supply their scope.
Trusted exports retain the native argument and return calling convention.
Source-derived pointer profiles do not become verifier-proven native caller
requirements in that tier. Verified exports keep the full pointer checks.
Normal loading checks the reachable source bodies under their contracts;
native entry compatibility is checked
separately at publication. Architecture lowering, native storage/import binding and
component membership must already be complete in the supplied IR.

`python3 -m runtime.link.image_source --config RECIPE.json --out OUTPUT`
connects a discovered component catalog to that preparation. The recipe gives
`source_ir`, `catalog`, `extractor`, `driver`, `packager`, and `lowering` and
`storage` compiler command arrays. The last two use `{input}` and `{output}`
path placeholders. `environment` supplies compiler inputs such as
`EBPFOS_TYPE_BTF`; `codegen` defaults to `llc-18`. Use the shared architecture
lowering and native kernel storage passes, with the matching image BTF.
The architecture pass also finishes depth-zero frame and return-address
intrinsics through their existing KOperations. With matching-image BTF and
no supplied binding table, it uses the shared descriptor ABI matcher; a
supplied table stays authoritative. The results remain raw scalar address
bits and grant no object or stack access permission.
Set `native_image` to the matching `vmlinux` ELF when the type input is detached
BTF. The compiler passes it as `EBPFOS_NATIVE_IMAGE`; the storage pass reads
that image's BTF, local symbols, allocation extents and DWARF together.
Detached BTF alone cannot identify local allocations or boot-frozen storage.
The extractor is built by
`tools/compiler.py whole-kernel build-trusted-component OUTPUT_EXECUTABLE`.
The packager is V's `component-link build-native-component` tool.
For a whole-image catalog, `python3 -m tools.eval image-tiers --config RECIPE.json
--out OUTPUT` uses SCREEN's bounded batch compiler. It keeps each component
intact and releases LLVM metadata between batches. `--resume` reuses completed
batches of the same preparation. `--compiled COMPLETED_OUTPUT --out NEW_BUNDLE`
uses the completed programs and compiler refusals with the shared component
link preparation. This permits an updated native target resolver without
repeating compilation or retaining earlier link-preparation refusals.
Adding `--recompile` rebuilds the previously compiled components with an
updated compiler refusal rule and retains the existing native exceptions.
The source image and recorded contracts stay fixed for this rebuild.

Source preparation uses the existing whole-image `units --prepare
--preserve-source-bodies` compiler mode to retain argument contracts and the
default E/F policy before cutting components. The scope compiler applies C,
then the A/B argument rules to that source. D is observed from the compiled
operations. The source configuration's `contracts` field, the Python
`contracts` argument or `runtime.link.image --contracts` names a JSON recipe with
`commands` (compiler command arrays using `{input}` and `{output}`),
`scope_tool` and `image_btf`. These commands emit the existing BTF contracts
before entry packaging. The scope tool's `--component-records IMAGE_BTF IR`
mode records every member's own policy, options and context assumptions in
one read. Missing metadata remains unrecorded. Scope records accompany each
function copy in the transaction result; they do not replace verifier
acceptance or prove native callees.
The former `environment.EBPFOS_IMAGE_CONTRACTS` selector is no longer read;
move its existing recipe path to `contracts`. Leaving it unspecified runs
the existing packaging path without the optional recipe.

The C++ extractor reads source IR once and cuts catalog members together,
copying only their bodies and referenced values.
Calls leaving a group keep their source instructions and C register ABI,
and become typed `.ksyms` imports of the original native entries. In the
trusted tier the upstream loader resolves those imports without a safety
proof or a new kfunc registration. It still performs ordinary relocation,
prototype preparation and JIT fixups. These imports target entries covered
by the same image transaction when the callee also has an eBPF version.
Specialized or missing source prototypes remain compiler refusals.
Named Linux data remains for the existing native storage binder; it is not
copied into private maps.

The output contains `entries.json`, the explicit native groups in
`native.json`, compiler commands and raw errors, and `image.tsv` when there
are compiled entries. An unresolved discovered group or failed compiler
stage leaves the entire inseparable group native. IR intermediates stay in
`/var/tmp` and are removed after compilation; objects and raw diagnostics stay
in the requested output directory. This is preparation;
only running the loader publishes the resulting entries in one transaction.

Recipes can give `target_resolver` and `image_btf` to resolve the compiled
entries against the execution image before writing the plan. Build the
resolver with `tools/compiler.py whole-kernel build-native-targets PATH`.
It uses V's native definition names and retains the actual BTF function IDs.
An absent or ambiguous declaration leaves preparation incomplete, with the
unresolved source and native names in `targets.json`; it publishes nothing.

`tools/compiler.py whole-kernel build-source-image SOURCE CONFIG BUILD INPUTS`
builds a native Linux image and saves its full-LTO `linked-ir.bc`, `vmlinux`,
`vmlinux.btf`, `bzImage` and kernel config together. It uses LLVM 18 and the
source build's ordinary configuration; `LLVM`, `LD`, `OBJCOPY`, `PAHOLE` and
`JOBS` can select the installed tools. The supplied config needs
`CONFIG_LTO_CLANG_FULL`. The IR is the native optimizer's
output, before any verifier preparation. Use this matching IR and image for
component discovery and the source recipe. Scratch build files belong on
the node disk, and the saved inputs stay under `/workspaces`.
The command regenerates the native LTO object and `vmlinux.unstripped` so native preparation and a newly selected BTF encoder run before the final BTF IDs are resolved. The existing pahole linkage-name
patch is needed for optimized functions whose source and native names differ.
`tools/compiler.py whole-kernel build-native-linkage PATH.so` builds the
LLVM preparation pass, selected by default by the image builder; `NATIVE_LTO_PLUGIN=PATH.so` overrides it. It records final function symbols and surviving function-static allocations as their DWARF linkage names while retaining the original source names, locations and types. A fully inlined function can otherwise leave its static objects under an unnamed DWARF scope. The storage binder matches these explicit linkage names and source declarations, then retains its ordinary allocation, layout and lifetime checks. Original runtime-constant boot patch loops also fill one native capture cell per group at the same initialization point, leaving the original instructions and patch loops intact. A cell becomes read-only after initialization only when all group writers are recognized. Compiled consumers bind that cell instead of rereading the mutable source variable. These stores affect initialization only; no call or check is added to a consumer.

```sh
python3 -m runtime.link.image entries.json --out /workspaces/image
image-link --result /output/tiers.json /workspaces/image/image.tsv -- /bin/busybox sh /workload
```

Preparation references the object files through symlinks and writes a tabular
plan beside their frame records. Objects used for trusted entries must have
LLVM's `-fstack-size-section` (Clang) or `-stack-size-section` (llc) records.
The upstream LLVM reader decodes those records. Immediately before each
program load, the loader orders frame sizes by libbpf's actual BTF function
records, including linked subprograms. A missing size refuses the load.
These are trusted compiler inputs, not a proof. The kernel performs its
ordinary rewriting and JIT preparation and records the actual program tier.
Trusted calls use ordinary kernel stack frames, including recursive source
calls. The normal verifier still proves stack depth and rejects recursion;
trusted preparation instead computes the JIT's tail-call reachability to a
fixed point without a stack or termination proof.

Build against the same kernel UAPI and libbpf used for W1:

```sh
clang-18 -O2 -g -static -std=gnu11 -Wall -Wextra -Werror \
  -I KERNEL_UAPI -I kernel/tools/lib \
  runtime/link/image_link.c runtime/link/entry_bpf.c \
  runtime/link/kernel_rule.c runtime/link/cgroup_rule.c \
  LIBBPF_ARCHIVE -lelf -lz -lzstd -lpthread -o image-link
```

`callable_bindings` records a method's native callable definitions independently
of text publication. The packager retains those identities in existing
`component.target` BTF tags, including table-only methods. Both loaders use the
same provider-BTF resolver for load prototypes. The component program's source
section (or the component member's source name) remains authoritative when a
prepared native name or numeric ID is only a hint. Hints remain available when
that source identity cannot resolve. If its native FUNC record is absent,
the actual table field supplies the load FUNC_PROTO before those hints.
Publication still resolves the original callback address and checks its exact
export identity and callable contract. A field prototype alone cannot create
a text trampoline. Across overlapping union views, both loaders prefer the
declared field layout of the already named source method. Without a matching
layout, ordinary verifier/JIT processing still decides the load. An alias on that method takes
precedence when its source spelling names another native function; neither a
matching prototype nor another method's tag establishes identity. These tags
grant no verifier permission, and `entry_bindings` still alone selects text
targets.

Newly packaged load roots retain their source callable in BTF. This also lets
the existing table plan bind a method whose original pointer is NULL. The
kernel requires an exact source identity and the normal field/ABI/context
checks; older objects remain usable on populated fields.

Discovered `entry_bindings` supply the actual native target names. A source
entry may have several surviving native definitions. Repeated object/program
rows in `image.tsv` share one program load and tier decision, while every native
target remains in the same entry-link transaction. The kernel checks each target
before publication. `operations.tsv` continues to identify the callable rather
than its text targets.

Targets default to vmlinux. `--module NAME` selects a module's split BTF for
module entries. `--cgroup PATH` instead creates a verified cgroup predicate
and an ordinary rule link. Only the workload child joins that cgroup before exec. The
supervisor and peer processes keep their own selection. This uses the
kernel's task syscall cache and supports its syscall targets;
it is not global whole-image replacement. Detach restores the previous
selection even after a failed canary command.

The canary KVM test accepts `--global-bundle` in the
`runtime/tests/test_image_canary_kvm.py` entry of `--guest-config` for a prepared
full entry set. It keeps that global transaction installed while the two syscall
canary versions are selected, a peer stays on its original selection, and a
failed canary command rolls back. It then restores the global entries too.
The canary plan can also include a complete source component selected from
that image. Supplying `source-probe` in the test inputs runs its page-fault
workload before selection, inside the canary, after cgroup rollback and
after global restoration. W5 uses the original compiled `mmap` component
alongside the two marker versions, so the selected workload also exercises
a real Linux syscall body.

Relative paths in the plan resolve beside it; the workload
also starts in that directory. The owner retains every program until after
detach. Kernel stack-checked retirement can finish later, so unloading a
target module may temporarily return `EAGAIN`.

`--result PATH`, before other options, writes the transaction status, published
and restored entry counts, and one tier per source function. Entry counts include
only loaded programs with an actual text or populated table binding; load-only
retired init programs remain in `loaded_programs`. `publication_error` and
`restoration_error` retain the respective kernel errno independently of the
workload return code. A native-target lookup failure retains its errno in the
failing copy's `target_binding.error`; successful earlier bindings retain zero,
and later unattempted bindings remain null. It does not become a verifier/JIT
refusal or a kernel publication refusal. `functions.tsv`
records program membership and the declared native exceptions. A function
with several private copies takes the weakest copy's tier. Each trusted copy
keeps its normal-load error and raw verifier rejection. Successful loads retain
the verifier's scope-use diagnostics and summary without an instruction trace.
Without membership
metadata the receipt describes entry functions only. The workload runner saves
this result alongside its raw KVM output.

The workload runner stages the BPF objects and loader only in the linked boot.
Native and other baseline boots receive the workload inputs. The static
`runtime/measure/low_level_workload.c` program's `c-paths` mode repeatedly runs
syscalls, anonymous and file-backed faults, protection faults, and pipe-driven
context switches within one image transaction. Unlowerable entries stay native.
`python3 -m runtime.link.image_native --source SOURCE_BUILD --out CSV_DIRECTORY
--raw RAW_DIRECTORY` lists each native member with its holder and compiler
reason, including a native private copy whose other holders compiled.

Private helpers whose unused arguments were removed by optimization
keep their original source signature separately and use their actual argument
list in BTF. Native entry prototypes keep the original C argument layout.

Packaging also retains the reachable closure of private helpers introduced by
instruction lowering after discovery. Unrelated component bodies stay outside
that object. `runtime.link.image_rebuild --undefined-symbol 'p.lift.*'` selects
all compiled holders of the observed missing-helper class for one rebuild.

Native import preparation uses the same variable-type compatibility fallbacks
as libbpf, including equivalent flattened arrays. Missing or incompatible
imports retain their complete component natively with the binding reason.

`runtime/tests/test_image_link_kvm.py` exercises multiple objects, real
nonzero compiler frame records, both eBPF tiers, restoration after workload
failure and refusal before publication. It is a module fixture, not a
whole-kernel execution result.


The existing `test_source_live_replace` function check accepts `--config`
in the `runtime/tests/test_aot_live_kvm.py` entry of `--guest-config`, naming
a configuration with a `boot` recipe or a path to the owning workload
recipe. A separate existing `runtime` section supplies memory and timeout for
a complete producer load; native oracle mode keeps the boot settings.
`--inputs` in the same entry names its matching `entries.json`, observer and loader.
A supplied `image.tsv` reuses that producer's prepared transaction. Image,
workload and source authorities stay separate from the full-load allocation.
