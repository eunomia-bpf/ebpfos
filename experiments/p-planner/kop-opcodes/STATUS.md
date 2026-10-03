# Opcode KOperation batches

The generated `PAUSE` bytes and digest match the pinned live descriptor in
`kernel/kernel/ebpfos/koperation_compiler_barrier.generated.h`. The existing
descriptor loaded and executed in a real four-vCPU KVM guest with one native
emission and return value zero: `results/p-kop-opcodes/kvm/guest.log`. Image
SHA256: `e31bb1fdc4fbbd761f17782f729066b65870c7e711b7fb6621259aa164dd96f3`.
This is execution evidence for the existing PAUSE KOperation, not a new
BusyBox admission or composed takeover.

Kernel `8e4cccd9c` and parent `9a0b2e08` add the descriptor-bound typed proof
facility and `RDTSC` KOperation. LLVM MC 18.1.3 generated its nine native
bytes. Image SHA256:
`ac7479655d3384f768e660f4773c35b48681bfece3ab27c7849b82d004c1e7fe`.
The four-vCPU KVM guest admitted the proof with BTF ID 61486, found the native
sequence once in a 104-byte JIT program, and passed 16 bounded TSC comparisons
on each CPU. Raw verifier log, boot log, image hash, compiler identity, and
the shared checkout's dirty paths are in `results/p-kop-opcodes/rdtsc-kvm/`.
This bounded test does not establish a formal semantic proof, whole-tree
admission, or composed BusyBox execution. Arena compat isolation is not
verification.

The next batch adds `RDTSCP`, including the ECX TSC_AUX output. The four-vCPU
KVM image SHA256 is
`9e90ed6b7666c48c3cc8f0573eabd03e01b95c8033c6ff526e59e7695137a570`.
The guest's stock verifier admitted both TSC opcodes; each JIT image contained
one bound native sequence, and 16 TSC comparisons passed on each of four CPUs.
For `RDTSCP`, the guest also compared TSC_AUX with surrounding userspace reads
on the pinned CPU. Raw success and the earlier rejected probe with an
unreachable branch target are in `results/p-kop-opcodes/rdtsc-kvm/`. This is a
bounded same-CPU differential check, not a proof of all time-source behavior.

The `CPUID` batch uses a typed proof with a verifier checked eight-byte output.
Image SHA256 is
`27691871e16d0c3e5e6317a46b93929468dd9c78c726af807e8d406a0287a2ae`.
The stock verifier accepted all 16 probes (leaves 0, 1, 7:0, 7:1 on each of
four vCPUs); every JIT image contained one generated native sequence, and all
four output registers matched a same-CPU userspace CPUID call. The same guest
also passed the prior RDTSC/RDTSCP probes. Raw boot and verifier output is in
`results/p-kop-opcodes/cpuid-kvm/guest.log`; earlier probe failures caused by
reusing `bpf_prog_info` output fields are retained beside it.

## BusyBox order of work

The figures below are the largest `affected_executed` value for a matching
form in `experiments/p-planner/busybox-unmapped-ranked.tsv`. Rows overlap, so
they cannot be added. `experiments/a-asm/form-coverage.tsv` supplies the
independent source mnemonic inventory.

| Machine effect | Largest matching BusyBox form | Source inventory |
|---|---:|---:|
| LLVM `read_register` / `write_register` (`rsp`) | 795 each | outside inline asm |
| `cli` / `sti` | 701 each | 3 sites each |
| `pushf` / `popf` | 691 | 5 / 2 sites |
| `rdtsc` / `rdtscp` alternatives | 644 / 521 | `rdtsc`: 1 site |
| `wrmsr` / `rdmsr` | 509 / 492 | 6 / 5 sites |
| `stac` / `clac` alternatives | 496 | `clac`: 1 site |
| CR moves | 491 | `mov` spans 162 source sites, including ordinary moves |
| `invlpg` / `invpcid` | 491 each | 1 site each |
| XSAVE / XRSTOR family | 56 | `fxsave`: 2 sites |
| cache flush | 8 | `clflush`: 2 sites |
| `inb` / `outb` | 1 each | 2 / 9 sites |

`cpuid`, `hlt`, `mwait`, and `pause` have source inventory rows but no matching
unmapped BusyBox form in this table. `cpuid` and `pause` have ready descriptors.
