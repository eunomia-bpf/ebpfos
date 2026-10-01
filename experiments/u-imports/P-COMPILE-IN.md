# P x86-IR transitive compile-in trial, 2026-10-01

Input: P round-9's 37 BPF codegen objects and the exact Clang x86 Kbuild
under `results/p-planner-20261001/build/` (Clang 18.1.3; vmlinux SHA-256
`da6a3d3c7df3150d6ed1c069f3ea39fc3c57480d93435175883a01679bc4b100`).
Inventory removes module-level asm metadata only from an analysis copy of IR
and excludes already-bound `.ksyms` declarations. The codegen IR is unchanged.

| Measure | Result |
| --- | ---: |
| Live starting imports | 346 occurrences, 175 names |
| Unique same-build C definitions | 164 names in 60 compiled provider units |
| Original imports defined after linking | 324 occurrences, 164 names |
| Original imports removed by global DCE | 6 occurrences |
| Original imports still external | 16 occurrences, 8 names |
| Compiled component exports bound | 0 |
| Native donor wrappers added | 0 |

Of the 16 remaining original occurrences, 12 are generated operations or
aggregate ABI imports, two are C state, and two call `snprintf`, whose build
has ambiguous definitions. The first expansion exposes 10,294 reachable
inline-asm call-site occurrences across 32 component copies. Two distinct
assembly-provided symbols also appear at the frontier. A second expansion of
ramfs compiled `arch_get_unmapped_area` and its top-down variant from
`arch/x86/kernel/sys_x86_64.c`; it exposed eight more inline-asm sites and a
six-argument local ABI failure. Thus 33/37 closures end at a KOperation or
ABI codegen frontier. These call-site totals include repeated C copied into
different components, not 10,302 distinct machine operations. The remaining
inline asm has 294 distinct text/constraint forms (292 with nonempty asm),
recorded in `P-KOPERATIONS.tsv` with site and component counts. Raw per-call
IR and containing function are under `results/u-imports-auto-20261001/` for P.

At the recursive frontier, there are 5,046 unresolved symbol
occurrences (1,332 names): 4,015 C function references (1,182 names), 913 C
state references (138 names), 14 references to two assembly-provided symbols,
71 generated-operation references (seven names), and 33 references to three
linker-defined symbols without a leaf C/assembly owner. The C functions are
pending further compile-in after the KOperation stops. The state references
need admitted arena roots. No native donor binding was installed, so the
binding-table donor count did not rise; the three linker-defined symbols are
unresolved donor/state candidates, not claimed native bindings.

Four objects still emit BPF ELF after the ramfs expansion. A real four-vCPU
KVM guest (Linux `7.1.8-00168-g8d3607b8e544-dirty`, image SHA-256
`94de0acf10766dd424c260c1ff353965a514fc514f98757d74854bcc47d2d680`)
tried all four: two stop at
missing external BTF, one at a missing program type, and one loads an object
with no recognized program. **Zero programs reached the stock verifier; no
component ran or took over.** Arena compat would provide isolation, not
verification. Raw output: `results/u-imports-p-live-20261001/`,
`results/u-imports-live-providers-20261001/`,
`results/u-imports-auto-20261001/`,
`results/u-imports-auto-frontier-20261001/`, and
`results/u-imports-auto-kvm-20261001/guest.log`.
The guest image was built after P's Clang IR snapshot; full layout parity
between them was not re-established in this trial.

## Global-subprogram and state-safe retry

U now promotes surviving C definitions to global BPF subprograms after P's
closure/DCE pass and removes inherited kernel text sections from those
subprograms. Recursive discovery continues along C edges even when another
path has inline assembly. Each intermediate IR is released before the next
link. A retained native writable global stops object emission unless it has
an admitted arena/map root; no such root was supplied for this P batch.

The 37-object bounded first pass at `results/u-imports-state-20261001/`
still defines 324/346 starting import occurrences. Six more are removed by
DCE; 16 stay external. Its reachable frontier has 5,034 unit-symbol rows:

