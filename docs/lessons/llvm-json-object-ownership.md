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
