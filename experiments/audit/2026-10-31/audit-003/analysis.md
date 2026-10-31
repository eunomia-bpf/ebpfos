# AUDIT-003: content-keyed shared test helpers

## Question

Can shared test helpers be reused by actual input content, while preventing a later checkout edit or rebuild from replacing a helper already selected by another test?

The operator approved AUDIT-003 and supplied the central failure log `/workspaces/.agent-state/full-test/20261031T0346Z.log`. The repair changes only the existing `tests/toolchain.py` builder, its focused tests and code-map entry.

## Setup

Used `/workspaces/.agent-state/full-test/venv/bin/python` and clang++-18. Inspected the shared main checkout; pending edits can contribute to preprocessing. A content key describes the captured build inputs, not a claim that the whole checkout is committed or corresponds to one revision.

The builder hashes compiler identity, build options and relevant environment, linked library bytes, its own implementation and captured preprocessed translation units. Compiler-generated dependency lists supply content-based cache lookup; dependency timestamps no longer decide helper reuse. On a miss, compilation consumes captured `.ii` files and a captured libbpf archive. Published helper paths contain their content keys and remain distinct across versions. A dependency change during preparation prevents the fast-lookup record from associating the captured helper with later live contents; the successful helper itself is still returned. Existing helper and libbpf locks are reused; no new scheduling mechanism is added.

The existing libbpf producer remains unchanged. This repair keys the helper on the library and exported headers it actually consumes; it does not certify a clean source revision or redesign libbpf's build system.

Host controls use real compiler output and an empty test archive to isolate helper caching. They exercise a nested-header change of equal size with nanosecond timestamps restored, changed definitions, unchanged-input reuse, retention of the prior executable, and an edit between preprocessing and compilation.

The KVM control runs the old helper, changed helper and old helper again using the same cache builder. The reused native kernel is `/workspaces/IMAGE-inputs/01-minimal-dynamic-matched/native.bzImage`, Linux 7.1.8, build #32, compiled with Ubuntu Clang/LLD 18.1.3. The guest has four CPUs and 2048 MiB RAM. Raw command, console and guest output are under `results/audit-003/kvm-final/`. This is execution evidence for helper-generation independence, not an eBPF admission or whole-kernel execution claim.

The separate no-debug reproduction retains its source and BPF objects under `/workspaces/AUDIT-inputs/build/audit003-source`. Regenerable helper artifacts remain in the existing node cache.

## Results

| Check | Result |
|---|---|
| Focused cache unit controls | 2 passed |
| Focused real KVM control | 1 passed; both generations retain their expected behavior |
| Requested five AOT files, run alone with the supplied Python | 44 passed, 2 failed |
| Remaining failures with freshly keyed packager and native reader | Reproduced: generated object has no `.BTF`; reader exits 2 |

The requested command was:

```sh
/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tools/aot/test_census.py tools/aot/test_recover_constants.py tools/aot/test_results.py tools/aot/test_source_imports.py tools/aot/test_symbols.py
```

Both remaining failures are `test_native_direct_declaration_reaches_backend_without_source_di` in `tools/aot/test_source_imports.py`, for the void and i64 cases. Commit **9e23ad4b02**, `SECTION: describe native assembly declarations through the shared physical ABI writer`, introduced this test. It passes an object without `.BTF` to `native_functions`, whose existing interface enumerates BTF functions. The fresh-helper reproduction and section listing retain this error directly. No source-packager or native-reader change is included in AUDIT-003.

The previously observed census metadata assertion does not recur in this rerun. This result uses current source fixes as well as rebuilt helpers; it does not attribute every recovered test to the cache mechanism alone.

## Limits

The requested suite is not entirely passing. The residual SECTION test/input defect remains and is identified above. The new cache unit and KVM checks pass. No full `make test`, coverage measurement, compiler-image census or kernel build was run. The cache does not make unfinished source changes into approved code; it preserves the helper corresponding to the actual captured compiler input and prevents mutable output-name substitution.

## Conclusion

AUDIT-003's helper reuse now depends on input content and uses separate output paths for different captured builds. Focused unit and real KVM tests establish the intended reuse and retained-generation behavior. The requested AOT rerun isolates the remaining missing-BTF test failures to 9e23ad4b02 for SECTION to repair.
