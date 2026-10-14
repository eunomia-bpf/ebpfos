# Counted-byte writer regression stop

| Rule / group | Size | Functions newly admitted | Differential test |
| --- | ---: | --- | --- |
| ACPI regression: existing pointer/count pairing, diagnostic 64-bit register adapter retaining the original low-32-bit count | 1 | **0**: outlined step rejects at instruction96, `mem_size=0 off=0 size=1`, index `0..UINT32_MAX` | Unexecuted: body rejects; zero pairs |

No compiler rule landed. The diagnostic supplies explicit size/nonnull preconditions, with a one-byte test output and checked variable count0/1. The prepared image has zero retained out-of-line uses of this function; caller inference cannot justify a finite maximum. Pair forwarding passes, but the callee still lacks an indexed writable-span proof. No 4GB map, new KOperation, verifier change or budget increase.

LLVM18.1.3/BPFv3; L1 `533673dfcfd0`. Compressed raw commands, selected original/derived IR, compiler snapshot and KVM receipt: `results/v-counted-byte-writer-20261014/`; [key CSV](COUNTED-BYTE-WRITER-STOP-20261014.csv). The previous saved negative-size rejection and host-only 4GB descriptor remain separate. **ACPI remains unrecovered; WK full-run acceptance is pending.**

Static committed-kernel-source readback also rules out an unchecked dynptr substitution: its 16,777,215-byte maximum is smaller than the paired contract's 536,870,911-byte domain; creation returns `-E2BIG` above that limit. No such lowering was implemented or executed. Source and facts: raw `helper-domain-*`.
