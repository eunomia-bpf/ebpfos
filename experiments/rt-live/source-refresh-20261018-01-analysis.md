# Refresh layout-stopped originals through the shared source command

Raw: `results/rt-source-refresh-20261018-01/`.

The current five layout stops retain an older task_struct definition:176
members versus178 in the current image. Recompile unmodified C against that
image's source headers rather than weakening the exact layout check. The
source command previously replaced only the C file path;its saved Kbuild
includes and forced headers could still select the preceding source tree.

The generic --source-tree option now moves saved source headers,forced
includes,source paths and source prefix maps together,while preserving build
configuration includes. Default replay and sibling source roots remain intact.
A real host Clang control demonstrates stale header constant103 versus fresh
142;two configured-tree and nine shared source/handoff controls pass. These
are host diagnostics,not execution. The five-name current-image source/load/
link/native differential replay is pending.
[Controls](source-refresh-20261018-01-data/host-controls.csv).

The91 historical pointer-return runtime refusals remain unsupported:the
replacement attach check and global-function exit checker both require scalar
returns. No pointer is hidden in an integer and no verifier rule changes.
The183 stronger trace-callback argument contracts also stay checked;an erased
void-pointer prototype does not establish the required payload lifetime.

The first fresh-C attempt compiles0/5:the supplied historical per-function
native catalog selects boundaries wider than the current31-entry image. Replay
with that image's actual declared set instead reaches storage binding for all
five,but still compiles0. These attempts have no KVM or link credit. The latter
exposes missing source declarations:Clang emits extern LLVM globals without
DIGlobalVariable metadata. The binder correctly refuses to invent a C object
contract from physical bits.
[Attempts](source-refresh-20261018-01-data/initial-attempts.csv).

A companion Clang frontend pass now retains actual file-scope extern object
types in temporary declaration records. The existing LLVM source pass attaches
those source types,qualifiers,BTF declaration tags and assembler linkage names
to the extern declaration and removes the temporary records before lowering.
It allocates no replacement object and supplies no field permission or native
call contract. Unknown variable annotations remain unsupported;defined globals
keep their original metadata. Real frontend controls at O0/O2/Os preserve
identical native instructions/relocations and retain the tags;40 existing source
retention controls and11 pipeline/tree controls pass. The next five-root KVM
replay remains pending.
[Declaration controls](source-refresh-20261018-01-data/declaration-host-controls.csv).

The first declaration-enabled replay compiles two objects,but its source-
admission guest stops before verification on unresolved native imports;no
entry is offered. Inspection shows that the scoped command had set NATIVE_SET
but WK's environment deliberately clears inherited native selections unless
a per-unit catalog supplies them. The source orchestrator now explicitly
forwards its declared set when no catalog is selected;per-unit catalogs retain
their existing policy. One focused regression joins the11 existing controls.

Two frontend failures identify a real assembler-alias case:an extern C name
can name another variable defined in the same TU. Its actual definition's
metadata remains authoritative;the temporary declaration is removed without
replacing that definition. The O0/O2/Os controls now also cover this case,with
identical machine code and retained definition tags. The three current-task
initializer/other storage obligations remain enforced. No new link has yet
been credited in these diagnostic attempts.

The catalog-free path also omitted the early native-boundary stage:late import
reconciliation ran after checked pointer uses. The shared compiler now carries
the explicit set and imports it before those checks,with per-unit catalog
precedence preserved. The source-specific environment wrapper is removed.
Twelve controls pass,including the actual shared compiler stage plan. In the
preceding KVM attempt,tracing_record_cmdline reached verification but was
refused for a possibly-null argument to trace_save_cmdline;set_power_ctl_ee_state
was refused for unavailable mutex_lock. The other three roots still fail the
current_task initializer obligation. No runtime link or execution is claimed
from those source-admission diagnostics.
[Early import controls](source-refresh-20261018-01-data/early-native-controls.csv).

Early native import now emits the required NULL guard. The next KVM verifier
stop is an ambiguous task_struct:the image contains both178- and176-member
records of the same size. All96 unreplaced archive objects were inspected;
none retains that debug type. Linux's separately linked init/version-timestamp.o
does retain the older type,and the incremental builder had excluded it from
its dependency scan. The builder now scans and refreshes this real link input
using its configured recipe;the linker selects that refreshed object outside
the archive. A recorded committed kernel revision can be replayed without
changing the shared checkout. Four host recipe/link-input controls pass,
including a real Clang header-layout replay. KVM validation of the rebuilt
image remains pending. No name matching,layout or verifier guard is relaxed.

The repaired pinned image builds953 configured objects and28 link/package
stages with no failures,and contains exactly one178-member task_struct. The
five-root refresh newly admits tracing_record_cmdline's full body,but retains
its independent no_entry_trace_site refusal. No patch site is invented.

A61-name integration diagnostic initially omitted --source-btf for retained
bitcode,so image-local instruction IDs were stale. Its1 admission receives no
link credit. The corrected relocation replay admits51 and links42→0→42→0
with210 checked entry bytes and matching separate-native workload windows.
Two previously linked scalar roots were removed by the explicit native list:
msr_set_bit and msr_clear_bit. The catalog-free source path now uses the same
per-root boundary context and root readback as the census path. It narrows
registrations/aliases and their associated contracts for the measured root;
all other declaration lines stay verbatim and the existing C++ reader still
checks every import. Thirteen host controls pass. A real LLVM NativeSet control
reproduces body removal without protection and retains it with protection.
The final KVM revalidation follows;there is no new-link credit yet.
[Root controls](source-refresh-20261018-01-data/root-protection.csv),
[Image types](source-refresh-20261018-01-data/image-types.csv).
