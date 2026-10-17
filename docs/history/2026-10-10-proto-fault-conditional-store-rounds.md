# Fault conditional store — retained report

Commands retain their original repository working-directory context.

## Original report

# A fault flag controls a later store

Question: can an admitted recovered load value replace the source fault
flag when that flag controls whether a later store happens?

Setup: one native module allocates a `vmalloc` page and confirms its guard
is unmapped. Six addresses contain a nonzero word, zero, the source load's
initial sentinel, the destination's initial value, an unmapped word and a
word with four readable bytes before the guard. Native x86 MOV plus stock
`EX_TYPE_UACCESS` supplies value and fault flag. Each invocation initializes
the destination, then stores the loaded value only on success. The
destination is volatile; a counter records each conditional store, excluding
initialization. All 768 native observations finish before compiled entries.

Five Clang BPF v3 components each run 128 times per address through a stock
raw tracepoint. One uses `bpf_probe_read_kernel`'s explicit status; four
deliberately wrong controls read `timespec64.tv_sec` through stock
`bpf_rdonly_cast` and guess success from admission, nonzero value, departure
from the source sentinel, or departure from the destination's initial value.
Stores stay in private result maps. No product compiler, verifier or JIT changes.

Result: real four-vCPU x86 KVM; all five components admitted and completed
3,840 calls. The native protocol issued 512 conditional stores in 768 calls.

| Control | Stores | Wrong final destinations | BPF instructions / JIT bytes |
|---|---|---|---|
| Explicit helper status | 512 | 0 | 43 / 214 |
| Admission implies success | 768 | 256 | 38 / 209 |
| Zero implies fault | 384 | 128 | 48 / 259 |
| Source sentinel implies fault | 640 | 384 | 50 / 269 |
| Unchanged destination implies fault | 640 | 256 | 48 / 263 |

Across the four wrong controls there were 384 missed stores and 768 extra
stores, plus 1,024 wrong final destinations. The last control additionally
missed 128 valid stores while leaving exactly the expected final destination:
the valid word equaled that destination's initial value. Comparing final
values alone would miss those effects. Saved bytecode and JIT text retain
the volatile destination stores; the status control branches around the
conditional store when the helper fails. Sizes include instrumentation;
there is no timing claim.

What it teaches: preserve the source success/fault decision and effect
multiplicity, not a guessed classification of the recovered value. Valid
zero and sentinel values defeat those guesses. The helper control preserves
this bounded conditional-store protocol, although its failure value/status
is `0/-EFAULT` rather than native sentinel/1. It does not preserve a wider
source contract that observes those exact fault results. This is a private
memory/volatile-store control, not MMIO, concurrent publication, general
fault recovery, object-lifetime proof or an eBPF kernel boot.

Image: existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
GCC 13.3 / GNU ld 2.42. Components: Clang 18.1.3; controller: C++ and
libbpf's C API. The image and running BTF were read in place.

Raw: `results/px3-fault-conditional-store-20261010-01/` contains compressed
build/object disassembly, serial, verifier logs, own objects, admitted
machine bytes and JIT disassembly. The committed
[CSV extract](../../experiments/proto/archive/native-abi/fault-conditional-store/measurements.csv) retains admission, sizes and every native
and compiled count/value/status record. This sole run passed: the measured
differences are expected negative-control results, with zero unexpected errors.

```sh
python3 experiments/proto/archive/native-abi/fault-conditional-store/run.py --out results/px3-store-repeat
```
