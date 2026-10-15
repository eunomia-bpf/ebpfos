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
