# Owner storage and handoff on the restored isolation image

This bounded host observation answers whether the existing storage adapters and
request handoff interfaces are present in the frozen images and in the retained
Native 2470 package used by application job 2528. It reads ELF metadata and
selected source contracts. It does not repeat the IR/call-graph surveys or run a
guest, compiler, loader or application.

Read both frozen image symbol tables for the three livepatch shadow functions,
four PLT request/handoff functions, and ten explicit owner functions. Retain
exact names, extents, config records and image digests. An absent exact symbol
does not exclude inlining, indirect routes or replacement code. Compare image
digests to 2540/2541.

Read the 842 retained package objects for map sections and their defined object
symbols, generated side-object map names, side scalar sections and default
generated lookup function names. Retain each packed-object hash and every read
error. These named conventions do not discover arbitrary custom side storage.

Record the existing first-use, deletion, reuse and callback-binding contracts.
Distinguish object storage from holding a decision/code lease, and selecting a
saved callback from entering its complete originating composition. No admission
check or new owner protocol is introduced.

Run `read.py --out RESULTS --dry-run`, then the same command without `--dry-run`.
This is a short host-only metadata read. Record actual elapsed time and zero
CC/LD/AR, with a small CSV and analysis. Paper, design, frozen inputs and existing
application outcomes remain as recorded.
