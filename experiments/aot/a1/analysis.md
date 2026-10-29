# A1: shared x86 JIT output linked into a boot image

A1 emits relocatable objects through the same `arch/x86/net/bpf_jit_comp.c`
that compiles loaded programs. The focused image contains **366 original
function bodies: 7 verified and 359 trusted**. Its other **22,843** named
functions remain native. The final image table and CSV agree. This is a
pilot, not whole-image compilation or proof of the trusted/native tiers.

The 385 selected W2 source entries are the first 384 entries plus `lcm`, used
by the existing native call probe. Six KVM boots alternate the separate
native and AOT images over three cycles. All 21 comparisons match: BusyBox,
syscalls, page faults, context switches and three direct-call probes per
cycle. Each call probe invokes the replaced `lcm` 131,072 times; the nine
AOT probes total 1,179,648 calls. This establishes execution of that trusted
body. It does not establish that every installed body executed. Raw output:
`results/aot-a1/linked-pilot-matched/`; extracts: [runs.csv](runs.csv) and
[calls.csv](calls.csv).

The median measured call-loop cost is 63.66 ns/call native and 72.08 ns/call
AOT, with nine samples per arm. These windows include the native caller
loop and the native `gcd` dependency, under a shared host. They are a bounded
functional/per-call observation, not a whole-kernel performance result.

The [object contract](../../../runtime/aot/a1-format.md) specifies ELF64
`ET_REL`, one `.text.<original BTF function name>` per object, ordinary ELF
symbols and RELA records. Calls, tail targets, kfunc/native callees, data
addresses and constant callx targets use named relocations; `%gs:this_cpu_off`
uses `R_X86_64_32S`. Explicit materialized BTF IDs carry a named kind/type
reference for final-image resolution. Export validates that explicit operand
descriptions match the verifier's input values. The request copies emission
state and leaves the loaded program unchanged. No new call-path check or
separate JIT/cache is introduced.

The verifier now retains symbolic ldimm64 origin before clearing pseudo
source tags. A KVM regression first reproduced an integer equal to
`__bpf_call_base` becoming a spurious pointer relocation; the fixed exporter
retains the integer. Further controls cover native data (`jiffies_64`), a
per-CPU symbol in a subprogram, the `%gs` displacement, symbolic BTF IDs,
refusal of changed values, and matching live results before/after export.
Raw: `results/aot-a1/scalar-before/` and `symbolic-complete/`.

The object finisher writes Linux alternatives and jump-label records using
rewritten BPF instruction locations, and lets objtool produce static-call
sites from the native trampoline/key conventions. Batch export requires
mappings for native patch sites; a missing mapping retains the whole native
function. It never copies a native instruction offset onto different code.
A separate KVM module control links four actual exported fixture bodies
through AOTLINK and the normal module linker. The native kernel applies an
LFENCE alternative, disables/re-enables a static key, and updates/restores
a static call. All seven result checks pass (`checks=127`). This exercises
native module patchers; it is not an additional boot-image function count.
Raw: `results/aot-a1/patch-probe-3/`. The earlier module preparation failures
retain duplicate objtool-table warnings and a missing native-context symbol;
the final control uses the production merge path and native entry padding.

All selected objects pass objtool with stack, ORC, IBT, static-call and
noinstr checks, with warnings treated as errors. Separate hardened-config
controls retain canonical return/indirect thunk references and a frame over
512 bytes. Host controls independently resolve patch records with the ELF
linker and reject an instrumented call in `.noinstr.text`. The final kernel
objtool pass rebuilds combined metadata. Its three existing native
KOperation warnings also occur in the native baseline (CLD/UACCESS wrappers);
this is not a claim of a warning-free native kernel.

| Remaining selected entries | Count | Treatment |
|---|---:|---|
| Object load/import preparation fails | 16 | Original native body |
| Instance-owned constant-map storage has no final native symbol | 2 | Whole function native (`ERR_getErrorString`, `ZSTD_versionString`) |
| Objtool rejects an unreachable epilogue after a noreturn import | 1 | Whole function native (`__module_put_and_kthread_exit`) |

These explain all 19 selected entries without an emitted replacement.
The raw loader records and `objects-matched/functions.csv` retain refusals.
The exporter also refuses unsupported opaque KOperation address encoders,
private/arena storage, instruction-array indirect jumps, exception-boundary
frames and kCFI/FineIBT preambles without a source contract. These are
reported native exceptions, not frozen guest addresses or successful proofs.

The producer/native/AOT sources share the retained f8028eed89ee archive,
A1's symbolic-origin changes published as kernel 01e888d2e074, and AOTLINK's
bee26eb6c2df init-section tool fix. Export guest and linked image use the
same JIT source. The native/AOT pilot uses the W2 source configuration, full
Clang LTO, IBT and ORC. The separate mitigation-enabled producer control
uses its recorded config. Builds use Ubuntu Clang/LLD 18.1.3. Source BPF
objects retain W2's actual `w2-unreachable/bpf-codegen` and compilation
recipe in `/workspaces/wk-inputs/w2-context/recipe.json`; they are not
attributed to a new compiler. Inputs and commands are in [config.json](config.json).
The image links used AOTLINK's active shared-checkout fixes for native table
layouts and instruction-relative references. A2 owns publishing those changes;
A1 does not claim A2 is complete. Their source delta and decoder are retained
in `results/aot-a1/aotlink-pilot-working.patch` and `aotlink-x86*` alongside
the raw image run. The committed A1 object interface is the handoff.


Two failed image attempts matter. The initial defconfig image used a
`task_struct` callback offset of 0xb38 against W2 code using 0x7f0 and crashed
in task release. The matched-configuration build restores the correct
layout, and export now rejects source/image configuration differences.
The first incremental matched link also kept its old identity output:
manifest changes were invisible to Kbuild. The build driver now removes its
generated `vmlinux.o` before each AOT/BTF relink. Neither failed attempt gets
successful AOT execution credit. Raw: `linked-pilot-first/` and
`image-jit-build.log` under `results/aot-a1/`.

Validation: `make -j2 test LIT_JOBS=4` passes: 1,648 host tests and
350 compiler tests, with 11/199 skips or unsupported cases respectively.
The five focused patch/export controls and the real KVM checks above pass.
Raw full-suite output is `results/aot-a1/make-test-final.log` (exit 0).
The preceding unrelated compiler idempotency failure and its passing retry
remain recorded; neither is attributed to A1.
