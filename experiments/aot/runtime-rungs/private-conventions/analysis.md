# Private calling conventions in retained caller bodies

## Question

Can the shared source-import linker keep a compiler-private callee in its compiled holder when native ELF retains the same symbol, without treating that spelling as a callable native C interface?

## Setup

The full matching Native9 runtime attempt completed verifier-first loading and trusted retries, then failed before publication: `native target entry_prepare: No such file or directory (-2)`. The retained ELF contains that function, native BTF omits its FUNC, and native DWARF records `DW_CC_nocall`. Its compiled caller retains a `fastcc` declaration and calls. The actual target diagnostics are in `results/link-rung1-cursor-runtime/private-target-diagnostics.json`; the full failed transaction and raw guest output remain alongside them. No live publication, linked workload or restoration occurred.

The existing component reader already assigns private native conventions to holders. The existing source-import linker, however, previously retained a native import whenever its spelling appeared in the native set. It now resolves non-C calling conventions through the same retained-provider closure used for missing native and register-view callees. The compiler still checks the exact function type and calling convention. Ordinary C imports preserve their native boundary. No function selection, second compiler pipeline, native-symbol bypass or call-path check is added.

The existing host tests retain missing-callee, native-C, transitive provider, shared-provider and incompatible-interface controls. They now also exercise private calls with native-present names, both before and after `.ksyms` packaging, and retained-package refresh. No host test item is added. The existing real KVM import-closure check now uses that native-present private interface, exports its actual compiled callee and compares linked execution with the native object. Its final emission explicitly uses the qualified production backend even when the prepared import closure is unchanged; stock LLVM emission remains a host preparation diagnostic.

The guest uses the retained Native49 kernel, KVM and 2048 MiB. Backend, exporter and image paths and SHA256 values are in `results/link-rung1-private-imports/inputs.json`; the exact locked host and KVM commands are in `input-commands.json` there. Source frontend and host diagnostics use LLVM 18. Native and JIT guest stdout, load/export diagnostics and terminal return codes are retained under the same raw directory.

## Results

| Check | Result | Raw evidence |
|---|---|---|
| Original full Native9 runtime | Target lookup failed after body loading, before publication | `results/link-rung1-cursor-runtime/runtime-status.json`, `runtime/linked/` |
| Existing host import and retained-package controls | Pass | `results/link-rung1-private-imports/host-status.json`, `host.log` |
| Production object load/export in Native49 KVM | Pass; private callee exported from compiled holder | `results/link-rung1-private-imports/kvm/guest-import-closure/export/` |
| Linked compiled execution versus native in KVM | Pass | `results/link-rung1-private-imports/kvm/guest-import-closure/execution/`, `kvm-status.json` |

## Limits and conclusion

This completes the private-convention import-closure repair. It does not complete the full-rung runtime task. The full runtime's export-derived publication list still needs the existing holder bindings rather than standalone private targets; merely suppressing a missing target would leave that obligation unproved. No full Native9 retry, native-entry replacement or restoration is claimed by this focused export/link execution check. Canonical rung1 AOT boot acceptance is separate, and IMAGE owns the rung2 continuation.

The shared linker can now compose retained private-call bodies without assuming that a native name grants a C ABI. Host and actual production KVM controls pass; original failure evidence remains intact.
