# First real-function code-quality control

Question: can the existing compiler provide comparable native/BPF timings for
common kernel routines, and what is the cost for an admitted scalar routine?

Setup: twenty string/conversion routines sampled from WK's completed
`wk-20261009T212020Z` table; these are common utilities, **not a measured list of
twenty hot functions**. Only `hex_to_bin` has its named own-body admission in
that table. The other nineteen have pointer, loop, prototype or entry-limit
failures; their cycles remain unmeasured. The requested twenty-hot-function
comparison is therefore still open.

The later [twenty-function trace selection](../hot-twenty-admission/README.md)
measures the actual admission prerequisites for the twenty most frequent
functions in the retained native trace: seven compile and none completely load.

For the timing control, extract the actual canonical `hex_to_bin` IR and compile
it both natively and through the saved LLVM 18.1.3 BPF passes. Run both in the
canonical stock `2d3e88d9f` KVM guest, one CPU. The native function runs in the
guest userspace harness; it is the same extracted kernel body and scalar ABI,
not a measurement of the surrounding native kernel path. A raw syscall
tracepoint executes the BPF benchmark only on `getpid`. Each of 31 samples calls
the function 4,096 times with bytes `i & 255`. No function body is rewritten.
Native and BPF sums both equal **−624**; the BPF root has a named verifier success.

| Final run, median and baseline corrected | Native | BPF |
|---|---:|---:|
| Hardware CPU cycles per call | 6.033 | 13.186 |
| Timestamp-counter ticks per call | 4.050 | 8.744 |

The BPF entry and body total 40 translated instructions and 186 JIT bytes; the
body itself is 21 BPF instructions. Admission processed 40,990 instructions,
maximum 4 states per instruction, 589 total/peak states. Hardware cycles use a
guest `PERF_COUNT_HW_CPU_CYCLES` event including user and kernel execution and
excluding the hypervisor. Native subtracts an empty counter/timer bracket;
BPF subtracts an unattached `getpid` bracket. BPF tracepoint-entry overhead is
still included and amortized over 4,096 calls. TSC ticks are reported separately
and are not CPU cycles. Samples run on one vCPU but host frequency and scheduling
are uncontrolled; earlier runs varied (6.008/12.185 cycles). This is a small
control, not a general code-quality ratio or a native-kernel-path comparison.

What it teaches: even a branch-free scalar routine can cost about twice as much
in this wrapper, and admission must precede a meaningful JIT comparison. A
verbose verifier log can prevent a load solely by exhausting its buffer; the
level-2 failure and level-1 successful attempt are both retained.

Raw: `results/proto-code-quality-20261010/`: `availability.json.gz`,
`timing-summary.txt.gz` (all 31 raw samples), `kvm/timing.tar.gz`, compressed
serial/build logs, and the small extracted `source.bc.gz`. Failed attempts and
earlier timing runs are separately named subdirectories. No canonical inputs
were copied. Reproduce:

```sh
python3 archive/experiments/proto/archive/performance/code-quality/run.py \
  --compiler .build/wk-whole-kernel/20261010T001808Z \
  --inventory results/wk-20261010T001808Z/functions.tsv.gz \
  --out results/proto-code-quality-repeat
```

The published core prototype's `boundaries` diagnostic must be built first.
