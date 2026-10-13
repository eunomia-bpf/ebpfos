# Preserve relative cursors across returning loop entries

The generic returning-loop compiler now saves a constant-stride cursor as
its byte offset from the original base. `strnlen` and `strcmp` each need
**16 fewer bytes** of private state; their finite implementations admit
before and after. Both compilers match **2,048/2,048** separate-native results,
giving **4,096 completed comparisons**, with unchanged inputs and guards.
This establishes **0 original admission gains and 0 BusyBox closure gains**;
compiled original-entry completion and WK acceptance remain pending.

[85-row CSV](relative-cursors-20261013.csv),
[orchestration](relative-cursors-20261013.py),
[extractor](relative-cursors-extract-20261013.py).
Compressed raw: `results/u-relative-cursors-20261013/`, including actual
objects, selected source, native/BPF outputs, verifier/serial logs and small
compiler inputs. No canonical IR, BTF or image is copied; only two selected
Linux units are extracted from WK's prepared module. No whole-image batch ran.

## Compiler rule and limits

`relative_pointer_cursors.h` requires one initial pointer edge and backedges
that advance that exact PHI by constant GEP byte displacements, or retain it.
The compiler replaces the pointer PHI with an integer offset PHI and rebuilds
the address from its original base. Each source edge updates the offset at
its original arithmetic point. Index width, signed displacement and wrapping
follow LLVM's data layout. The source's reads, calls, stores, branches and
completion points remain. No pointer-to-integer operation is introduced by
this rule, and no source bound, cap or extra nonnull contract is inferred.

Pure base expressions are rebuilt from original arguments/constants. Existing
integer-to-pointer casts are rebuilt only where an accepted cursor needs
them; their integer producers are captured once, never re-executed. These
casts grant no pointer authority. Genuine typed pointer loads and unsupported
variable strides still require pointer storage. Bounds and lifetime remain
obligations of the checked base and every entry, not properties of a saved
scalar offset. Original argument qualifiers and field tables are unchanged.

Two duplicate switch edges from one predecessor reuse the same scalar
incoming value. Host checks cover this valid LLVM shape, forward/reverse and
paired cursors, source NULL exits and completed idempotence. A mutable field
is changed after the first pending step: the source's captured pointer is
retained and its field is read once. The captured/variable-stride cases keep
typed pointer stores. These checks establish no live field publication or
general lifetime proof. Private record layouts change; fresh records and the
existing whole-call epoch/context obligations are required.

## Actual KVM evidence

One unchanged Linux L1 image, LLVM18.1.3/BPF v3, libbpf C API, four CPUs/1 GiB
and the unchanged1,000,000-instruction budget are used for both compiler arms.
Each named implementation and its actual read helper is independently checked.

| Generated implementation | Record bytes before/after | Processed before/after | States before/after |
| --- | ---: | ---: | ---: |
| `strnlen.step` | 88 / 72 | 87 / 96 | 6 / 6 |
| `strnlen.group` | 88 / 72 | 182 / 191 | 16 / 16 |
| `strcmp.step` | 112 / 96 | 105 / 112 | 8 / 8 |
| `strcmp.group` | 112 / 96 | 184 / 191 | 17 / 17 |

Verifier work rises slightly. No timing or performance gain is claimed.
The successful execution object checks five globals at398/414 processed
instructions and37 states. Before and after each report10,273 pending returns
and14,369 entries, including2,048 completed-entry idempotence checks. Native
Linux runs separately and calls the unchanged extracted x86 bodies; only
their ELF symbols are renamed to avoid libc name collisions. Inputs cover
empty strings, high bytes, common prefixes, mismatches, early terminators,
aliased arguments and length limits from zero through the maximum64-bit
value with an in-buffer terminator. Invalid addresses/fault equivalence and
installed kernel execution are untested.

The same rule also finds one cursor in `pcpu_next_md_free_region`. Its record
grows176 to184 bytes, and its caller grows432 to448 bytes; source input
capture plus the offset needs more slots here. Actual KVM loads still pass
at231 processed instructions for the child,1,045 for its caller step and
1,140 for its caller group. The final allocator objects and authority tables
match this run's actual KVM inputs. Final bitmap core/caller objects and
tables match the previous [source-check KVM inputs](resume-null-checks-20261013.md);
that byte identity supplies their retained verdicts, without claiming a new
execution. All six priority implementations remain admitted.

An initial broad cast-rematerialization candidate also changed the bitmap
caller. The final compiler restricts that behavior to accepted cursor bases;
`initial-core-inputs.tar.gz` retains its actual scoped inputs and logs remain
separate. The ten string objects are byte-identical between that candidate
and the final compiler. Four host suites pass:2,400 cursor completions plus
200 duplicate-edge cases,1,200 prior loops,800 returning calls and3,000 NULL
controls. The source-field capture control also completes after mutation.

Images hashed in place: L1
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
separate native
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Manual annotations **+0, total1**; new nonnull contracts **0**; new KOperations
**0**; kernel changes **0**. This is a saved-state representation rule, with
four accepted cursor PHIs in the scoped Linux implementations. Typed records,
original-entry completion, zone/ring construction and next WK measurement
remain open.
