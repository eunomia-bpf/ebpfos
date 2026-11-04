# Read alternatives in host callback discovery

Recorded from `results/sc-read-alternatives-20261010/`. Saved commands compile the ordinary indirect-call and object-copy/prototype fixtures with Clang at `-O1 -g`, with function specialization disabled, then run `ebpfos-indirect-discovery,verify`. Before/after IR and fixture discovery JSON are retained; exact compiler version, stock loader output and KVM execution are absent from this snapshot.

The [query extract](sc-read-alternatives-20261010.queries.csv) preserves field definitions, dependencies, call origins, targets, nullability, open/closed decisions and unknown writes. In the object-copy fixture the source method has a known body and compatible erased LLVM call shape, but its BTF prototype disagrees and the callback remains open. Copying callback storage does not remove that type or write obligation. The original CSVs in the [index](INDEX.md) retain saved command and artifact observations.

Current assessment: host discovery outputs for selected fixtures, with no canonical Linux query or completed safety/stock-admission comparison yet retained. Exact pointer alternatives must preserve source records, offsets and type obligations; an available body or LLVM prototype alone does not close a callback. The existing [signature-record lesson](../../lessons/signature-btf-records.md) records this distinction. Raw is held for the active SC producer to finish its query and comparisons.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
