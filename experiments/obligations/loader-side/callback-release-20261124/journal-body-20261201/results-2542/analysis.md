# Actual release-worker journal and reference slots

Native 2542 completed with return code 0 in 1413.394364904 seconds. Host
collector 2543 completed with return code 0 in 6.761135784 seconds. Both ended
worker logs contain CC/LD/AR 0/0/0. The primary snapshot is published in
37c953e701; this report adds complete application exports, actual ID joins,
same-boot layout records and the raw queue-to-worker association.

The hardware breakpoint hit the exported private release callback at
0xffffffffa0000258, in kworker/1:0, PID/TGID 23. RDI contains work
0xffff888059bafc40; work.func equals the armed address. Subtracting the
same-boot release_work offset 64 gives entry_set 0xffff888059bafc00.

| Worker-entry observation | Value |
|---|---:|
| count / code_count | 614 / 0 |
| active / published | 0 / 1 |
| Declared / captured program pointer slots | 1,228 / 1,228 |
| Nonzero / NULL slots | 1,228 / 0 |
| Adjacent pairs with identical pointers | 614 |
| Distinct bpf_prog objects | 614 |
| Aux/id/refcnt read errors | 0 |
| Observed refcnt for each distinct program | 5 |

Independent little-endian decoding of the retained pointer chunks and aux
bytes agrees with every recorded slot, ID and reference count. The even-slot
IDs and odd-slot IDs each match the controller's complete ordered list of
614 resident text-program IDs. All 614 IDs appear in the final transaction,
live inventory and rollback inventory. These are actual loaded root-program
identities, rather than a prediction from their source names.

The two occurrences of each pointer are two journal slots, not two distinct
graphs. A reference count of 5 does not identify five owners, determine which
remaining references belong to which subsystem, or measure physical memory.
The stopped snapshot does not observe the subsequent individual puts.

| Package-plan category | Programs | Published | In captured program array |
|---|---:|---:|---:|
| Text entries | 614 | 614 | 614 |
| Table-only entries | 186 | 186 | 0 |
| Unpublished table-only entries | 42 | 0 | 0 |

The 842 package rows contain 228 table-only entries, of which 186 were
published. The actual journal header also contains a nonzero tables pointer
0xffff888059bafe00 and table_count 36. Its tables and their internal program
references were **not** dumped. The stored RSV callback's known alloc root,
program 164, belongs to the table-only category and is absent from this text
array. The snapshot therefore establishes the 614 text-program references;
it does not establish the complete ownership graph of all 800 published
programs or the particular inode callback's lease. The transaction's legacy
publication mechanism label alone does not distinguish these plan categories.

Fourteen field-offset records agree with the supplied layout: ten records
come from the actual repair program's same-boot BTF, and four use retained
frozen Native vmlinux BTF because the full aux/task records are absent from
that repair BTF. Two additional same-boot work_struct records both give size
32 and func offset 24. Full selected records, offsets, source hashes and the
job's image size/mtime records are retained. These are selected layout
correspondences, not an independently hashed running-guest ELF or a claim
about every recursive ABI type.

The queue reader found three unique raw call boundaries and three complete
stock queue/start/end sequences, with no unmatched boundary or observed
printed-token alias. Exactly one boundary matches this raw work/base and the
614/0 header and program-array pointer. Its queue CPU/PID were 1/376; the
worker-entry PID was 23. No subtraction from a hashed stock `%p` token is
used. The other headers are 0/614 and 1/0 and remain separate observations.

The worker has mm NULL and active_mm 0xffff88807c4de540. This is not init_mm's
symbol address, and the snapshot does not read active_mm's view state. It
therefore does not classify the complete executing composition or its
originating application. A global context can execute published code too.
The 70.060706 ms host interval covers debugger observation and resume; it
is not the pause the application feels during a version switch.

The [application export](../../../../../final-real-applications/component-within-boot-20261123/ext4-native-2542/analysis.md)
retains the same diagnostic population: eleven complete segments, ten
updates, 842 trusted loads, 800 entries and 36 tables published/restored with
zero errors, 42 successful application builds/ELF checks/validations, 8,000
Redis key checks and PostgreSQL check return 0. All 800 published programs
remain visible at rollback and the 42 unpublished ones are absent. Reported
JIT 24,217,537 bytes and memlock 14,647,296 bytes are separate inventory
fields, not a measured physical-retention increment. No extra files were
missing from the configured export. Console scanning found no matching
OOM-kill, BUG, Oops, panic or CPU-warning line; its exact expression and
scope are recorded, rather than treated as an exhaustive kernel oracle.

This finite observation population is complete. It adds no guest replay,
producer, runtime reference, admission condition or publication rule. Prior
OOM/partial-export cases and all published measurements remain as recorded.
Per-request origin capture and callback handoff remain unimplemented; object
leases, complete table/reference ownership, all-CPU quiescence and physical
reclamation remain open.
