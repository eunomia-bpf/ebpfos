# V typed-object source screen

| Rule / screen | Functions newly admitted | Differential test |
|---|---|---|
| Historical V repairs | All four remain admitted in WK `145603`; `is_x86_event` remains rejected | No rerun |
| Pushed finite symbol/argument result ABI (`2c52fc231`) | Pending containing WK `175901` | Existing representatives: 8,192 separate-native/eBPF KVM pairs each, zero differences across six words |
| Typed read-only inputs in functions with other writes; pointer joins | Withheld: no removable core rejection identified | Not run |

Host C++ diagnostics materialize only the 619 named WK pointer-provenance
rejections, including 60 CORE bodies, from canonical IR in place. None of the
60 core functions is wholly read-only. Relaxing that diagnostic gate gives
three positive argument walks: `trace_save_cmdline` still dereferences the
unchecked `savedcmd` global, `__trace_find_cmdline` has a primitive output
buffer, and `xas_init_marks` forwards a loaded xarray to writers. These are
not three promotable read-only inputs or predicted admissions.

Across the selected set, 44 observed complete-record argument walks pass
the graph predicate in functions with other writes and no pointer-producing
calls. That predicate accepts direct calls under independently checked callee
contracts; it does not prove their effects read-only. Four remaining
read-only complete-record arguments have failing walks. Actual source
readback retains unchecked pointer fields, array-capacity or enclosing-object
obligations; relaxing PHIs/layout walks alone cannot discharge them.

The final census includes 35 functions without pointer formals, omitted by
the initial argument-only output. [Key CSV](TYPED-OBJECT-SCREEN-20261011.csv)
retains all 619 functions, 960 source rows, saved WK verdicts and seven source
barrier readings. Raw host tools, outputs and scoped source extracts:
`results/v-typed-object-screen-20261011/diagnostics.tar.gz`. No production
edit, fixture, BPF load, differential or whole-image preparation/run follows.
Canonical IR/BTF/images were not copied. WK remains the sole full-run owner.
