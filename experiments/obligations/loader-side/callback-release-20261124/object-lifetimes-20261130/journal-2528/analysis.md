# Native 2528 queue-associated journals

The retained serial contains three private release queue entries, three
matching returns, and three complete stock queue/start/end triples. Each
entry/return pair encloses exactly one stock queue with the same callback's
same-boot kallsyms symbol. There are zero boundary diagnostics, zero private
stock unmatched/pending/running records, and zero observed raw-pointer
aliases for a printed stock token. The private retire worker is exported
and observed by enabled filters, with zero events in this capture.

`queue-journals.csv` keeps every raw work pointer, printed token, queue-entry
header, physical source line and derived container base. `worker-callbacks.csv`
retains the three linked dispatch/return triples. `original-lines.json`
keeps all fifteen original event lines. `same-boot-layout.json` reads this
boot's archived repair BTF; `validation.json` records agreement with the
existing report's stock triples. Header count/code_count pairs are 614/0,
0/614 and 1/0; active is 0 and published is 1 in all three queue entries.

The corresponding raw work pointers end in 1c40, 9c40 and a640; subtracting
the BTF-established release_work offset 64 gives three queue-associated
entry_set bases. This is not a private-worker-entry register observation.
It also does not read the pointed-to program arrays, identify unique graph
membership, establish pointer non-reuse beyond these calls, or account for
physical reclamation. Per-callback version inheritance and object leases
remain separate obligations. No count is added across the two 614 headers.

Run `journal-read.py` from the parent directory with `PYTHONPATH=.` and the
original serial path saved in `summary.json`; `--dry-run` resolves the
input. The actual host read returns 0 and performs zero CC/LD/AR steps.
Original data and every application outcome remain retained.
