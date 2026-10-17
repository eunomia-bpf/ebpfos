# First init call into pre-admitted code

Question: can an early boot entry execute compiled code before its own
verifier/JIT exists, and what services does loading new code still require?

Setup: a Linux KVM guest admits a Clang 18 constant-return BPF component and
exports its exact Linux JIT bytes. A second, minimal one-vCPU KVM test kernel
calls those bytes as its first init action. The host loader supplies long
mode, identity page tables, mapped code and a stack. The test kernel has no
allocator, tasks, interrupt controller, verifier or JIT. The code is not
rewritten, and no product JIT, interpreter or cache is introduced. The Linux
export guest uses the existing minimal L1 test image; it was built without
mitigations and its JIT emits a self-contained RET. Reuse of a different
image with return thunks would require linking those dependencies.

Result: two admitted BPF instructions, 27 exact JIT bytes; the early init call
returned 74565 (`0x12345`) as expected. The native test init image, including
serial reporting, is 472 bytes; the host's CPU/mapping setup is additional
native loader work. Cold first-call timing was 174790 virtual TSC ticks and
includes first-entry effects and scheduling; it is not function latency.

What it teaches: a *self-contained pre-admitted function* can execute before
an in-guest allocator or verifier exists. A code handoff need not itself run
the verifier. This does not boot Linux or establish that its verifier and JIT
are closure-complete compiled components. The amount of real Linux boot that
must remain outside is still unmeasured; the byte count describes this tiny
test only.

Source audit of current Linux `bpf_check` and its JIT allocator:

| Before loading new code | Concrete dependency |
|---|---|
| Writable working memory, allocation and mappings | `kvzalloc`, `vzalloc`, `kzalloc` verifier state |
| Entry identity and synchronization | token/capability queries, verifier mutex, task allocation context |
| BTF and registrations for typed operations | lazy `btf_parse_vmlinux`, program verifier ops and kfunc sets |
| Timing and randomization | `ktime_get_ns`, randomized JIT image placement |
| Executable memory and text publication | `execmem_alloc(EXECMEM_BPF)`, writable staging and RO final text |

These are source dependencies, not experiments calling the verifier before
each service initializes. Evidence is `kernel/kernel/bpf/verifier.c`
(`bpf_check`, `bpf_get_btf_vmlinux`), `kernel/kernel/bpf/core.c`
(`bpf_jit_binary_pack_alloc`, `bpf_jit_alloc_exec`) and the syscall load path.

Raw: `results/px3-bootstrap-20261010-02/` (`linux-console.log.gz`, complete
verifier log in `guest-logs.tar.gz`, `early-boot.log.gz`, compiler/disassembly
in `build.log.gz`, `summary.json`). Export image read in place:
`.build/p-rdmsr-admission-20261009/arch/x86/boot/bzImage`, Linux `7.1.8+`,
Clang/LLD 18.1.3, build #1, 2026-10-09. No canonical inputs copied.
The updated exporter was rechecked in `results/px3-bootstrap-20261010-03/`: the same 27 bytes again returned 74565 at first init.
Failed setup `-01/` reused an info struct with a nonzero translated-code
length and no translated-code buffer; querying JIT bytes needs a fresh struct.

Reproduce: `python3 experiments/proto/archive/native-abi/bootstrap-precompiled/run.py --out
results/px3-bootstrap-<unique-run>`. Optional `--image` must support exporting
self-contained JIT code; the test does not repair relocations or rewrite it.
