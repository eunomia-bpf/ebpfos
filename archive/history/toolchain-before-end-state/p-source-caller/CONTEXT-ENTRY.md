# Caller observations through checked context entries (2026-10-05)

The C++ source-caller lowering now recognizes `ebpfos.route.context.entry`
after the publish pass folds the native ABI forwarder into the checked
context entry. The selected source still has to be called directly and
exclusively by entries whose contract names that source. Ordinary callers,
helper-frame observations and deeper frames retain their exclusions. The
existing L1 caller query and entry-only implementation marker are reused;
observing an address adds no memory authority or kernel interface.

This clears the two roots whose first codegen diagnostic is
`returnaddress(0)` in R's completed c775 recipe. LLVM's ISD opcode 22 here is RETURNADDR. Both
`kick_process` and `uprobe_copy_process` clear that failure. The latter
retains a memcpy failure in the frozen recipe; the already-landed memcpy
lowering is excluded from this comparison. `shmem_symlink` also reaches
its next compiler failure, dynamic stack allocation, and remains uncompiled.

## Verification

Current and frozen plugins each pass 100,000 native comparisons in both
entry modes: **400,000 total**. The new context-mode fixture preserves the
actual C++ binding and typed-entry producers and changes their boundary
metadata with LLVM APIs. It tests the published metadata convention; the
cohort rebuild below runs the actual publish producer. Tests also retain
nested caller restoration, three-entry re-entry, 100 unbound fallbacks,
missing-context before-effects and unchanged deeper/helper observations.
Mismatched source contracts and additional ordinary callers remain excluded.
LLVM verification and BPF emission pass.

An initial test failure came from reusing dynamically loaded global mock
services between fixtures; the two modes now run in separate processes.
The failed output is retained. No execution of a rejected cohort object is
claimed.

## Paired measurement method

Baseline is R `cabdff8f`: **1,009 roots**, frozen C++ `e89cec60`, LLVM 18.1.3,
source c775e673d, with the same cut, entry, BTF and native ABI inputs. Only
four lines in the caller-boundary recognition change.

A C++ LLVM API inventory finds **24** source roots with `returnaddress(0)`.
All 24 are rebuilt through the full frozen compiler order, including the
actual entry and publish producers. Their five prior objects are
byte-identical. The other **742** prior compiled objects are reused verbatim:
this rule cannot change a selected source without that intrinsic. The two
existing Invalid no_cfi parse failures occur before the lifter and are
retained, as are 11 unavailable source units. A stopped broader build also
produced 35 byte-identical controls; its incomplete logs are diagnostics.
The merged table retains all 1,009 roots, and every emitted object is loaded.

The native image SHA-256 is
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
No kernel or verifier rule/budget change is needed. Large images/IR remain
under their existing build/canonical paths.

Raw evidence: `results/p-caller-residue-20261005.tar.gz` contains the native
logs, LLVM inventory, affected-root compiler logs, merged table, byte
comparisons, exact compiler configuration and stock/composed guests.

## Result

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 747 | 748 | +1 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Exercised | 17 | 17 | 0 |
| Clean running | 16 | 16 | 0 |

All **748 objects** receive a stock load attempt in four-vCPU / 3 GiB KVM.
All **747 prior objects** are byte-identical and retain exactly the same
admission verdict and diagnostic. `kick_process` rejects before processing
instructions with `recursive call from () to ()`; its preceding BTF load
fails at `FUNC kick_process ... Invalid arg#2`. Both failures are retained,
and no admission or execution of this root is claimed.

All **19 admissions** are then reloaded and bound together in one composed
guest; **17** are exercised. `kernfs_active` and `tracefs_d_revalidate` are
uncalled, and `sigaction_compat_abi` retains its **17 native fallbacks**.
These three remain excluded from the **16 clean-running** functions. There
are **3,542 compiled calls**, matching BusyBox stdout, first divergence
**-1**, and zero QEMU exits for both stock and composed runs. The baseline
has 3,881 compiled calls; invocation-count variation is not a compiler gain.

The raw merged table is `overlay/build.tsv`; `affected/build.tsv` records
all 24 rebuilds. `all-prior-object-comparison.json` and
`verdict-comparison.json` retain the comparisons. Actual emitted objects are
compressed under `.build/p-x86-active/context/objects.tar.gz`; no large image
or IR is copied into results. Source pointer checkpoints and nested retry
loops remain open work; this landing changes no loop predicate or bound.
