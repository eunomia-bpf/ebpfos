# MC-bound control-register reads, 2026-10-04

Commits `0fe3d509` and `26931561` bind a single MC `MOV64rc` with source
`CR0`, `CR2`, `CR3`, or `CR4` to the corresponding typed nullary KOperation.
The image-ID probe requires both the descriptor and its typed proof service.
The scalar output is substituted in IR; writes and other control registers
remain unmapped. The binder rejects extra MC instructions.

`test_read_cr_binding.py` passed (five valid CR forms and three negative
forms). A source-lifted CR3 read generated BPF from LLVM 18.1.3 IR and loaded
through the stock verifier in the RDSEED development image. Its JIT contained
one bound `0f20d8` instruction, and `BPF_PROG_TEST_RUN` passed 16 rounds on
each of four vCPUs. The guest log includes the raw verifier trace, JIT scan,
and CPU passes at `results/p-kop-opcodes/cr-read-binding-20261004/kvm/guest.log`.
The standalone four-control-register descriptor comparison predates this
source binding and is at `results/p-kop-opcodes/read-control-registers-kvm/`.

On the pinned 1,031-function BusyBox set, the same full-feature closure
pipeline and image changed 387 to 419 ready inline-asm rows. The new rows
include the CR3 read in `flush_tlb_func`; its CR3 write remains a stop.
First-reason hub counts were unchanged: `switch_mm_irqs_off` 1,
`flush_tlb_kernel_range` 39, `flush_tlb_mm_range` 47, `flush_tlb_func` 2,
`handle_mm_fault` 13, and `arch_set_user_pkey_access` 10. **No root in these
hubs was unblocked by this landing.**

The raw ordinary closure result is 268/1,031 BPF compiled and 94/1,031
stock-verifier admitted in three four-vCPU KVM batches at
`results/q-kop-cr-read-canonical-fullfeatures-20261004/`, compared with
267/95 at `results/q-kop-rdseed-canonical-20261004/standard/`. The one new
compiled root, `irq_enter_rcu`, contains no CR read; its first failure moved
from unmapped inline asm to verifier pointer type. The one lost admission,
`d_op_flags`, also contains no CR read and now fails verifier pointer type.
Those net changes are from concurrent pipeline revisions, not this binding.
Attributable movement is **0 compiled, 0 admitted, 0 composed**. Composition
was not rerun because no canonical root was unblocked; the KVM source fixture
is an opcode execution oracle, not a composed BusyBox replacement.

The generic rerun wrapper's default variant and one full-feature invocation
with a nonexistent import-pairs path failed before a comparable measurement;
their diagnostics remain at `results/q-kop-cr-read-canonical-20261004/` and
`results/q-kop-cr-read-canonical-fullfeatures-20261004-input-error/`.
