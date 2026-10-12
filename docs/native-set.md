# Declared native set

Operator decision, 2026-10-12:

> “按我说的做” — “先不要上限” — “也不需要报两套数字, 最好这个 声明过的原生集合 不超过 200 个函数” — “不要改原文”

This is the plan for the current stage (operator: “补充说明这是目前的阶段性方案,
后面在思考如何进一步做”); how to go further from here will be decided later.

This page records the decision on its own; the existing documents keep their
wording. Where they say that native code and eBPF do not coexist, this page
is the operator's later decision for the functions listed below.

## What it is

- A declared list of Linux functions that stay as the original native code
  and are called from compiled eBPF through kfuncs registered by the L1
  kernel. Their source is unchanged; nothing is rewritten by hand.
- Target size: at most 200 functions. There is no hard cap.
- Every call into the set is checked by the verifier against the kfunc
  prototype (argument types, nullability, trusted pointers, reference
  acquire and release, pointer and byte-count pairs). The bodies run as the
  original Linux code and are not replaced at run time.
- Everything outside the set is unchanged: compiled automatically,
  verified, and switchable by the runtime.

## Assembly in this stage

Operator, 2026-10-12: “kprog / koperation 的要不先不急着做, 这些涉及底层汇编的先用
kfunc 替代? 顶部的系统逻辑用 ebpf”. In this stage no new KOperations are
built: functions whose bodies are low-level assembly (inline or in .S files)
are provided as kfuncs from the declared set, and the system logic above
them is compiled to eBPF. KOperations already landed stay as they are.

## How entries are chosen

- Primary candidates (operator, 2026-10-12: “有些底层的函数可以用 kfunc 代替” —
  “就是和硬件打交道的汇编的那些”): functions whose bodies talk to hardware
  through assembly: interrupt-flag changes, control and descriptor-table
  registers, MSRs, port I/O, the user-access window, trap instructions,
  TLB and cache maintenance. Take the smallest out-of-line function around
  the instruction so its callers stay eBPF; where Linux inlines the
  instruction sequence into a caller, the original sequence is emitted as a
  small native function and registered, without rewriting it.
- From WK's blocking-callee ranking: functions that block the most
  compiled functions and whose eBPF form is not admitted yet.
- Each entry records the function, the current blocking cause, and the lane
  that owns its eBPF form. An entry leaves the set when its eBPF form is
  admitted.

## Measurement

One set of numbers: WK's headline counts a kfunc call into the declared set
as a satisfied dependency.

## Entries

| Function | Blocking cause when added | Owner of the eBPF form |
|---|---|---|
| `_copy_from_user` | nullable pointer arithmetic after the access window | V / P |
| `copy_from_kernel_nofault` | maybe-NULL argument to a trusted parameter | V |
| `__mod_zone_page_state` | maybe-NULL memory access | U |
| `_prb_read_valid` | maybe-NULL pointer arithmetic | U |
| APIC read/write binding targets | target set not closed | SC |

WK extends this table from its ranking, staying within the 200-function target.

APIC calls use the original `__SCT__apic_call_read` and
`__SCT__apic_call_write` dispatch entries, with BTF prototypes preserved from
`struct apic.read` and `struct apic.write`. Their register argument is checked
against `arg:max:4092` and `arg:align:16`: the complete 32-bit access stays in
the 4 KB APIC page and uses the native register stride. These are argument
checks on the original native API; no driver body or trampoline is wrapped.
The current validation configuration disables x2APIC; these MMIO bounds do
not establish the supported MSR register set for an x2APIC configuration.
