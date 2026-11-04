# Opaque scalar-record parameter views

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Recover a whole source-record view of an opaque parameter before address transport, using the existing complete scalar-writer proof | **1: `acpi_get_resource_memory`**, newly admitted and closure-complete in WK `235356`; compiler/image context changed together | 8,192 separate-native/eBPF KVM pairs, six observed words, zero differences; three independently checked global helpers plus entry admitted |

WK `175901` rejects the callback's unsized output prototype. Its whole local `struct resource *res = context` binding and existing scalar-writer proof recover a 64-byte physical view. Both scoped versions emit identical executable bytes; the logical C signature is preserved. Pointer-field access, conflicting/partial views, annotations and incomplete callees remain excluded. No new pointer or write contract is added.

Three positive and fifteen negative host controls pass, including reversed caller order; recovery is idempotent. Final-reader preparation reproduces both tested bitcodes byte-for-byte. The representative processes 57 verifier instructions under the unchanged 1,000,000 limit. An initial wrong-BTF-name attempt and failed host list-order control are retained and excluded.

Raw: `results/v-opaque-record-arguments-20261011/raw.tar.gz`; [71-row key CSV](OPAQUE-RECORD-ARGUMENTS-20261011.csv). LLVM 18.1.3, WK `210138` frozen stages, L1 image `2cb639d4f871` and separate canonical native image `b068d04e3e74`, reused in place. No original-body load or full-image run was launched.

[WK’s completed named delta](../../archive/history/wk-runs/wk-20261011T235356Z-named-context-delta.md) confirms the callback moves from an unsized argument-1 stop to named admission and complete closure. Canonical IR/source BTF match; prepared-function hashes, type plugin and verifier image differ. This is an observed whole-context gain, with no isolated causal attribution or new execution. The compressed row/identity readback is `results/v-opaque-record-arguments-20261011/wk-readback-20261012.json.gz`; the existing differential above supplies the representative test.
