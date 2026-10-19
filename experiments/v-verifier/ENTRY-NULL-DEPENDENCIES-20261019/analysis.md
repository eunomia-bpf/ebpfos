| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Preserve checked pointer arithmetic through code generation; all4 saved NULL-entry refusals | Advanced2,new entry admissions2,newly linked2,lost0;body admissions4→4 | VT ioctls:130 compiled palette calls;64 updates/readbacks per window,all5 compiled windows match separate native |

Raw: `results/v-entry-null-20261019/`. [Per-function results](functions.csv),[identities](inputs.csv),[runtime readback](runtime/live/readback.csv),[frozen union3617→3619](runtime/headline.csv). New links are `utf8_to_utf32` and `vga_set_palette`;scheduler linked in place remains297/827. Both bit-search functions retain `no_entry_trace_site` in this image. WK's next whole-image admission delta remains pending;no whole-image batch ran here.

LLVM18 hoisted base+1/base+706 above existing NULL guards. The passthrough trial leaves both rejected root instruction streams identical. Empty tied-register identities preserve the checked address dependency and supply no pointer capability. Early and final NULL passes use the same rule. No verifier,registration,image,per-CPU lowering or budget changes. The inherited image uses BPFv4,2,048 subprograms and the1,000,000-instruction limit.

Inserted NULL checks,including private readers:UTF8 3→3,each bit search3→3,palette6→5;new checks0. Identities emit no machine operation;total root slots change108→107 and62→65,so no zero-cost claim is made. Cycles are unmeasured. [Host controls](controls.csv) retain undefined-operand refusals,optional NULL observations,zero-offset aliases and repeat-pass stability.

The shared named pipeline switches2→0→2→0,checks10 entry-byte records and restores both entries. The ordinary userspace VT workload enters through existing Linux ioctls;no kernel fixture or direct body call is added. Palette readback checks VT state,not hardware DAC contents. UTF8 has0 observed calls. [Workload checks](runtime/workload-checks.csv) retain all384 comparisons. Principal comparison:raw `baseline/` versus `release/`;other subdirectories retain diagnostic iterations.

After91850c8a9 was pushed,retired the completed owned build and raw results;[counts](retirement.csv). No canonical input was copied or removed.
