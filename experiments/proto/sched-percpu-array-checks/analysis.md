# One counter-update admission after three distinct failures

Raw `results/proto-sched-percpu-array-checks-20261016-01/` contains three KVM
archives: `comparison/kvm/0.tar.gz` (original/range/constant-address),
`payload-comparison/kvm/0.tar.gz` (constant instruction offset, old writer
table), and `authority-comparison/kvm/0.tar.gz` (same object, derived table).
Their serial logs record KVM, four CPUs and the unchanged image. All five
named body verdicts and loader results are extracted in [loads.csv](loads.csv).
Initial source versions are compressed separately; the final source replays
all three transformed units byte-identically. There is no failed setup run.

## Exact compiler shape for U/V/P

The existing operation is per-CPU64-bit ADD, descriptor38238. Its low24 payload
bits select149408, the beginning of BTF's ten-element counter array within
the real `__percpu_layout` (type31811). The source index is `sext i32` followed
by a three-bit left shift. Match an existing per-CPU instruction footprint,
a sole-use byte GEP from the original `.ksyms` template, and a fixed integer
array beginning at the payload offset. This small rule accepts at most64
elements and indices extended from at most32 bits, avoiding64-bit scaling
wrap. It follows no pointer member and grants no storage lifetime.

Split at the original instruction. Select cases0–9 using the unscaled index.
Each case passes unchanged `__percpu_area` and the original amount, with
payload149408+8×case. Generate the encoding through the existing instruction
emitter; keep the operation ID, high payload flag bits, register constraints,
memory clobber and other metadata. Additional tied register outputs must be
unused; an observed first result is joined with a PHI. Each valid path executes
one source update and resumes immediately after it. No state is saved and no
source effect before the instruction is repeated. The earlier task system-time
store remains in place. Default takes the existing terminal operation for this
void interface. General integer diagnostic interfaces use -ERANGE bits;
that alone establishes no caller propagation or source cleanup policy.

The frozen source-write compiler reads those ten retained source instructions
and emits ten `(function,type31811,149408+8×case,8)` rows. Keep the existing
`(function,type68271,1328,8)` task row. Load these declarations **before** the
ordinary verifier. They describe the original counter-array writes, not extra
permission for another function, and authorize no bytes outside the array.
The missing-permission negative uses identical ELF bytes and rejects at
offset149416. [Derived rows](authority.csv), [C++ preservation controls](host-controls.csv).

## Measured result and comparison

All778 compiled source units are inspected in each of the three forms;
one source unit and one linked root change. Each ELF has2 defined functions.
The original stops after19 processed instructions, the range form after23,
constant template addresses after26, and corrected instruction offsets with
the old writer table after29. With derived declarations, the same object
admits after141 instructions/12 states, under the unchanged1,000,000 limit.
No scheduler entry executes; no JIT cost or BusyBox non-failure is measured.

The previous complete checked-mode table has282 admissions. Its root4110 is
unchanged by all four prior extra rules and contains only this original body
plus the standard driver. Replacing that root's rejected witness with the
new admitted witness therefore yields283, with every other function verdict
retained. The extra writer rows belong only to this function. This is an
incremental checked-mode census, not827 fresh loads, a whole-image batch or
new WK closure credit. The frozen compiler remains `fab7fa73a`, even though
WK's newer3637ae62a control has the same271/80 totals.

The historical pure proof/check result118→217 uses another compiler and562
compiled originals. The current control already inserts NULL and loop checks.
Do not present271→283 as an isolated comparison against a current check-free
compiler. [Route scopes](route-comparison.csv). Existing timing fixtures are
linked in [cost-scope.csv](cost-scope.csv); none times this new source body.

## What to fold into the compiler

Keep CPU selection at the original memory instruction, with the original
template as its argument. Put a selected constant field offset into its
existing descriptor and rerun source-write extraction on that form before
load. A range guard alone cannot repair the helper ABI, and changing an error
into a type assertion would be unsound. The ten-case form adds61 ELF BPF slots;
constant indices recovered from real callers could select one instruction
without a range branch. That specialization and its runtime benefit remain
unmeasured. The other four per-CPU-offset failures are different pointer
origins, outside this rule. All337 current rejections remain visible.

No product/kernel/verifier/JIT/limit change. Image SHA256
`4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
vmlinux `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`;
source units and frozen loader/driver/linker/write compiler are WK062409Z's
exact retained inputs. The historical2048 cap is unused by these2-function
objects. No missing failure is promoted to admission.


After the analysis and tables were pushed in `8feaac27f`, this completed raw
tree was retired under the disk policy. Source and all small extracts remain.
[Removed paths, sizes and reader check](retirement.md).
