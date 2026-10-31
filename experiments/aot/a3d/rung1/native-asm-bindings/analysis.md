# Native symbol bindings in carried assembly

## Question

Does an assembly operand retain the native symbol named by the compiler binding when its LLVM value is an imported function-address alias? Does the shared pool preparation retire its temporary hard links when the object bytes are unchanged?

## Setup

The whole-source rung 1 export used the matching Linux 7.1.8 native image and source capture at `/workspaces/IMAGE-inputs/01-minimal-matched` (native build 24), the frozen configured-source compiler, the production component loader and the upstream verifier/JIT. The failure is retained under `results/measure-supplied-minimal-matched-20261030/01-minimal-full-verification-kvm`.

The focused control re-emits the retained ABI-restored input with the updated upstream BPF backend. It uses the same native guest, original native object, compiler frame records and production AOT exporter. The failing source example carries an assembly call to a scalar function-address import. No interrupt handler is executed by this control.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Whole-source export before repair | The verified tier rejects carried x86 bytes; the trusted JIT then fails. The saved kernel log identifies an unresolved compiler alias, `__ebpfos_native_address`. | `results/measure-supplied-minimal-matched-20261030/01-minimal-full-verification-kvm/run/kernel.log.gz` |
| Native operand binding units before repair | Tagged function and address imports retain the wrong alias; untagged controls pass. | `results/rung1-minimal/native-asm-binding-before-unit.log` |
| Focused units after repair | Native target names and relocation addends are retained for function imports, address imports and ordinary symbols. Existing source-import and native-sequence controls pass. | `results/rung1-minimal/native-asm-binding-focused-unit.log` |
| Original failing input in KVM after repair | The production loader retries the verified rejection in the trusted tier. The upstream JIT emits code and the AOT exporter writes its relocatable object. | `results/rung1-minimal/native-asm-binding-control-kvm` |
| Unchanged-object preparation before cleanup | Repeated preparation leaves a temporary hard link. | `results/rung1-minimal/native-asm-pool-cleanup-before-unit.log` |
| Pool preparation after cleanup | Copied-pool and unchanged-object units pass; the original failing source class still JITs and exports in KVM. | `results/rung1-minimal/native-asm-pool-cleanup-focused-unit.log`, `results/rung1-minimal/native-asm-pool-cleanup-kvm` |
| Complete retained-input refresh and pools | Both shared stages completed successfully; the new prepared set is ready for image export. | `results/measure-supplied-minimal-matched-20261030/01-minimal-package-status.json`, `01-minimal-pools-status.json` |

The cleanup follow-up uses the existing real-file preparation unit with both a copied pool and an unchanged scalar body. The unchanged arm failed before repair because `program.tmp.o` survived repeated preparation. Both arms now preserve their compiler bytes and leave no temporary object. Focused units pass in `results/rung1-minimal/native-asm-pool-cleanup-focused-unit.log`; the unchanged input still loads, JITs and exports in KVM at `results/rung1-minimal/native-asm-pool-cleanup-kvm`. The failed before control is retained in `native-asm-pool-cleanup-before-unit.log`.

COMPILER independently rebuilt the same binding fix and landed shared source native/JIT and direct native/AOT fixture comparisons in `a05297963b`. Those controls pass under `results/asm/native-symbol-integration-kvm` and `results/asm/native-symbol-integration-aot-kvm`; they do not execute the original interrupt path or establish full-image parity.

## Change

The existing native-import name reader now handles both functions and global address imports through one annotation reader. The native assembly emitter uses that same binding instead of printing the compiler alias. Symbol addends remain unchanged. The existing source debug reader accepts const globals so the backend can reuse it. No verifier rule or runtime check changes.

Retiring superseded objects exposed a temporary hard-link leak in the existing pool preparation. POSIX rename leaves both names when they already refer to the same inode. Preparation now removes its temporary name after replacement, covering changed and unchanged objects alike. This changes neither emitted bytes nor admission. The old emitted objects and leftover links were retired after their consumers finished; their IR, frozen backend, images and all raw results remain. The retirement receipt is `results/rung1-minimal/native-asm-binding-superseded-objects.json.gz`.

The superseded native24 prepared inputs are now stored in `/workspaces/IMAGE-inputs/01-minimal-matched/prepared-before-dynamic-capture.tar.gz`; gzip integrity passed (`results/rung4-isolation/old-prepared-archive.json`). Workspace views point to the regenerable `/var/tmp/IMAGE/native24-prepared` cache. Before replaying that historical capture, restore its original `source-compiled-and-extracted.tar.gz` under `/var/tmp`, then restore the prepared archive under `/var/tmp/IMAGE`. This retains the prepared IR, objects, constants and diagnostics without keeping expanded superseded builds on the workspace volume. Current matching native inputs, frozen images and all raw result folders stay intact. Exact recovery commands are in the parent rung config.

The first diagnostic route was incorrect: an ordinary unannotated string reader executes in the trusted tier on both the original and diagnostic guests. Its memory-contract messages did not explain the whole-source failure. Those controls and the failed diagnostic guest build remain under `results/rung1-minimal/trusted-memory-*` and `jit-diagnostic-guest-build.log`; the exploratory verifier, JIT logging and test changes were removed.

## Limits

The focused KVM check proves actual JIT emission and export of the observed failing input. It does not execute that interrupt path, establish a safety proof for trusted assembly, or establish full-rung boot parity. The complete retained packages and their constants/bindings now use the updated backend. That capture later exposed private-name drift with a separately rebuilt tool guest, recorded in the dynamic-callees report. A matching source/image recapture is now handed to MEASURE; native/AOT full-image boot comparison remains pending. MEASURE owns coverage and whole-image accounting.

## Conclusion

Native assembly relocations now consume the same native binding as ordinary eBPF symbol imports. The observed alias-resolution failure is repaired generically; rung 1 remains open until the full image boots and matches native.