| Frontier class | Rows | Distinct names |
| --- | ---: | ---: |
| Same-build C function, pending further compile-in | 4,008 | 1,173 |
| C state, pending arena root | 909 | 137 |
| Assembly-provided symbol | 14 | 2 |
| Generated operation | 70 | 7 |
| Linker-defined symbol without a leaf owner | 33 | 3 |

There are 10,294 reachable inline-asm call sites in 32 objects, in addition
to the symbol frontier. Thirty closures have retained writable globals
(2,198 unit-global rows, 1,266 distinct names) and stop before BPF emission.
Two fail BPF codegen on unlowered x86 assembly/register operations. Five
emit BPF objects; the ramfs object still has two unresolved C callees, so
its codegen success is not a closed component. Zero compiled-component
exports and zero native donor calls were bound. The 4,008 pending C rows are
**not** counted as donor bindings or as measured `D_L`.

A focused unrestricted recursion for `generic_ro_fops` compiled both
`kernel/locking/qspinlock.c` and `kernel/locking/mutex.c`, then stopped on
five unadmitted writable globals; its 10 retained functions are global
subprograms. Raw: `results/u-imports-cache-smoke-20261001/` and
`results/u-imports-subprogram-readwrite-20261001/`. The unrestricted AIO
expansion reached 118 further provider translation units in two rounds;
the trial was interrupted before closure because its intermediate IR and
provider set exhausted the shared build-space headroom. It is not included
in the 37-object counts.

The five emitted objects were retried in a real four-vCPU KVM guest at
`results/u-imports-state-kvm-20261001/guest.log` (Linux
`7.1.8-00178-gdbabc2008c7d-dirty`, image SHA-256
`4b0b1d9b058fac9af2d80e864feac0ce2fd8bfdeeb1a976dc666c11dbb3b641a`).
Three stop at missing external BTF, one at an untyped `.text` entry, and
one loads an object with no recognized program. **Zero programs reached
the stock verifier or executed.** This image is newer than P's IR build;
layout parity with that build was not established. Arena compat provides
isolation, not verification.

## Reachability-preserving provider closure

Whole translation-unit linking retained unrelated source code and globals.
U now internalizes every provider definition except the imported function
roots, drops `llvm.used` export metadata, and runs LLVM global DCE before
linking. This keeps referenced constant and writable global definitions.
The earlier `llvm-extract` trial omitted those global definitions; its raw
directories carry `INVALID.txt` and none of its apparent state reductions
are counted here. A same-name static printk helper from two provider units
links as two local definitions under the corrected pass.

The corrected 37-object run at `results/u-imports-closure-37-20261001/`
still defines 324/346 starting import occurrences. Thirty objects stop on
unadmitted writable state, two fail BPF codegen, and five emit ELFs. The
retained closures have 6,946 inline-asm sites (230 forms), versus 10,294
before provider slicing. Writable state has 1,827 unit-global rows (1,196
names), versus 2,198 before slicing. These remain real blockers.

| Unresolved frontier | Unit-symbol rows | Distinct names |
| --- | ---: | ---: |
| Same-build C function, pending further compile-in | 3,727 | 1,166 |
| C state, pending admitted arena root | 761 | 125 |
| Assembly-provided symbol | 12 | 2 |
| Generated operation | 73 | 10 |
| Linker-defined symbol without leaf owner | 29 | 3 |

No compiled export or native donor call was bound. These pending rows are
static import candidates, not measured `D_L`. A real four-vCPU KVM guest
retried the five ELFs: three failed external BTF lookup, one had no typed
program entry, and one loaded with no recognized program. Zero programs
reached the stock verifier or executed. Raw:
`results/u-imports-closure-37-kvm-20261001/guest.log` (Linux image SHA-256
`8a71103569afcec2639c293ce5e5b4d0b1b700bfcbc091abba52045c9b1e70dd`).
This guest image is newer than the P IR snapshot; layout parity was not
established. Arena compat supplies isolation, not verification.
