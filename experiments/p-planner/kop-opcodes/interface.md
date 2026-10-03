# Opcode KOperation interface for lane P

Lane P passes the bound LLVM `MCInst` opcode name, concrete operand encoding,
LLVM IR call signature, and register/operand bindings after section conventions
are resolved. The KOperation generator accepts one opcode recipe only when it
has a verifier-visible eBPF proof, a native ABI, and matching semantics. It
uses LLVM MC to derive native instruction bytes from that ABI. The manifest
key is the MC opcode name, not the source assembly string; spelling variants
that parse to one opcode share one recipe. The generated header carries proof
instructions, native bytes, and a semantic digest for an L1 descriptor.

`llvm.read_register.i64` and `llvm.write_register.i64` in the measured IR use
metadata `rsp`. Map them to register-read and register-write machine operations
with the bound `RSP` operand. They need a stack ownership and continuation
proof before a KOperation can be admitted; treating them as ordinary `MOV64rr`
or dropping them changes the kernel stack. The pass should report them as
unmapped opcode semantics until that proof exists.

The first recipe is `PAUSE`, which has no architectural state change. Its proof
sets the unused return register to zero; the bound native emission is LLVM
MC's `pause` encoding followed by LLVM MC's `xor %eax,%eax`. The existing
`bpf_ebpfos_kop_compiler_barrier` descriptor already executes that semantic
operation. This generator's output is a new declarative interface, not a
second live descriptor.

`cli`, `sti`, `pushf`/`popf`, TSC, MSR, CPUID, CR moves, TLB/cache operations,
XSAVE/XRSTOR, HLT/MWAIT, port I/O, and STAC/CLAC need an eBPF proof model or a
typed L1 effect service. The current proof validator rejects helper calls
other than `get_current_task_btf`; a `return_zero` proof for any of these
would be false. Keep their opcodes visible as stops until a semantic proof and
bound native path both pass the stock verifier and execute in four-vCPU KVM.

Generate the initial header and manifest with:

```sh
python3 tools/componentizer/plan/opcode_koperation.py \
  --recipes experiments/p-planner/kop-opcodes/recipes.json \
  --candidates experiments/p-planner/kop-opcodes/candidates.json \
  --out results/p-kop-opcodes/host
```

`candidate-opcodes.tsv` contains MC identities and exemplar encodings for the
requested instruction families. Those encodings are observations for bound
operands, not general native emitters. A `semantic_proof_needed` row cannot be
lowered or loaded as a KOperation. `MOV64rr` appears twice for the `rsp`
intrinsics because register binding is part of its meaning here.

The generated `PAUSE` bytes and digest match the pinned live descriptor in
`kernel/kernel/ebpfos/koperation_compiler_barrier.generated.h`. The existing
descriptor loaded and executed in a real four-vCPU KVM guest with one native
emission and return value zero: `results/p-kop-opcodes/kvm/guest.log`. The
image SHA256 is `e31bb1fdc4fbbd761f17782f729066b65870c7e711b7fb6621259aa164dd96f3`.
This is execution evidence for the existing PAUSE KOperation, not a new
BusyBox admission or composed takeover.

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
unmapped BusyBox form in this table. `pause` already has a ready descriptor.
