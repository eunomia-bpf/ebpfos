# CPU reads and callback-storage effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode control-register reads and 10-byte descriptor loads as reads of CPU state or source data | Pending WK; two false writers removed, no immediate admission gain predicted | Existing MC controls and product pass verification pass; KVM not executed |

The C++ rule recognizes MC `MOV64rc`, `LIDT64m` and `LGDT64m` after decoding
the complete instruction stream. A control-register read changes its output
register. Descriptor loads retain their 10-byte source read; descriptor stores
and control-register writes retain unresolved effects. Adjacent stores and
changed address registers remain visible. Source instructions, ordering and
LLVM attributes stay unchanged. Architectural operands follow
[Intel's MOV description](https://cdrdv2-public.intel.com/868141/253667-089-sdm-vol-2b.pdf)
and [LGDT/LIDT description](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf).

The paired canonical C++ query removes two writer summaries in `setup_arch`:
instructions 12 and 111. **93 other assembly sites match**, including the
scheduler, context switch and clock path; **all 95 calls remain unchanged**.
Descriptor reads remain opaque because they publish a table address to CPU
state; their bounded operand supplies no encoding authority. Other writes
still keep APIC and clock target sets open. Their saved
WK ranks remain 8,922 / 8,917 compiled closures; no SC-owned regression was
reported in the completed full run. The subsequent plugin comparison's sole
admission loss is `tk_xtime_add` (U); it does not accept this SC change.

[Eight-row CSV](cpu-read-effects-20261010.csv). Raw:
`results/sc-cpu-read-effects-20261010/`, retained as the same-name `.tar.gz`:
paired `flow-*.jsonl`, frozen C++ headers/probes, `check.py`, `checks.json`,
`key.csv`, build/control logs and `product.patch`. LLVM 18.1.3 reads canonical
IR/BTF in place. No full discovery, image compilation/verifier batch or new
closure fixture was run. WK admission and separate KVM differential remain
pending; no target set is declared closed by this effect repair.
