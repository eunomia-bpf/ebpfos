# Native INTEGER variadic setup — October 29

Can one generic LLVM BPF rule clear the retained variadic-setup compiler class
and move its Linux bodies out of native compilation?

All 81 affected bodies now compile. Real KVM loads and JIT-compiles 77 as
trusted eBPF, with zero verified. Four emitted bodies remain blocked during
loading and are excluded from that measured native-to-trusted gain. A separate
valid-C control runs 4,096 native/BPF comparisons across five result words
with zero differences. These are bounded comparisons, not a safety proof.

## Setup

The class follows the completed [borrowed-list repair](../c5-vaend/analysis.md):
68 residual `va_start` failures, 12 original `va_start` failures and one
variadic definition without a live `va_start`. The source is the retained
October 29 own-function image, ranked in the compiler claim table. Every
member is attempted; [functions.csv](functions.csv) records its original
failure, new compiler result, load result and JIT size. WK owns the complete
image census; this workstream does not replay its frozen admission lists.

The compiler is the upstream LLVM BPF 18.1.3 target rebuilt against Ubuntu
LLVM 18.1.3, with the repository's native ABI patches and the new
`native-varargs.patch`. The shared source pass describes the Linux x86-64
LP64 ABI with SSE, MMX and x87 disabled before removing native target features.
The backend saves the remaining native integer argument registers into a
48-byte area and initializes the original 24-byte SysV argument-list record.
Its overflow pointer starts after the named stack arguments. Definitions
without a live `va_start` use their fixed prefix. Other list layouts reach
the backend's diagnostic. No function names or call-site adapters select the
rule. The corresponding source algorithm is in LLVM's
[argument-register handling](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/X86/X86ISelLoweringCall.cpp)
and [va_start lowering](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/X86/X86ISelLowering.cpp).

The KVM image is Linux 7.1.8 #18, built with Ubuntu Clang/LLD 18.1.3 from the
retained P C4 source family, whose recorded base is `9d50604beaa1aaa55eedb350ae78161bc4bb2de4`.
It includes P's native inputs, the already-merged trusted native variadic-call
preparation from `3e21b9052`, and this workstream's trusted incoming-frame preparation
in kernel commit `62307d9cd22c3e7b1998f4ab7f6af5bb329c27a8`. It is a modified kernel,
not an unmodified upstream verifier. This is not an execution claim for every
other change at the current kernel checkout's HEAD. Exact paths, stages and
commands are in [config.json](config.json) and the raw output it references.

The first KVM control failed before execution: the native frame planner
interpreted the trailing variadic marker as a physical argument and rejected
both load attempts. Trusted frame preparation now derives the named prefix
while retaining the complete original BTF prototype. Ordinary verification
keeps its existing decision. This supplies frame layout, not argument or
memory safety authority. No runtime check is added to a Linux function.

## Results

| Complete affected class | Before | After |
|---|---:|---:|
| LLVM emits the source body | 0 | 81 |
| Successful verified loads | 0 | 0 |
| Successful trusted loads with nonzero JIT code | 0 | 77 |
| Emitted bodies blocked during loading | 0 | 4 |
| Remaining failures in this compiler class | 81 | 0 |

All 77 successful loads report trusted tier through actual program info;
JIT sizes range from 161 to 1,413 bytes. The production loader attempts
verification first. The class's successful tier transitions are therefore
77 native-to-trusted and zero native-to-verified. The four blocked bodies do
not establish compiler inability or JIT inability. A verifier rewriting
rejection remains trusted work under the repository's tier rules.

The remaining load failures are ranked separately:

| Load failure class | Bodies | Raw result |
|---|---:|---|
| Kernel preparation returns `EINVAL` before trusted preparation completes | 3 | `acpi_debug_print`, `warn_alloc`, `set_worker_desc`; the logs give no more specific cause for the final error |
| Unresolved native import | 1 | `cpu_device_create`: libbpf cannot find `device_create_release.22633` in the test image's BTF |

The frozen export driver's `loads.csv` labels failed loads `native`. That
label is not used to turn these emitted bodies into native backend failures.
Its separate AOT export requests also fail: all 154 requests return `E2BIG`
(7) with this retained image API. Their default zero tier fields are not
successful verifier verdicts. Load tiers and JIT lengths come from
`objects/loads.csv.gz` and `export.stdout.gz`, before those export requests.
The batch driver's exit status is 1, retained unchanged.

The differential control uses genuine C `va_start`, `va_arg` and `va_copy`
in both the native oracle and the compiled functions. It exercises the
register-to-stack boundary, six named register arguments, named stack
arguments, an unused variadic suffix, and signed/promoted integers and
pointers. KVM reports `4096,5,0,1,1956`: 4,096 cases, five fields, zero errors,
trusted tier and 1,956 JIT bytes. The normal verifier rejects the full
variadic prototypes; the trusted log explicitly says the safety proof is
skipped. The old backend's real failure is retained alongside the new result.

## Evidence and limits

[results.csv](results.csv) records every actual KVM run, including the initial
failed load control. Raw output is under `results/compile2-varargs/`:

- `guest-1.log`: host driver compilation failure; no KVM execution.
- `guest-2/`: first real KVM control, both loads rejected, zero comparisons.
- `guest-3/`: final real KVM differential, driver exit 0.
- `class-final/`: all 81 compiler attempts and their stage output.
- `source-loads-1/`: complete source-class KVM attempt, original errors,
  compiler-to-image KOperation relocation table and load/JIT results.
- `kernel-build.log`: native rebuild, pauses for the six-gigabyte memory
  minimum, and the original stack-size warnings; final build exit 0.

`make test` passes: 1,781 host tests and 361 compiler tests pass; 21 are skipped
and 198 unsupported. The ten focused source-ABI/backend controls also pass.
Raw `make-test.log` and `host-tests.log` retain the actual commands/results.
The normalized checked-in patch reproduces the built target exactly.

The Linux source bodies are loaded and JIT-compiled, not installed or invoked
as live replacements. This does not establish closure-complete image coverage,
a successful AOT export, BusyBox equality, performance or verification safety.
Only the bounded fixture executes both implementations. The whole-image gain
supported here is the complete affected-class result in the retained image:
77 additional source roots ready in trusted eBPF, with four honest load blocks.

The compiler class is cleared and its measured gain is accepted. The next
compiler class is claimed separately; the load failures above remain distinct
from a function that the compiler cannot lower.
