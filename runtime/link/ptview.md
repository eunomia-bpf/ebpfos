# L8 page-table prototype

The opt-in `CONFIG_EBPFOS_PTVIEW` implementation is in the kernel's
`kernel/ebpfos/ptview.c`. A view holds copies of changed pages. Preparation
uses x86 CPA to split their large mappings and clear their global bits in the
base mapping. Binding copies just the page-table paths to those leaves and
publishes them in the current mm's kernel half. User mappings, unchanged
leaves, operations-table addresses and direct-call addresses stay in place.

Automatic rule-selected function versions prepare their entry changes in the
same task-view graph and compose them with operations-table changes. The
existing entry encoder supplies a direct jump to the loaded callable. A
mapping needs no reserved instruction: publication changes the mapping at the
existing task boundary, preserving ENDBR and every neighboring definition.
Short private members are supplied by their compiler-discovered holders.
The graph retains the loaded programs and target modules through rollback
and retirement. Entry links also build without dynamic ftrace; AOT linking
retains the upstream JIT's existing patch sites as immutable entry records,
without adding instruction bytes.

The Native owner in `runtime/tests/ptview_fixture.c` resolves the existing L6
verified rule through its bpf_link. A generated operations map identifies the
prepared choice. Its explicit binding ioctl is the prototype's quiet boundary.
The selected mapping changes ext4's `read_iter` slot and one separate Native
function's reserved entry. Neither ordinary dispatch gains a view lookup.
Rebinding to the same prepared view returns before any page-table or CR3 work.

The owner retains its mm and L6 decision for queued work. Sleeping workers use
`kthread_use_mm`; `kthread_unuse_mm` restores the global kernel half before the
next work item. Unresolved kernel threads cannot borrow a private kernel half.
Hard interrupts and softirqs temporarily use the global mm through x86's
existing temporary-mm path. An explicitly resolved, non-sleeping callback can
use `ebpfos_ptview_work_enter` and restore its token afterward. NMI entry saves
and restores raw CR3 separately, since it can interrupt mm-switch bookkeeping.

The prototype admits four-level paging with PCID disabled. PTI can be on or
off; L8b records the active mode from the guest, using one image for both. A changed
choice requires one mm user and owner exclusion; queued work is drained first.
All mappings and original text on the copied paths must remain fixed while a
view is attached. This leaves dynamic vmalloc/module/text updates, shared-mm
choices, PCID, five-level paging and automatic owner/task adoption as later
work. The Native owner supplies code lifetime; mm destruction releases private
tables and its module lease. Rollback restores original physical mappings.
CPA's page splits and cleared global bits remain until boot ends, so the
separate Native timing boot skips preparation entirely.

Build inputs use a retained L6 source snapshot plus the L8 kernel files listed
in `experiments/v-linking/l8/config.json`. Build scratch stays on the node disk.
The guest test consumes `--inputs` with `bzImage`, `fixture.ko`,
`controller` and `lower.img`. The lower image is ext4, made with `mkfs.ext4 -d`
from a directory containing `data/shared`: 8192 bytes, byte i = `'a' + i % 23`.
The guest uses its loop driver and creates separate overlay upper/work
directories beside that lower directory. Each child has its own mount and UTS
namespaces and cgroup. The controller checks output bytes and both shared
page-cache PFNs through pagemap.

Run and append the compact extract:

```
python3 -m tools.eval.ptview --inputs MATCHED_INPUTS \
  --raw results/ptview-l8/<run>
```

The command writes `guest-config.json` in the raw directory and passes it with
pytest's `--guest-config`. Its `runtime/tests/test_ptview_kvm.py` entry is an
argument list with `--inputs`, optional `--whole` and `--pti on|off`, and `--cpu`.
Use `--kernel-image` to select an existing image explicitly. The L8b command
uses the same config and includes both microbenchmarks and whole-read controls.

Native and view arms boot separately. Each timing trial executes two calls and
two table loads per iteration. The L6 arm uses its real inherited owner handoff;
the view arm crosses to global and back; the same-view arm requests its current
view. Separate serialized probes measure one boundary, one instruction entry
and one table load, including their timestamp and access overhead. Hardware
TLB counts carry the actual PMU error when unavailable. These probes describe
the scoped cost, not a whole-kernel performance bound or a static safety proof.

The L8b runner adds synchronized `read(2)` controls and capability-labelled
results. It uses a controller/module pair built together with `L8_CAPS`.
The original L8 inputs remain usable by the original two-mode test path.

```
python3 -m tools.eval.ptview_pcid --inputs MATCHED_PCID_INPUTS \
  --raw results/ptview-l8-pcid/<run> --pti on --cpu host
```

Use `--pti off` for the paired boot. The read iteration resets the offset,
reads the shared 8-KiB file and compares its bytes; both containers start each
trial together. Wall time uses the available monotonic clock and CPU time
uses `getrusage`, so a minimal kernel without POSIX process clocks can run it.
The CSV distinguishes requested CPU flags from active PCID, INVPCID and
CR4.PCIDE. This node filters PCID/INVPCID out of the guest; successful controls
are labelled `pass_without_pcid`. They supply no tagged-switch timing.
