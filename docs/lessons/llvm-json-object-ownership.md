# LLVM JSON objects need explicit ownership when reused

The [native-symbol reader and CSV](../../experiments/p-asm-files/native-symbols-20261012.md)
initially failed to build: LLVM 18's `json::Array::push_back` accepts a
`json::Value`, while an lvalue `json::Object` does not implicitly convert.
Copy the stored object before moving that copy into the output array;
moving the stored object itself would consume data needed by later requests.

The repaired reader retains identical observations for two requests of
`__memcpy`. A reconstructed failing source/recipe and the passing duplicate
readback are compressed under `results/p-native-symbols-20261012/`.
This is a host API check, with no compiler lowering or KVM execution.

The [October15 module-readiness census/CSVs](../history/wk-runs/wk-module-readiness-20261015/analysis.md) repeats the ownership/construction boundary: passing `{{key, value}}` to a function accepting `json::Object` fails because LLVM18 makes the initializer-list constructor explicit. Construct `json::Object{{key, value}}` at the call. The actual failing/passing syntax controls and full reader recipe are compressed under `results/wk-module-readiness-20261015/`; the repaired read-only census joins all20,965 canonical functions without changing IR or measured admission.

## Borrowed names after erasing globals, October 15

The [generic entry framework](../../experiments/rt-live/analysis.md) retained
`GlobalVariable::getName()` as a borrowed StringRef in JSON rows, then erased
those globals while binding native storage. Serialization emitted corrupted
UTF-8; Python correctly refused the report. Store an owned `.str()` before
mutating or deleting the named IR object. The common storage importer now owns
all such reported names (U commit02b249cd5). The initial failure and corrected
reports remain under `results/rt-live-20261015-01/`; admission and execution
counts come from subsequent real KVM runs, not this host report repair.
