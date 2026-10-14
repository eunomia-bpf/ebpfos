# Result and compiler lesson

The new question is bounded local iteration versus repeated global calls for
the actual Linux `acpi_ps_get_arg` walk. WK `221458Z` records `verifier_limit`
on 841 overlapping BusyBox closures. Current STATUS/next layer, its worklist
and 630 existing prototype READMEs were checked first. The earlier prototype
stopped on its address-valued local, but U's subsequent prefix-object repair
already measured admission and 15,920 comparisons. That repair is reused as
a control; its admission is not claimed again as a new result. Synthetic loop
experiments do not measure this source's opcode gates, links and saved exits.

C++ first applies the existing cut and unchanged landed `prefixLocal`
predicate. The sole source edge follows a decremented i32 index and a non-NULL
next-link read. Both PHIs and the exit selection are saved before pending.
The new form changes the generated pending return into an increment/test of
an i32 SSA counter, then branches back to the saved-state dispatch while
below K. Counter zero comes only from physical entry; the continuing PHI
input is counter+1. K=16/64 is an invocation budget, never a total Linux list
cap. The same 176-byte conservative record is retained, and the source local
and its address effects remain on the initial path. The README names every
word, edge copy, phase and resumed computation.

The measured result is 5,064 native originals and 20,256 compiled comparisons,
zero errors. Native and compiled execution occur in separate KVM boots. Native
uses the actual extracted body, immutable opcode tables, source stack object
and real loads/stores over private mutable globals/objects. The observed clone
must match that original before its history becomes the oracle. Compiled
accessors check private offsets; the actual source loop and arithmetic are
retained. Unused name-pointer fields in the private opcode record table are
zero, while original indices/flags/class and other table bytes remain. No
source instruction reads those name fields. This fixture is not live ACPI or
BusyBox closure execution, and encoded addresses supply no pointer authority.

Each form matches 98,992 ordered events and every final input byte. The C++
controller checks all access/input prefixes and result sentinels, plus
complete/invalid re-entry. The independent report reconstructs all 395,968
compiled events, whole 71,168-byte input images and 32,928 pending records,
including all 64 captured words. Controls and bounded code have identical
private-access helper instructions. Source coverage includes 2,868 unknown
classes, 468 known opcodes without arguments and 1,728 argument-bearing cases;
504 results select an argument and 4,560 return NULL. There are 30,320 link
reads, 29,360 back edges, 1,242 UINT_MAX indices, 144 reversed lists, 48 lists
of 511 nodes, and 2,532 stack-minimum/nesting updates each. Stack addresses
remain opaque observations at 0/all-ones thresholds; intermediate thresholds,
lifetime equivalence and simultaneous mutation are unproved.

The uncut fixture rejects at 8,193 jumps after 131,002 processed instructions.
One step and sixteen ordinary calls admit at 625/671 work, 408/471 BPF slots
and 2,111/2,389 JIT bytes. The bounded-16/64 forms admit at 3,576/13,406 work;
both use 417 slots and 2,171 JIT bytes. All logs retain the 1,000,000 limit and
named independent step checks. Bounded-16 saves 54 slots/218 bytes versus
sixteen calls, but increases proof work. Budget 64 changes the bound immediate,
not emitted size; it reduces pending returns from 1,624 to 320 while increasing
proof work further. One-step has 29,360 pending returns. Maxima are 510/31/31/7.
The fixed diagnostic map is 121,376 bytes in all admitted forms, not record
size. No wall-time or workload-speed ranking is inferred.

Raw attempts, all compressed, are separately accounted for:

- `results/proto-acpi-argument-steps-20261014-01/`: direct canonical reduction
  stops with a host heap-corruption diagnostic; no selected output is retained
  or KVM run claimed. Its cause is not attributed to the verifier.
- `results/proto-acpi-argument-steps-20261014-extraction/`: LLVM extracts one
  function and its opcode globals; the first extraction leaves referenced
  names external. The complete extraction retains all 136 dependent globals,
  then strips debug. No KVM. Canonical IR stays in place.
- `results/proto-acpi-argument-steps-20261014-02/`: controls build; all 5,064
  originals pass. Compiled result export exceeds the host's 240-second serial
  timeout. That incomplete export supplies no completed comparison claim.
- `results/proto-acpi-argument-steps-20261014-03/`: transport retry stops on a
  missing Python import before launching QEMU. No KVM.
- `results/proto-acpi-argument-steps-20261014-04/`: reuses the exact saved
  controller/objects/native oracle from 02; the serial timeout becomes 600
  seconds. All 10,128 control comparisons complete, return zero.
- `results/proto-acpi-argument-steps-20261014-05/`: both bounded objects emit;
  the frozen transport lacks its framework import path. No KVM.
- `results/proto-acpi-argument-steps-20261014-06/`: importing the real transport
  module fixes setup; C++/C sources are unchanged from 05. The saved original
  native object and 02 oracle are reused; no duplicate native guest. All
  10,128 bounded-form comparisons complete, return zero.

A controls-only report invocation after the bounded code existed omitted its
raw root and stopped at the expected source mismatch. The final report uses
both roots and passes all data audits without compiler or guest changes.
Its source/output and that note remain in 06 raw. Every final CSV is under
1 MB; the compact extracts omit repeated zero-error columns while the raw
controller tables retain them.

All boots use the same existing WK `093522Z` image, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
Linux 7.1.8 #6 and LLVM/LLD 18.1.3. Existing approved generic checker extensions
remain; normal verifier semantics, budgets and JIT are unchanged. This is
neither pristine upstream nor the historical full-run image. Frozen program
sources, headers, selected IR/objects, native oracle, commands, complete final
serial/verifier logs and compressed histories retain the actual recipes.
Canonical IR/BTF/images are never copied; temporary work is removed. Histories
are compressed inside the 1-GiB guests as well as in the host raw directories.

For U, the distinction is an invocation-local bound in SSA versus persistent
source cursor/index state. A smaller bounded body can cost more verification
than reusable independently checked calls. Neither tradeoff proves a general
preferred budget or runtime speed. Live pointer contracts, ownership/context,
source stack lifetime through real re-entry, concurrent list mutation and
compiled-runtime completion remain open. No product edit, new KOperation,
native registration, custom verifier/interpreter/JIT/cache, weaker check or
whole-image batch was added. Original and BusyBox admission credit is zero.
