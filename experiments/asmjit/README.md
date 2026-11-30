# Native instruction transport controls

This family records native-sequence loading, JIT execution and comparison against native controls. The [configuration](c6/config.json) identifies compiler/kernel inputs and the [run table](c6/runs.csv) retains every attempt.

The runtime-07 record completes with rc0 after earlier missing/rc1/rc137 attempts. Its recorded pattern comparisons match, including values11,22,2,64 and the signed exception result. The later native-entry-context-fixture-kvm run records successful execution and unload, including the1/2/3 variant choices. These historical rows use named run directories rather than a queue job identifier; they describe trusted instruction transport, not verification of x86 instruction semantics.

Run the existing real-KVM differential control:

```sh
python3 -m pytest -n4 runtime/tests/test_native_sequence_kvm.py::test_native_sequence_jit
```

The test needs its configured kernel build and prepared runtime inputs; its request options select those inputs. It compares native and JIT effects and retains its own output directory. Original raw records include `results/asmjit/runtime-07` and `results/asm/native-entry-context-fixture-kvm`. The CSV preserves kernel/control distinctions and failed attempts alongside the successful control.
