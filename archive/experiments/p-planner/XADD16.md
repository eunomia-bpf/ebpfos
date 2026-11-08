# MC XADD16rm lift on the pinned BusyBox cut

The instruction lifter now binds the `=r,=*m,0,*m` operands of 16-bit
`xaddw`, parses the expanded instruction with LLVM's X86 MC parser, and
accepts `XADD16rm`. Named `%gs:` per-CPU operands use the existing
this-CPU pointer path. Since eBPF has no 16-bit atomic RMW instruction,
the lift calls the size-checked, non-sleeping L1
`bpf_ebpfos_effect_atomic_fetch_add16` service. The service returns the
old word and performs sequentially consistent fetch-add; a bad pointer or
size returns zero. Kernel commit `33aa758df` adds and registers it. The
service object built in `/tmp/p-atomicxor8-20261003/build`.

Native x86 `xaddw` and lifted IR agreed on 100,000 seeded old-value and
memory-result comparisons each for locked and unlocked forms. The fixture
also checks that a named `%gs:` word uses helper 154 before the effect.
Existing XADD32/64 and broader MC lifter differential fixtures passed.

The complete pinned-image cut used the same 1,031-function cohort, Linux
`f696333e3`, Clang/LLVM 18.1.3, frozen cut and section passes, and the candidate
P plugin. All eight four-vCPU KVM guest batches exited zero. Against the
preceding P cut, BPF compilation moved **887 to 888** and the recorded
stock-verifier load admissions stayed **159**. Row-wise, `choose_new_asid`
is the sole compiled-verdict change; no admitted verdict changed.
The existing source-body audit classifies the 159 loader successes as
**85 source-bearing entries and 74 diagnostic probes**; the audit table is
`canonical-paired/source-audit.tsv`. Retained source instructions alone do
not establish workload execution.

| MC opcode | Sites in the selected root | Roots released | Next barrier |
| --- | ---: | ---: | --- |
| `XADD16rm` | 1 | 1 (`choose_new_asid`) | New effect absent from pinned guest BTF |

The guest reports `bpf_ebpfos_effect_atomic_fetch_add16: not found in kernel
or module BTFs`. The pinned image predates kernel commit `33aa758df`, so this
run does not execute the new effect or establish its guest admission. The
attributable change is **+1 compiled / +0 admitted / +0 composed observed**.
Composition was not rerun; the latest separate route has 26 substituted and
24 exercised providers on a different route image. Loader admissions do not
establish that BusyBox executes the source body. Arena compatibility provides
isolation, not verification.

Raw coverage, admitted objects plus the changed target, and guest logs:
`results/p-asm-xadd16-20261004/canonical-paired/`. The preceding coverage is
retained in `results/p-asm-div64-20261004.tar.gz`. The shared cleanup archived
the old plugin paths during the first attempts; those incomplete runs were
discarded. The valid run restores the same plugin binaries under
`.build/p-xadd16/` and compiles the cohort from fresh split units.
