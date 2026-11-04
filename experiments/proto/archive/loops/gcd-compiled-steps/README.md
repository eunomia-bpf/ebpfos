# Execute the complete binary GCD as compiled steps

**Question:** Can all four loops in the saved Linux `gcd`, with both static-key
alternatives intact, become independently admitted steps that execute correctly
through the stock BPF JIT?

**Setup:** C++ LLVM 18 cuts the actual four backedges and retains cross-block
values in a 248-byte record. Groups of 1/4/16 steps load independently on the
canonical stock guest. A separate native guest runs the complete saved source;
an existing NET-enabled test image supplies the stock syscall test-run interface
for the same BPF objects. All guests use KVM; image identities remain separate.

**Result:** Original: `infinite loop detected`, 407 processed instructions.
Step/groups: admitted at 728/743/791, with 62/64/70 states. All **29,184 completed
JIT comparisons** match the separate native results; **303,330 JIT entry calls**
have zero measured errors. There are 215,778 pending returns with record
relocation, including controls changing the input cells and static key after
the first pending return. Both source alternatives remain compiled.

**What it teaches:** Actual loop cuts can remove this verifier failure while
preserving source completion and captured values. Admission and availability
of an execution driver are separate: the canonical NET-disabled guest admits
the steps but cannot execute them through userspace test-run. This is a selected
scalar-function prototype, with no product change, WK gain or kernel boot claim.

[Short analysis](analysis.md), [admissions](admission.csv), [completion counts](summary.csv),
[input matrix](matrix.csv), [native results](native.csv), [samples](samples.csv),
[named independent checks](named-checks.csv), [attempts](attempts.csv), [guests](guests.csv).
Raw: `results/proto-gcd-compiled-steps-20261011/`, compressed and retained.
The existing [configuration lesson](../../../../../archive/lessons/feature-probe-configuration-mismatch.md)
records the failed socket loads and unavailable canonical test-run driver.

```sh
python3 experiments/proto/archive/loops/gcd-compiled-steps/run.py --out results/<fresh-run>/final
python3 experiments/proto/archive/loops/gcd-compiled-steps/extract.py --raw results/proto-gcd-compiled-steps-20261011 --out /tmp/gcd-extract
```

The extractor includes the three retained failed attempts; its published output
does not imply those failed runs executed BPF. Canonical inputs/images are read
in place, never copied. Python handles orchestration and reports; C++ handles
the LLVM transformation, fixtures and libbpf C API.
