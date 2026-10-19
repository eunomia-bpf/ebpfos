# Observe record arguments as machine words

The older tnum_step comparison stops at native binding with EPROTOTYPE on its
older image. The already existing scalar-record entry ABI accepts its emitted
three-word function on the newer measurement image. A fresh compilation of
the original configured Linux C admits and prepares it in one scoped admission
KVM; no compiler, kernel or verifier rule changes.
[Source outcome](source-outcomes.csv).

The observer had counted two C formals: a two-word record and a scalar. They
occupy three x86 integer argument registers. Reusing the existing ABI classifier
now retains all three full words in both forms; it also covers multiple records
up to the existing five-word limit. Ordinary narrow scalar and pointer classes
keep their existing masks. This changes observation only and introduces no
adapter or pointer capability. Five host cases pass. The old reader fails the
two-word-record case because it omits the third word.
[Controls](checks.csv), [all host attempts](host-attempts.csv).

A separate native/compiled pilot passes **four KVM boots / 44 workload windows /
256 retained samples**, with one active and matched function and no recursion
losses. Actual observed arms each record 7,584 entries and zero read failures.
Sixteen common argument classes retain 119 native and 116 compiled samples;
all sampled result sets agree. The rounded 30→30 ns pilot spans do not establish
zero overhead and are excluded from main coverage and prices.
[Pilot counts](pilot-summary.csv), [matched words and results](pilot-matched-classes-00.csv),
[boot checks](pilot-workload.csv).

Every arm submits the same 416 BPF programs and checks 224 accepts / 192 refusals,
including bounds and released-pointer mistakes. The submitted programs are
never executed or attached. The real verifier produces the function's input
records; no direct synthetic call to the measured function is introduced.
Ordinary BusyBox, file, pipe and process jobs also pass, and each compiled arm
restores the previous entry. Both forms use the same monotonic clock, with TSC
clocksource checks, in separate boots. A longer comparison follows separately.

Raw: `results/u-overhead-tnum-20261019/{source,pilot}/` retains commands,
original source preparation, admission, actual consumed inputs, clock checks,
entry readbacks, JIT exports and samples. `signature-controls.zip` retains the
new and old signature controls, ABI classifier and every pilot report table;
its CRC passes. Two initial host builds omit the frozen SDK's libbpf include
directory; the complete SDK build passes, and both failures remain recorded.
`results/u-overhead-entry-gaps-20261019/tnum-emitted-contract.json.gz` retains
the initial read-only check of the previous object's ABI on the newer image.
No execution or speed claim is assigned to that host check. The pilot's method
sentence still says formals; its consumed source and signature table record
the actual three machine words. Main metadata uses that terminology. Existing
LLVM18.1.3/BPF, L1 Linux7.1.8 verifier checks and budgets are unchanged. No whole
image batch ran and no canonical whole IR, BTF or image was copied. Source
annotations added: **0**.
