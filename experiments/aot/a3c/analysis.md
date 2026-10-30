# A3c: boot code in the AOT image

Can every emitted boot function run from the AOT image, starting at the first
C function, while Linux still frees init memory normally?

**Not yet.** The last booted control installs 1,134 eBPF definitions and matches
all 11 existing BusyBox/evaluation outputs. It frees init memory normally.
Regenerating every prepared boot/ref input with the MMIO width repair yields
1,151 exported bodies, but that complete supplied set fails the image link. The first C entry also has no
retained compiler input or JIT export. A3c remains blocked; this report does
not claim completion of the boot path.

## Setup

The native baseline is AOTALL's image-v9 Linux 7.1.8, captured before objtool,
with its matching source and configuration. The source inputs are the retained
October 29 census packages, not a fresh compile of the current kernel pin.
Kbuild uses Clang/LLD 18.1.3, AOTALL's function-section pass and pahole 1.31.
There is one reused build in `/workspaces/aotinit-inputs/build`.

The shared tools perform verifier-first loading and upstream JIT export in
real KVM, then the normal Kbuild link. COMPILE2's
`native-call-clobber-codegen` supplies the booted control. The later
`native-word-memory-codegen` includes the MMIO width repair; its emitted
bodies have **not** booted in this experiment. These are the repository's
extended LLVM BPF backends, not stock Clang BPF. Commands and input paths are
in [config.json](config.json) and the raw run configs.

Guests use four virtual CPUs and 2 GiB, one at a time. Native Linux boots
separately. The final booted comparison runs BusyBox, syscall, page-fault and
context-switch checks, plus the seven existing getpid measurement cases.
Only stable outputs are compared; no performance claim is made. These runs
use the existing output-only launcher policy, without requiring TSC readiness.

## Results

The table counts named definitions in `.init.text`, including added compiler
bodies. They are installed-body counts, not invocation counts.

| Step | Verified | Trusted | Native | KVM result |
|---|---:|---:|---:|---|
| Inherited init pilot | 11 | 49 | 1,688 | 11 outputs match |
| Available initcall set | 3 | 96 | 1,649 | 4 outputs match |
| Available init text, old backend | 68 | 1,052 | 787 | `gunzip` faults through R9=8 |
| Available init text, repaired call clobbers | 68 | 1,053 | 786 | 11 outputs match |
| Complete regenerated boot/ref export, including MMIO repair | — | — | — | Link fails before KVM |
| First C entry | — | — | — | No supplied body; not tested as eBPF |

The last booted whole image has **68 verified, 1,066 trusted and 22,239 native**
definitions. Its init range contains 962 replacements of the matched baseline's 1,748
init definitions, plus 159 additional eBPF definitions. Of the native image's
292 initcall table entries, 95 bind to JIT bodies and 197 remain native.
Successful exports with different initcall stub names do not replace those
native table entries.

The raw guest logs record init memory being freed: 1,064 KiB in native Linux
and 1,196 KiB in the last booted AOT control. `free_initmem` itself remains
native on its recorded compiler failure. No handoff or runtime check is added.

The historical C-only control omitted five emitted assembly bodies. That
screen has since been removed by the shared refusal work. The complete retry
now reports `AOT manifest repeats an aliased native body: memset_orig`.
These are independent functions: `memset_orig` is at `.noinstr.text+0x360`,
while `__pi_memset` is at `+0x340`. The same class also concerns grouped
`.init.text`. This is an open linker defect, not a permitted native exception.

## Remaining work and limits

[classes.csv](classes.csv) ranks the native boot/ref definitions in the last
booted control. The largest saved compiler class is missing native storage;
P now owns its ordinary-symbol relocation repair. AOTALL owns absent source
bindings, load/export failures and grouped-section linking. INLINEASM and
ASMJIT own the remaining inline assembly. The emitted variadic boot body
also receives real normal/trusted load errors of `-95` in this guest, before
instruction processing. It is no longer counted as a backend emission failure.
[handoffs.csv](handoffs.csv) retains the evidence and owners.

The actual first C call in `head_64.S` is
`__pi_startup_64_setup_gdt_idt`, before `__pi___startup_64` and
`x86_64_start_kernel`. Those position-independent C inputs are absent from
the retained export preparation. The compressed boot wrapper is outside this
retained vmlinux preparation too; no eBPF claim is made for it. `start_kernel`, `setup_arch`, `sched_init`,
`mem_init`, `rest_init` and `kernel_init` retain their saved compiler failures.
Those records describe the inputs used here, not a new result for P's current
compiler. Load and binding gaps remain unfinished work, not native-retention
policy.

The source catalog's 1,764 boot-only functions and A2's 1,748 native init
names are different populations. This experiment does not establish complete
coverage of the source catalog. A passing workload also does not establish
that every cold boot branch or installed helper ran. Trusted bodies have no
verifier safety proof.

Per-function records are [pilot-functions.csv](pilot-functions.csv),
[initcalls-functions.csv](initcalls-functions.csv),
[inittext-before-functions.csv](inittext-before-functions.csv) and
[inittext-functions.csv](inittext-functions.csv). The latter includes ref
boundaries and the installed permanent helpers. [emitted-functions.csv](emitted-functions.csv)
records the latest unlinked export separately. [runs.csv](runs.csv) contains
boot/link receipts and timings; [exports.csv](exports.csv) contains each KVM
export guest. Raw output remains under `results/aotinit-a3c/`; the inherited
pilot remains under `results/aotall-a3/init-boot/`.

## Validation

The three focused tool controls pass. Full `make test` passes with the repaired
backend: all normal host test directories complete, and **364 compiler tests
pass**, with 198 unsupported. The successful command is:

```
WK_NATIVE_CODEGEN=/workspaces/compile2-inputs/native-word-memory-codegen \
  make -j2 test PYTHON=/var/tmp/aotinit/parallel-python LIT_JOBS=4
```

The temporary Python wrapper partitions the existing pytest directories into
independent processes. It preserves normal discovery and the existing ignored
compiler fixtures. Actual failed modules receive one fresh retry. The three
objtool build failures caused by a concurrently edited `check.c` pass on that
retry; both the failures and the successful retry remain in
`results/aotinit-a3c/make-test-directories.log`. The runtime directory passes
553 tests, with four skipped and 112 guest tests deselected.

Earlier attempts retain shared-file/method collection mismatches, stale
inline-assembly test expectations, and an interrupted explicit-file collection
retry. A worker was deliberately aborted to obtain its Python stack inside
`pytest_ignore_collect`; this was a host diagnostic, not a kernel or compiler
crash. The current inline-assembly controls pass separately. No earlier failed
full run is counted as a passing one. [tests.csv](tests.csv) records the attempts.

The prepared C boot control is useful evidence, but the complete emitted
image and the first-C requirement are not delivered. A3c cannot be marked done.
