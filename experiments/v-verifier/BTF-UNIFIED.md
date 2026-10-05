# Unified BTF recovery and retained slot license, 2026-10-05

The unified recipe now builds the C++ BTF pass with libbpf and runs it before
entry generation, then after indirect dispatch before private ABI packing.
The driver retains the original cut input, cleans temporary bitcode and
records recovery failures as lowering failures. These integration edits were
included in shared-checkout commit `f2e5abd4`. Python only orchestrates the
C++ passes; no removed producer was restored or invoked.

Two new pipeline regressions use the real entry pass and LLVM BPF emitter.
An import erased through LLVM APIs fails native BTF comparison before recovery
and matches it afterwards, with unchanged executable bytes and changed BTF.
An unavailable BTF input leaves the cut bitcode intact and removes partial
outputs. Nine existing orchestration tests also pass.

## Paired canonical cut

The same 1,031 canonical roots are attempted with compiler snapshot `f2e5abd4`
and one captured authoritative cut: 188 available source units, 843 stopped
at unavailable imports. The paired narrow scalar-slot runs differ only by
enabling type recovery. They reuse one work directory and the same frozen
native ABI dictionary, matching-image inputs and compiler binaries.

| Outcome | Control | Type recovery | Type recovery + retained license |
| --- | ---: | ---: | ---: |
| Compiled slot objects | 13 | 13 | 13 |
| Stock-verifier accepted | 5 | 5 | **6** |
| Rejected (a) | 0 | 0 | 0 |
| Rejected (b) | 1 | 1 | 4 |
| Rejected (c) | 7 | 7 | 3 |

All three builds have identical first compiler outcomes: 843 extract,
168 entry and seven codegen failures. These entry failures include 126
non-scalar argument and 26 unsupported result shapes. The comparison does
not reinterpret those earlier exclusions as verifier rejections. The
[full table](btf-unified-20261005.tsv) preserves all 1,031 outcomes.

Before entry generation, recovery restores **98 import prototypes in 31 of
188 modules** and records 1,983 pointer descriptions, 86 integer-carried
descriptions and 2,001 field accesses. The 20 post-dispatch invocations restore
no further prototypes and record 43 pointer descriptions and 28 accesses.
Five of the 13 emitted objects change DWARF metadata; all 13 retain identical
BTF, executable bytes and stock verdicts. The erased-import pipeline fixture
changes emitted BTF, but no type-recovery admission gain is claimed here.

## Observed license loss at the IR origin

The paired load exposes six non-GPL restrictions. The slot pass already emits
`GPL`, but the recipe's `internalize,globaldce` removes its unreferenced global.
The previous object test manually whitelisted the license, masking the loss.
The compiler now retains its generated license with LLVM's
`appendToCompilerUsed`. The test uses the actual entry-only public API and
asserts the emitted `license` section contains `GPL\0`; it fails on the old
plugin and all six slot tests pass after the fix. No ELF repair is used.

All 13 final objects retain the license and have executable sections identical
to the preceding type-only objects. `rcu_is_cpu_rrupt_from_idle` is the sole
new admission. The other five former license failures reach three readonly
memory failures and two denied atomic KOperation imports; the existing readonly
failure remains. The remaining (c) roots are
`calc_global_load` (missing `jiffies` BTF VAR), `recalc_sigpending` and
`set_personality_64bit` (denied atomic imports). The 27-function binary audit
finds zero callx, R11 operands or invalid terminal forms.

Three real four-vCPU KVM batches complete all 39 loads and guest-end markers:
control, type-only and final license retention. The stock Linux 7.1.8 checker,
its limits and the C loader remain unchanged. Each harness returns 1 because
the pinned exit helper fails `ioperm` and QEMU returns 0; raw wire logs and
statuses are retained. LLVM/Clang: 18.1.3. Matching image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Guest libbpf SHA-256:
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

Raw compiler/source snapshots, cut inputs, recipes, regressions, all three
object sets, audit, comparisons and guest output:
`results/v-btf-unified-20261005.tar.gz`. Disposable work is removed after
archiving. The original 30 form repairs remain IR-origin fixes; this round's
additional repair retains load metadata at its IR origin.

**End counts: narrow unified cut 13 compiled / 6 accepted; rejection classes
(a)/(b)/(c) 0/4/3. Composed execution is unmeasured; V composed gain is 0.
The historical diagnostic census remains 892 compiled / 222 accepted,
classes 101/57/512, and was not reloaded or augmented by this result.**
