# VMA rotate and real callers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Find verifier contract fields through anonymous BTF records | 0/3 in scoped KVM; WK gain pending | Not executed: originals reject before execution |

The saved WK `wk-20261013T084455Z` stop is `access beyond struct rb_node at
off 24 size 8`. The verifier's `btf_offset` is inside an anonymous union;
top-level feature detection disabled the already implemented enclosing-object
contract. The generic lookup now follows anonymous records, requires support
in every retained layout, and leaves nominal selection and caller checks intact.
Five host image controls pass; named nested fields and older images refuse.

Two scoped KVM checks retain the rotate and its actual insert/delete callbacks
`__ebpfos_callback_151/152`. Baseline emits zero container contracts; the fix
emits one, with unchanged source addresses. **The rotate still stops:** its
diagnostic map caller cannot satisfy `arg#0 requires BTF object offset 136`.
Callback 151 still rejects `R6 invalid mem access 'mem_or_null'`; callback 152
still rejects `R8 invalid mem access 'scalar'`. No original execution, admission,
closure gain or BusyBox gain is claimed. These are the next barriers on this path.

For this diagnostic, 19 objects depending on `bpf_verifier.h` were rebuilt with
their saved Kbuild commands and relinked privately. That removes the mixed
7/8-member verifier records and leaves one native `vm_area_struct`. Current kernel
source was reused in place; this is not an isolated kernel/compiler gain. No
kernel patch, budget change, new KOperation, per-CPU change or whole-image run.

[CSV](VMA-REAL-CALLERS-20261013.csv) cites compressed raw
`results/v-vma-real-callers-20261013/`: both KVM serial logs, objects and verdicts,
commands, source/tool/image hashes, host controls and rebuild diagnostics.
LLVM 18.1.3; private L1 source `412d5c22e643`; prepared source from WK
`20261013T140427Z`. Raw is retained. WK measures the containing full run.
