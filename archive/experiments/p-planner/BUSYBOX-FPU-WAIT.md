# BusyBox x87 wait effect (2026-10-03)

The exact `fwait` plus exception-table form in `fpu__drop` is now a generic
L1 `fpu_wait` effect. The x86 kfunc executes the same instruction and
exception-table fixup as Linux's source; the P pass emits its ksym call.
No verifier rule or limit changed. Kernel commit: `612ea4ea0`.

The matching image is `/tmp/p-fpuwait-20261003/build/arch/x86/boot/bzImage`
(SHA-256 `bf927c34d4137f4919eff28c2d0b06d304a5ba4cb45dca4807774cbbe926fecc`);
optimized IR is `/tmp/p-fpuwait-20261003/matched-vmlinux.o.0.4.opt.bc`
(SHA-256 `ab65ec611304bb69a59a1c91eade8431781e6c2eafc1597eb72f02c11b2aefb9`).
Clang and LLVM are Ubuntu 18.1.3. The real KVM BusyBox trace completed
(`qemu-exit.txt=0`): 1,002 observed symbols, 990 exact IR matches.

| Same-image 990-function set | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Control, row 803 unmapped | 222 | 59 |
| Candidate, row 803 `effect_fpu_wait` | 225 | 59 |

The only changed table row was 803. The added BPF objects are `fpu__drop`,
`___task_rq_lock`, and `_raw_read_lock`. Only `fpu__drop` directly uses
`fwait`; the two lock results arise in their larger generated closures.
All three fail libbpf external-BTF resolution for tracepoint symbols before
verifier admission. Thus this step adds no verified function. These are
synthetic-entry load results, not composed execution. Arena compat isolation
is not verification.

Raw evidence: `results/p-fpuwait-20261003/trace/` and
`results/p-fpuwait-20261003/{control,candidate}/` (especially `coverage.tsv`,
`inputs.json`, and `guests/*/guest.log`). The previous complete matching-image
set reported 219/993 compiled and 59/993 admitted in
`results/m3-wide-pelt-20261003/candidate-full/`; its image and denominator
differ from this paired experiment.
