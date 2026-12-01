# Job 2538: retained Native address-transport paths

RQ2/RQ4/RQ5, todo 1. Host-only job 2538 reads all 692 retained final-IR
modules for the Native 2470 package's 842 entries. It returns 0 in
61.594978 seconds, with zero module errors and zero ended worker CC/LD/AR
lines. The original 77,567 first-use records remain byte-identical in all
692 module exports: 330,055,776 decompressed bytes compared by SHA256.
Every earlier inventory field also agrees. The optional transport read
adds explicit constant/SSA paths rather than replacing the earlier census.

| Observation | Count |
|---|---:|
| Retained modules / package entries | 692 / 842 |
| Modules with reader errors | 0 |
| Existing first-use records, unchanged | 77567 |
| Modules with byte-identical first-use export | 692 |
| Exported graph nodes / operand-use edges | 109201 / 78279 |
| Global-initializer terminals | 76066 |
| Instruction terminals | 1500 |
| Store-value terminals | 888 |
| Call-argument terminals | 433 |
| Derived call-callee terminals | 4 |
| Other instruction consumers, all integer comparisons | 175 |
| Derived instruction-terminal paths | 32 |
| Callback/storing-function name pairs | 132 |
| Stored callback symbol names | 47 |
| Original ELF store rows with explicit IR path | 53 / 53 |
| Exported path/edge disagreement diagnostics | 0 |

Counts include repeated definitions in different retained modules. They
are not unique Linux definitions, live callback instances or executed
stores. The original image census denominator remains unchanged.

## Where the constant arrays lead

All 76,066 global terminals are the actual named `llvm.compiler.used`
global in section `llvm.metadata`: 76,063 references to definitions and
three to declarations. There are 692 such global nodes, one per module.
The declaration records are `panic.ebpfos.va.0` in modules 222 and 251,
and `__ebpfos_scalar_computation.ext4_resize_fs.1` in module 351.

This identifies the previously unexpanded constant-array uses as compiler
retention metadata in these inputs. They are kept in the graph and the
old census; they are not counted as another 76,066 persistent kernel-object
callback stores. Existing local producer paths distinguish these globals:
`tools/aot/census_unit.cpp:286` and
`tools/componentizer/whole_kernel/split.cpp:129` handle `llvm.used` and
`llvm.compiler.used` explicitly. This observation does not discard the
separate 186 producer operations-table bindings or establish their lifetime
closure. It describes the initializers reached in this Native IR survey,
not every initializer in the kernel or the separately reconstructed tables.

## Additional stores and calls reached through explicit values

The 888 store terminals consist of all 874 earlier direct stores plus
14 derived occurrences. The latter supply these five additional name pairs:

| Callback | Containing function | Derived occurrences |
|---|---|---:|
| disable_8259A_irq | init_8259A | 4 |
| mask_and_ack_8259A | init_8259A | 4 |
| start_secondary | native_kick_ap | 4 |
| end_buffer_read_sync | ext4_read_bh | 1 |
| end_buffer_read_sync | ext4_read_bh_nowait | 1 |

The PHI and constant-ptrtoint paths for mask_and_ack_8259A and
start_secondary agree with the previously retained manual function reads.
All 53 original ELF direct-store rows now find an automatically exported
callback/containing-function store path; the earlier first-use-only
algorithm still has its original 51 direct matches and two manual paths.
`elf-store-path-joins.csv` preserves every original row and its new path
occurrence count. Names and occurrences are evidence of corresponding
source paths, not a claim that every matched source instruction executes.

Store name pairs increase from 127 to 132 and callback names from 44 to
47. Eight callback names still have declaration-store occurrences:
decrypt_work, end_buffer_write_sync, ext4_end_buffer_io_sync,
ext4_journal_bmap, ext4_journal_finish_inode_data_buffers,
ext4_journal_submit_inode_data_buffers, init_once.20843 and
wake_page_function. These are not silently treated as private definitions.
`store-pairs.csv` retains declaration counts separately.

Call arguments increase from 419 direct occurrences to 433 explicit
terminal occurrences. The additional 14 paths pass ext4_get_block or
ext4_get_block_unwritten through PHI/select values in seven module/function
occurrences. Four derived callee terminals select str2hashbuf_signed or
str2hashbuf_unsigned for two indirect call sites in module 454. All 175
other consumers are integer comparisons. Complete printed instructions
and operand positions remain in `instruction-terminals.csv`; the 32
derived instruction paths also retain every intermediate node in JSON.

## Counting paths that converge

Terminal occurrences are not in a one-to-one correspondence with the
77,567 first-use edges. In module 598, ext4_get_block reaches the same
call argument both as a direct PHI input and through a select that feeds
that PHI. The traversal visits a value once per function root. It retains
both input edges, one call-argument terminal and the separate metadata
terminal. This gives three original first uses but two terminal consumers
for that root. `converged-path-example.json` preserves the original three
records, graph nodes/edges and recorded terminal path. Total terminals
are consequently 77,566. A path is a witness to explicit use reachability,
not every feasible branch execution or a count of dynamic operations.

## Retained evidence and limits

All 692 compressed graphs are retained under `graphs/` (3,477,433 bytes),
with their hashes and counts in `graph-manifest.csv`. Module-level hash
comparisons, full inventory, exact terminal tables, the reader summary,
queue receipt and ended worker log remain beside the small result tables.
Unchanged first-use outputs already exist in the earlier full-2519 export;
the new raw outputs remain on disk as well. A standalone host report's
dry run and actual read return 0. It copies observation data and invokes
no compiler; its source hash is recorded in `queue-result.json`.

This finite read resolves explicit constant/SSA paths and the two named
ELF-to-IR matching gaps. It stops at memory stores, call consumers and
other instructions. It does not follow memory aliases, later loads,
copies, API internals, object acquisition/drain or per-object code leases.
The exported node kinds contain no alias nodes; the absence of such nodes
does not establish absence of memory aliasing. These Native inputs do not
establish the AOT package's body or ABI correspondence. Callback composition
inheritance and physical reclamation remain separate gaps.

The existing 800 retained published programs, 42 absent unpublished programs,
actual application outcomes, Native 2520 OOM, AOT 2530 OOM/partial capture
and earlier raw data remain as recorded. No guest, producer, image,
kernel, Native, toolchain, benchmark setting, paper or design changes here.
