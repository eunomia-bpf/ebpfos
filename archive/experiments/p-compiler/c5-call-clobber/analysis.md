# The sixth native argument across calls — October 29

Does one generic LLVM call-clobber rule preserve the sixth argument and
retire the two native exceptions reported by the boot workstream?

Yes. Fresh old-compiler exports reproduce the NULL store in
`mas_alloc_cyclic+0x288` through native R9=0. The same two source bodies,
compiled with the fixed rule, boot and match the native BusyBox, syscall,
page-fault and context-switch workloads. The measured class gain is two
native-to-trusted source functions and zero native-to-verified. The larger
AOT cohort still needs the rebuilt compiler.

## Setup and rule

AOTBISECT's full-image failure and reduced LLVM input identify a missing
caller-clobber declaration. The native ABI uses x86 R9 for its sixth argument;
LLVM's extended BPF target represents it as R12. Its direct and indirect call
instructions still declared only the original five argument registers as
clobbered. Register allocation could consequently leave a needed value in
native R9 across another call.

`native-call-clobbers.patch` adds R12 to that existing implicit-definition
list. Register allocation then saves live values into preserved registers or
the stack. The 32-bit alias shares the same clobber. This is one generic target
rule, applied to every direct/indirect call; it adds no source-specific
adapter, runtime check or call. Code and controls are in compiler commit
`9a05de1a6963f1c6de71db38368d04cf87656e6d`.

Both compilers use the upstream LLVM BPF 18.1.3 target with the repository's
native ABI extensions, linked against Ubuntu LLVM 18.1.3. The before binary
is the retained variadic-class compiler; the after binary includes the new
call definitions and the shared compiler driver changes present at build
time. The exact paths and input recipe are in [config.json](config.json).
The backend uses the same build directory as the preceding target variant.

The valid-C control keeps 64-bit integers, a 32-bit value, a pointer and a
seventh stack argument live across nested calls. The nested callee assigns
a different sixth argument, exercising the physical clobber. The pointer
case uses two valid words: the old machine code reads the wrong one. The
native oracle and BPF version use the same C source. All comparisons execute
in one real KVM guest, on Linux 7.1.8 #18. No BPF interpreter is involved.
Four host controls separately inspect actual direct/indirect call output
for both the full register and its 32-bit alias.

The complete known Linux class is `mas_alloc_cyclic` and
`mtree_alloc_cyclic`, both with seven source/native arguments. They are
extracted from the retained October 29 source input, with the same lowering
stages for both arms. Each is emitted and exported through real KVM on the
same retained AOT image, Linux 7.1.8 #27. These fresh exports avoid the older
call-descriptor lifetime defect in AOTBISECT's initial broad cohort.

## Results

| Observation | Old call definitions | Fixed call definitions |
|---|---:|---:|
| Valid-C KVM cases | 4,096 | 4,096 |
| Compared fields per case | 4 | 4 |
| Incorrect result words | 16,384 | 0 |
| Control JIT bytes | 733 | 773 |
| Reported Linux bodies emitted, loaded and exported | 2 | 2 |
| Whole image containing those two bodies | Panic | Pass |
| Verified source bodies | 0 | 0 |

The generic rule repairs a miscompile, so object-emission counts alone do
not increase. Successful loading also did not detect the old wrong code.
The old two-body image reaches a NULL store through R9 in
`mas_alloc_cyclic+0x288`, called from `mtree_alloc_cyclic` during devtmpfs
setup. Its fresh exports use the same current export kernel as the fixed
arm. The raw failure therefore reproduces the register-liveness defect
without depending on stale earlier exports.

The fixed two-body image, Linux 7.1.8 #60, boots and matches the independent
native #27 image:

| Workload | Stable native and fixed-image output |
|---|---|
| BusyBox | `EBPFOS`, then sorted `1`, `2`, `3` |
| Syscalls | `syscall,32771,32769` |
| Page faults | `page-fault,521,65280` |
| Context switches | `context-switch,6156,2048` |

The comparison excludes the configured elapsed-time columns; this is not a
speed claim. Only these two class members are substituted in this image.
The boot reader also reports 0 verified, 2 trusted and 23,208 native image
symbols. Those symbol counts include aliases and assembly and are not the
headline C-definition denominator. The two named class members are original
C definitions, so their successful substitution retires two known native
exceptions. No full-cohort or 80-percent AOT result is claimed.

## Evidence and limits

[functions.csv](functions.csv) records both original source members and their
real load results. [results.csv](results.csv) records every KVM run/arm,
including the failed old-compiler comparison and boot. Raw output is under
`results/compile2-call-clobber/`:

- `guest-1/`: paired native/BPF execution; both load in trusted tier. Driver
  exits 10 for the old wrong values and 0 for the fixed values.
- `class/`: both source bodies through the retained compiler stages.
- `source-export-1/` and `source-export-before-1/`: fresh, successful exports
  of both arms, with original normal-verifier rejections retained.
- `aot-1/native/` and `aot-1/trial-0000/`: passing native and fixed-image
  workloads, full Kbuild output and actual tier counts.
- `aot-before-1/trial-0000/`: the reproduced kernel panic, with R9=0 and the
  original store/call trace. `panic=1` lets this failed guest terminate.

`make test` passes: 1,798 host tests and 361 compiler tests pass, with 21
skipped and 198 unsupported. The four focused preservation tests pass. The
first host control attempted an unsupported assembly-output CLI option;
`host-tests.log` retains that host-only failure. The corrected control reads
the real ELF instruction encodings; `host-tests-retry.log` records its pass.

The value checks are bounded, not a proof. Trusted execution carries no
verifier safety claim. Other members of a larger image must be regenerated
with this compiler; correcting only these two exported objects does not
repair stale exports elsewhere. The isolated whole-image comparison closes
the two reported native exceptions and accepts the generic compiler fix by
its measured class gain.
