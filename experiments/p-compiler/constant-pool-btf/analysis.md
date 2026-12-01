# Constant-pool BTF emitted by LLVM

## Question

Can the existing LLVM BTF emitter describe and bind constant allocations,
replacing Python BTF synthesis (approved AUDIT-002)?

## Setup

The modified upstream LLVM 18.1.3 BPF target is rebuilt in the existing
`/workspaces/asm-inputs/build`, replaying `constant-pools.patch` after the
existing backend patches. Current shared headers are used; this is not a clean
compiler snapshot. `bpf-codegen --aot-pool-namespace=NAME` retains source copy
permission through the shared constant helpers. Private linkage alone supplies
no permission. The target assigns distinct section names to distinct read-only
allocations. Its existing BTF emitter retains typed DATASECs and describes
otherwise untyped allocations as byte arrays of their exact MC extent. It emits
binding DECL_TAGs and `.BPF.aot.pools` records. Relocatable immutable data remains
read-only for libbpf. No Python BTF writer remains in `constant_pools.py`.

The existing image-preparation API re-emits retained LLVM with these bindings.
Python links only the native data sidecar and its relocations; the output BPF
object is identical to the compiler output, including BTF. Existing restart and
COMDAT handling remain in the same modules. A guest failure also exposed stale
packaging metadata: the compiler now emits a direct component entry while the
manifest still named its old build-only caller. The existing section reader
now reads the actual emitted entry symbol for fresh and retained packages.
This adds no caller or runtime check.

The real KVM control uses retained Linux 7.1.8+ **#10**, built October 30 at
14:56:54 UTC, host CPU and 2048 MiB. The current shared census compiler packages
a scalar source function using the immutable table `[5,17,31,63]`; inputs from
0 through 255 compare `table[n & 3] ^ (n * 13)`. The existing exporter loads the
trusted program and exports its JIT sections. Existing native-object replacement
links the AOT body, and the paired guest executes native and AOT binaries. A
separate guest regression uses the retained legacy census compiler and actual
guest BTF to bind a scalar KOperation. Commands and exact paths are in
[config.json](config.json).

## Results

| Control | Result | Raw evidence |
|---|---|---|
| Saved target patch replay and backend build | Pass | `results/asm/compiler-pool-btf-final-configure.log`, `compiler-pool-btf-final-build.log` |
| Source permission, typed/untyped BTF and exact allocation extent | Pass | `results/asm/compiler-pool-btf-final-unit.log` |
| Distinct COMDAT allocations, pointer relocations and native data linking | Pass; host diagnostics | Same unit log |
| Python preparation preserves every BPF/BTF byte; restart and packaging | Pass | Same unit log |
| Actual KVM trusted JIT export and linked native/AOT execution | Both executions succeed: `source constant pool values agree` | `results/asm/compiler-pool-btf-final-kvm/source-constant-pool/` |
| Actual KVM KOperation binding regression with legacy entry | Pass | `results/asm/compiler-pool-btf-operation-regression-kvm/` |

[results.csv](results.csv) retains verdicts and timings. Initial prototype
failures remain raw: the parser-facing assembler accessor returned null during
codegen, a BTF integer constructor needed a DWARF encoding, and fragment layout
needed explicit initialization for the complete byte extent. The final unit
checks the exact allocation size. An old frozen compiler first stopped setup
before boot because it lacked the current native-entry option. A later real
guest load returned ENOENT for the stale entry name; execution is credited only
to the corrected final run. The original A3 failure evidence remains in the
[existing lesson](../../../archive/lessons/anonymous-machine-pool-btf.md).

## Limits

The guest executes a finite scalar-table control. Pointer relocations and
distinct COMDAT allocations have object and native-link controls; they are not
proof of every pointer-result ABI. The guest and compiler use prepared shared
inputs, not a clean source cohort. This supplies no configured-image boot,
coverage measurement, full repository test or general verifier proof. Frozen
backends used for preparation need the new option and patch; historical
binaries remain intact. Source identity and mutable storage receive no new
copying permission. Storage-reference compilation remains with its assigned
workstream.

## Conclusion

The existing LLVM target now owns constant-pool BTF descriptions and binding
metadata. Python consumes compiler decisions solely to link native data,
leaving the complete BPF object unchanged. Focused units and real KVM trusted
export plus linked native/AOT execution pass. AUDIT-002 is repaired within
this focused scope.
