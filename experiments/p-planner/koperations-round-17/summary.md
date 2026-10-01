# KOperation whole-tree round 17: line metadata

This round measures an optional LLVM pass that coalesces instruction source
locations to one per function **before BPF code generation**. The pass leaves
types and function debug records in IR. It addresses an observed `Invalid
line_info` load stop when libbpf joins a synthetic entry with its `.text`
closure. It does not change eBPF instructions or verifier rules.

The input is the 30 whole-LTO closures released by round 16's `pause`
KOperation. All 30 regenerated as BPF ELF with Clang/LLVM 18.1.3; each
object retained `.BTF` and `.BTF.ext`, and its `.text` and `syscall` bytes
matched the round-16 object exactly. The pass remains optional because it
loses precise instruction source lines and this source IR came from M2's older
LTO image. The fixed 139-candidate count from round 16 remains **35 codegen,
0 verifier, 0 takeover**; it was not rerun in this metadata diagnostic.

The same four-vCPU KVM image (SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`)
loaded both sets. The guest reported Linux
`7.1.8-00193-g72237ebe70b9-dirty`, and the stock verifier accepted **3/30
before, 6/30 after**. Three new passes were `alarm_timer_wait_running`,
`common_timer_wait_running`, and `stop_machine_yield`. Nineteen original
line-info failures became three passes, twelve invalid scalar memory
accesses, three infinite-loop rejections, and one unknown-opcode rejection.
The other original failures were six missing external BTF records, one
`func_info` layout rejection, and one invalid memory access; none improved.
See [coverage.tsv](coverage.tsv) and [clusters.tsv](clusters.tsv).

This is **cross-image synthetic-entry admission**, not matching-image
whole-kernel verifier coverage, execution, differential testing, or takeover.
Arena compat provides isolation, not verification. The metadata-only
`.BTF.ext` removal diagnostic exposed six passes but is not a product rule;
the committed LLVM pass retains `.BTF.ext` and admits the same six. Raw
compiler files and KVM logs are under
`results/p-kop-20261001/metadata-ir-trial/` and
`results/p-kop-20261001/metadata-diagnostic-17-all/`.

Next: rerun on matching-image LTO IR, then address typed pointer provenance,
indirect callback ABI, and remaining `func_info` layout errors. No default
lowering change is justified until matching-image coverage is measured.
