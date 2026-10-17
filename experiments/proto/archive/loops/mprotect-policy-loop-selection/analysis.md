# Policy selection before a saved PTE scan

This prototype asks whether moving per-request comparison policy into an
initial branch helps the already measured `mprotect_folio_pte_batch` cut.
WK STATUS blockers/next layer, its BusyBox worklist and prior READMEs were
checked first. Historical WK184705Z records a complexity stop on six overlapping
BusyBox paths; the earlier generic cut is a control, not a new discovery.

The actual flags argument is used only through constant ANDs with 1 and 4.
Their union permits four complete source copies selected by `flags & 5`.
LLVM cleanup folds each policy's selects before the unchanged spill/cut pass.
Four saved headers retain the selection across resumption; they never resample
the staged initial argument. Source reads, PFN inversion, clipped extents,
comparison exits and READ_ONCE's volatile scratch store remain. The README
gives the exact four cuts, predecessor copies and all 80 saved words.

Raw attempts, all compressed:

- `results/proto-mprotect-policy-20261014-inspect/`: selects only this body and
  actual global from canonical IR. No build or guest.
- `-preflight/`: clone maps copy arguments but omit the existing global binding.
  Deleting the still-referenced source global leaves an invalid load. No KVM.
- `-preflight-02/`: every clone retains that binding; all objects emit. No guest
  requested. Erasure now refuses a global with remaining uses.
- `-01/`: native linking refuses duplicate `vmemmap_base` definitions, one from
  explicit extraction and one from the older fixture. No KVM. The fixture must
  declare the actual source definition rather than define another object.
- `-02/`: corrected separate native/BPF KVM completes 2,806 originals and 5,612
  compiled comparisons, zero errors. The controller consumes emitted phase
  metadata; loop order is 5/4/1/0, not clone insertion order 0/1/4/5.

The independent report reconstructs initial folio/PTE bytes, each normalized
comparison, every one of 123,142 compiled reads and all final 8,192-byte images.
It checks every captured word, including inactive versions and unused tail,
at all 49,812 selected-form pending returns: 512 words each, plus input and
all eight control words. It checks old-versus-next expected PTE/count values,
scratch stores and original-policy phases. Control records receive prefix,
argument/phase/sentinel/tail, control-word and complete input checks without a
full spill model. All 99,624 changes to staged flags preserve the original
by-value argument's behavior. Done/invalid entries are unchanged. Additional
active high-flag cases test ignored bits; zero extents stay diagnostic inputs.

This recipe loses on cost: generic versus selected uses 454→1,111 processed
instructions, 313→701 slots, 1,561→3,614 JIT bytes and 248→640 record bytes.
Pending count stays 49,812; both fixed maps remain 40,960 bytes. Both steps
and accessors have named independent checks with limit 1,000,000 unchanged.
The generic uncut control rejects at 8,193 jumps after 351,946 work. These
figures compare the complete recipes, including selected-form cleanup, not
an isolated cleanup or runtime branch price. No timing is measured.

The reused Linux 7.1.8 #6/LLVM18.1.3 image is
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
including already approved generic checker extensions and unchanged budgets.
These private source executions establish no live pointer/write authority,
page-table locking, arbitrary concurrency or compiled runtime resumption.
Snapshots, selected IR, objects, logs and histories stay compressed; temporary
work is removed. No canonical IR/BTF/image copy, product/native/KOperation
change or whole-image run; zero original WK admission/BusyBox closure credit.
