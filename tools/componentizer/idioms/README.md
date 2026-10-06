# Kernel idiom census

`census.cpp` is a read-only LLVM 18 module pass. It measures the original
matching-image IR, before component lowering, and returns
`PreservedAnalyses::all()`. It generates JSON measurements only.

Run from the repository root:

```sh
python3 experiments/m2-busybox-set/idiom-census.py \
  --outcomes-archive results/m2-unified-e8e-5bc8-20261006.tar.gz \
  --out "results/m2-idiom-$(date -u +%Y%m%dT%H%M%SZ)" --publish
python3 tools/componentizer/idioms/test_census.py \
  --plugin .build/m2-idiom-census/census.so
python3 experiments/m2-busybox-set/test_idiom_census.py
```

The Python runner builds and invokes the C++ pass, joins structured records
to recorded KVM outcomes, and renders reports. It neither parses source/IR
text nor produces code. `--reuse-census` rerenders existing JSON.

The pass uses `EBPFOS_IDIOM_COHORT` (one function per line),
`EBPFOS_IDIOM_NATIVE_SYMBOLS` (matching native-symbol TSV) and
`EBPFOS_IDIOM_OUT` (JSON destination). Invoke it through
`opt-18 -load-pass-plugin=... -passes=ebpfos-idiom-census`.

The current 1,012-function cohort and latest completed 1,020-function KVM
cohort differ. The report labels their name projection and unmeasured roots;
it does not infer new verifier admissions. Detection limits and conditional
coverage assumptions are documented in
[IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md).

Fixtures check pointer versus integer tagging, bounded versus unknown loops,
stored-address tag tests/subtraction, negative select-predicate/index/constant
cases, direct stack writes, allocation stores, IRQ locks, RCU read-side candidates,
per-CPU/reference operations, and nested types along the actual GEP path.
Assembly writes use LLVM's parsed indirect-output constraints; fixtures exclude
input-only operands, stack outputs and undirected memory clobbers.
Reference fixtures cover file, page/folio and namespace counters, with ordinary
atomic counters excluded. Counter use does not imply acquired ownership.
Native-call effect fixtures include API scopes in the callee's own inlined
body and exclude propagation through another callee's body. Debug-scope
evidence does not prove execution, scope pairing or a non-sleeping contract.
Value-flow fixtures distinguish selected values from select conditions and
GEP pointer bases from indexes, for pointer tagging and allocation sinks.
Normalized IR is compared before/after the census. Report tests check that
coverage requires the whole observed idiom set, excludes build failures and
unmeasured roots, and preserves ambiguous verifier diagnoses.
