# Source sections through AOT compilation

**Question.** Can the full configured AOT image retain the native LLVM definition's section through extraction, BPF emission, raw A1 JIT export and the Linux link, without adding modpost mismatches, and then boot and match native Linux in KVM?

The original failure is recorded in `experiments/measure/2026-10-29/section-mismatches.csv`: initcall stubs exported into ordinary text referenced init-only definitions. Section-based refusals were deleted separately in `9798778456` before implementing the mechanism.

**Setup.** Linux 7.1.8, the retained configured AOTALL source snapshot, native Clang/LLD 18.1.3 and modified upstream LLVM BPF 18.1.3. The retained source snapshot has no `.git`; no clean source-commit identity is claimed. Native build #280 supplies the native object, optimized LLVM, reference image and unchanged verifier/JIT guest together. Separate early position-independent C modules retain their compilation model. AOT build #281 uses the normal Kbuild link, objtool, modpost and BTF steps in the sole `/workspaces/SECTION-inputs/build` directory. The paired boots use real KVM, host CPUs, four virtual CPUs and 2048 MiB guest memory. The native and AOT images execute the same BusyBox pipe and numeric-sort workload. Inputs and commands are recorded in [config.json](config.json); execution results are in [results.csv](results.csv) and raw `results/section/`.

The existing shared compiler remembers each LLVM definition's section before assigning its BPF load section. The attribute survives cloning and ABI changes. Non-allocated `.BPF.native_sections` records carry it through BPF emission. The census packager writes `aot:section:<section>` BTF tags, and the upstream x86 AOT JIT emits those text and relocation section names directly, including `.init.text.<fn>`, `.exit.text.<fn>`, `.ref.text.<fn>` and `.noinstr.text.<fn>`. Explicit custom subsections retain their spelling.

Generated helpers inherit their actual callers' sections. Non-allocated `.BPF.derived_sections` records distinguish this provisional inheritance from an original LLVM definition. The existing final placement module joins callers across separate exports: a shared boot/permanent helper goes into `.text`; agreed special or custom sections remain. Escaped addresses require permanent text. Repackaging an imported helper recomputes inheritance for its new callers. Original LLVM definitions retain their own sections. These mechanisms add no instruction or check on a Linux call path.

**Results.**

| Check | Result | Raw evidence |
|---|---|---|
| Source sections and explicit subsections through the compiler/backend | Pass | `results/section/focused-private.log`, `results/section/subsections.log` |
| Raw upstream JIT ELF section families before host finishing | Pass in KVM | `results/section/raw-section-jit-kvm` |
| No-source-DI BTF regression and raw init-section native-call control | Pass | `results/section/central-source-imports-regression-unit.log`, `results/section/matched-raw-section-kvm` |
| Repackaged helper gains a permanent caller; original sections stay fixed | Pass | `results/section/derived-helper-repackage-unit.log` |
| Derived helper joins across separately packaged init/ref callers; agreed custom section retained | Unit and KVM controls pass | `results/section/derived-helper-corrected-unit.log`, `results/section/derived-helper-corrected-kvm` |
| Matching configured source and assembly KVM exports | Complete without transport failures | `results/section/matched-source-export`, `results/section/matched-assembly-export` |
| Full configured normal link | Pass; no new modpost section mismatch | `results/section/full-link-matched.log`, native baseline `results/section/matched-native-cohort-build.log` |
| Paired native #280 / AOT #281 boot and BusyBox workload | Pass; matching output and empty stderr; successful launch and workload statuses | `results/section/full-boot-matched/comparison.csv`, raw `results/section/full-boot-matched` |

Integration also repaired the existing shared-section byte-range editor and retained branches, source-symbol relocations for linker bounds, source/layout refresh, split-plan pool labels and missing-definition BTF descriptions. Existing PIC JIT support is used for early C. The source-data importer drops unrelated native module assembly; only LLVM-authorized copyable constants may be imported as data providers. The CSV retains the focused controls and failed intermediate runs for these generic repairs.

A separately rebuilt export guest previously changed private storage names. That export failed on an address-significant hidden constant without `unnamed_addr`; copying it or guessing a private suffix would not preserve its native identity. Capturing the native image, object and LLVM together and using the same image for export resolves that input mismatch. Earlier successful images and failed runs remain historical evidence, not the final result above.

**Limits.** This establishes section propagation, normal link acceptance and the exercised KVM behavior for the tested full configuration. A finite BusyBox comparison does not prove all kernel paths or whole-kernel equivalence. Programs retain the real verifier's verified/trusted verdict; no coverage measurement is reported. Native bodies remain for actual backend or upstream JIT emission failures, including the JIT's EOPNOTSUPP decision for unsupported original register-entry conventions. The native and AOT links both retain objtool advisories concerning redundant CLD and UACCESS state; these are not modpost section mismatches. All raw KVM evidence and compiler failure logs remain retained. Superseded build caches were retired with the receipts listed in the config; current images, original configured LLVM and frozen compiler inputs remain available.

**Conclusion.** The SECTION problem is solved for the tested full configuration: native LLVM sections reach the raw A1 export and final Linux link, generated helpers join their actual caller sections, and the resulting image boots and matches the native comparison workload in KVM without a new modpost mismatch.
