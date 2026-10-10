#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Inventory the assembly surface layer 4 must cover, from `.S/.s/.asm`.

Two scopes are produced by the same classifier:

  arch scan (default)   `kernel/arch/x86` — the arch entry/context/crypto
                        surface.  Writes `s-files.tsv`, `s-directives.tsv`,
                        `SUMMARY-S.md`.
  whole-tree scan       everything under `kernel/` that the x86 build
                        compiles, skipping other architectures.  This adds
                        the x86 asm that lives *outside* `arch/x86`
                        (`lib/crypto/x86`, `lib/crc/x86`, generic `.S`).
                        Writes `nonarch-s-files.tsv`,
                        `nonarch-s-directives.tsv`, `SUMMARY-nonarch.md`.

Walks the scan root, skips include/generated and any directory named
`generated`, skips *.mod*, reads every *.S / *.s / *.asm file.  For each line
whose first token is an instruction mnemonic / AT&T-suffixed form or an
assembler directive (leading `.`), the token is mapped to exactly one semantic
class and counted.

Run:  python3 experiments/a-asm/scan-asm-files.py            # arch scope
      python3 experiments/a-asm/scan-asm-files.py --whole-tree
"""

from pathlib import Path
import argparse
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = str(next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file()))
ARCH_DIR = os.path.join(ROOT, "kernel", "arch", "x86")
KERNEL_DIR = os.path.join(ROOT, "kernel")
OUT_DIR = HERE

EXTS = (".S", ".s", ".asm")

# ---------------------------------------------------------------------------
# Semantic classes.
# The contract requires at least: entry, interrupt, context_switch,
# page_table, msr, atomics, barriers, percpu, fpu_simd, io_port, string_ops,
# syscall, time, crypto, misc.  Generic data-movement / ALU / branch / stack
# instructions get their own classes so that `misc` stays a true catch-all and
# a file's dominant class is informative.
# ---------------------------------------------------------------------------
CLASS_NAMES = [
    "entry", "interrupt", "context_switch", "page_table", "msr", "atomics",
    "barriers", "percpu", "fpu_simd", "io_port", "string_ops", "syscall",
    "time", "crypto", "stack", "data_mov", "alu", "branch", "directive",
    "metadata", "misc",
]


# Ordered instruction rules: first match wins.  Rules are anchored so that
# e.g. `call` does not swallow `callq`, `push` does not swallow `pushfq`.
INSTR_RULES = [
    # ---- entry / control transfer ---------------------------------------
    ("entry", r"^(call|calll|callq|callw|jmp|jmpl|jmpq|jmpw|"
              r"ljmp|ljmpl|ljmpw|lcall|lcalll|lcallq|lret|lretl|lretq|lretw|"
              r"ret|retl|retq|retw)$"),
    ("branch", r"^(ja|jae|jb|jbe|jc|je|jg|jge|jl|jle|jne|jnz|jz|js|jns|jo|jno|"
               r"jp|jpe|jnp|jpo|jnb|jnc|jna|jnae|jnb|jnbe|jng|jnge|jnl|jnle|"
               r"jecxz|jrcxz|loop|loope|loopne|loopz|loopnz|"
               r"seta|setae|setb|setbe|setc|sete|setg|setge|setl|setle|"
               r"setne|setnz|setz|seto|setno|sets|setns|setp|setnp|"
               r"setaeb|setne|sete|setz)$"),
    # ---- interrupt / exception ------------------------------------------
    ("interrupt", r"^(int|int3|into|ud1|ud2|ud2a|iret|iretq|iretl|iret|hlt|"
                  r"cli|sti|clts|wbinvd|invlpg|invlpgb|invpcid|cpuid)$"),
    # ---- syscall ---------------------------------------------------------
    ("syscall", r"^(syscall|sysenter|sysexit|swapgs)$"),
    # ---- context switch / descriptor + task state -----------------------
    ("context_switch", r"^(lgdt|lgdtl|lidt|lidtl|ltr|str|lldt|lmsw|"
                       r"sgdt|sgdtl|sidt|sldt|"
                       r"SWITCH_TO_ENTRY_STACK|SWITCH_TO_KERNEL_STACK|"
                       r"SWITCH_TO_KERNEL_CR3|SWITCH_TO_USER_CR3|"
                       r"SWITCH_TO_USER_CR3_STACK|SWITCH_TO_USER_CR3_NOSTACK|"
                       r"SAVE_AND_SWITCH_TO_KERNEL_CR3|SAVE_AND_SET_GSBASE|"
                       r"FENCE_SWAPGS_KERNEL_ENTRY|FENCE_SWAPGS_USER_ENTRY|"
                       r"PARANOID_EXIT_TO_KERNEL_MODE|PARANOID_RESTORE_CR3|"
                       r"xen_pv_trap|xen_hypercall_iret|"
                       r"xen_elfnote_entry_value|xen_elfnote_phys32_entry_value)$"),
    # ---- page tables -----------------------------------------------------
    ("page_table", r"^(mov_to_cr|mov_from_cr|__pgtable|_pgtable|.pgtable|"
                   r"KERNEL_PAGES|PMDS|SWITCH_TO_KERNEL_CR3|"
                   r"SWITCH_TO_USER_CR3|SWITCH_TO_USER_CR3_STACK|"
                   r"SWITCH_TO_USER_CR3_NOSTACK|PARANOID_RESTORE_CR3|"
                   r"BUG_IF_WRONG_CR3)$"),
    # ---- MSRs -------------------------------------------------------------
    ("msr", r"^(rdmsr|wrmsr|rdmsrl|wrmsrl|rdmsrq|wrmsrq|rdpmc|"
            r"rdgsbase|wrgsbase|rdtsc|rdtscp|enclu|tdcall|seamcall|"
            r"vmcall|vmlaunch|vmresume|vmmcall|wbinvd)$"),
    # ---- atomics ----------------------------------------------------------
    ("atomics", r"^(lock|cmpxchg|cmpxchgb|cmpxchgw|cmpxchgl|cmpxchgq|"
                r"cmpxchg8b|cmpxchg16b|xadd|xaddb|xaddw|xaddl|xaddq|"
                r"bts|btsl|btsq|btsw|btr|btrl|btrq|btrw|btc|btcl|btcq|"
                r"bt|btl|btq|btw|xchg|xchgl|xchgq|xchgw)$"),
    # ---- barriers / speculation fences -----------------------------------
    ("barriers", r"^(lfence|sfence|mfence|pause|"
                 r"ASM_CLAC|ASM_STAC|CLAC|STAC|VERW|verw|"
                 r"LOCK_PREFIX|ASM_NOP2|ASM_BARRIER_NOSPEC|"
                 r"FILL_RETURN_BUFFER|CLEAR_BRANCH_HISTORY|"
                 r"CLEAR_BRANCH_HISTORY_VMEXIT|CLEAR_CPU_BUFFERS|"
                 r"SVM_CLEAR_CPU_BUFFERS|IBRS_ENTER|IBRS_EXIT|"
                 r"UNTRAIN_RET|UNTRAIN_RET_FROM_CALL|UNTRAIN_RET_VM|"
                 r"RESTORE_GUEST_SPEC_CTRL|RESTORE_HOST_SPEC_CTRL)$"),
    # ---- per-CPU ----------------------------------------------------------
    ("percpu", r"^(PER_CPU_VAR|per_cpu|THIS_CPU|__per_cpu_offset|"
               r"PERCPU_SECTION|__per_cpu_start|__per_cpu_end)$"),
    # ---- I/O ports --------------------------------------------------------
    ("io_port", r"^(inb|inw|inl|insb|insw|insl|"
                 r"outb|outw|outl|outsb|outsw|outsl)$"),
    # ---- string ops -------------------------------------------------------
    ("string_ops", r"^(rep|repe|repne|repz|repnz|movsb|movsw|movsl|movsq|"
                   r"stosb|stosw|stosl|stosq|lodsb|lodsw|lodsl|lodsq|"
                   r"scasb|scasw|scasl|scasq|cmpsb|cmpsw|cmpsl|cmpsq)$"),
    # ---- time -------------------------------------------------------------
    ("time", r"^(rdtsc|rdtscp|clock_gettime|clock_getres|gettimeofday|"
             r"__vdso_clock_gettime|__vdso_clock_gettime64|"
             r"__vdso_clock_getres|__vdso_clock_getres_time64|"
             r"__vdso_gettimeofday|__vdso_time|pvclock_page|"
             r"vclock_pages|hvclock_page|jiffies)$"),
    # ---- crypto instruction-set extensions -------------------------------
    ("crypto", r"^(aesenc|aesenclast|aesdec|aesdeclast|aesimc|aeskeygenassist|"
               r"vaesenc|vaesenclast|vaesdec|vaesdeclast|"
               r"pclmulqdq|vpclmulqdq|"
               r"gf2p8mulb|vgf2p8mulb|vgf2p8affineqb|vgf2p8affineinvqb|"
               r"sha1rnds4|sha1nexte|sha1msg1|sha1msg2|"
               r"sha256rnds2|sha256msg1|sha256msg2|"
               r"kaddb|kaddw|kandb|kandw|korw|kxorw|kmovd|kmovq|"
               r"kortestb|ktestb|enclu|tdcall|seamcall)$"),
    # ---- explicit SIMD / FPU mnemonics (before generic data_mov) ---------
    ("fpu_simd", r"^(movaps|movups|movss|movsd|movdqa|movdqu|movdqa64|movdqu64|"
                 r"movdqu8|movq2dq|movdq2q|movhps|movlps|movhpd|movlpd|"
                 r"movntps|movntdq|movnti|movntdqa|movmskps|movmskpd|"
                 r"ldmxcsr|stmxcsr|shufps|shufpd|"
                 r"vzeroall|vzeroupper|emms|femms|fxsave|fxrstor|"
                 r"fxsave64|fxrstor64|emms|vzeroall)$"),
    # ---- stack ------------------------------------------------------------
    ("stack", r"^(push|pushw|pushl|pushq|pushf|pushfl|pushfq|pusha|pushal|"
               r"pop|popw|popl|popq|popf|popfl|popfq|popa|popal|"
               r"push_cd|pop_cd|leave|enter|IRET_FRAME|"
               r"PUSH_AND_CLEAR_REGS|POP_REGS|SAVE_ALL|RESTORE_REGS|"
               r"SAVE_ALL_NMI|RESTORE_ALL_NMI|RESTORE_INT_REGS|IRQ_SAVE|"
               r"IRQ_RESTORE|BEGIN_IRQ_SAVE)$"),
    # ---- data movement ----------------------------------------------------
    ("data_mov", r"^(mov|movb|movw|movl|movq|movabs|movabsq|"
                  r"movzbl|movzbw|movzbq|movzwl|movzwq|movzx|"
                  r"movsbl|movsbw|movsbq|movswl|movswq|movslq|movsxd|movsx|"
                  r"lea|leal|leal|leaq|leaw|bswap|bswapq|"
                  r"cmova|cmovae|cmovb|cmovbe|cmovc|cmove|cmovg|cmovge|"
                  r"cmovl|cmovle|cmovne|cmovnz|cmovz|cmovo|cmovno|cmovs|"
                  r"cmovns|cmovp|cmovnp|cmovel|cmovnz)$"),
    # ---- ALU / shifts / multiply -----------------------------------------
    ("alu", r"^(add|addb|addw|addl|addq|adc|adcb|adcw|adcl|adcq|"
             r"sub|subb|subw|subl|subq|sbb|sbbb|sbbw|sbbl|sbbq|"
             r"and|andb|andw|andl|andq|or|orb|orw|orl|orq|"
             r"xor|xorb|xorw|xorl|xorq|not|notb|notw|notl|notq|"
             r"neg|negb|negw|negl|negq|cmp|cmpb|cmpw|cmpl|cmpq|"
             r"test|testb|testw|testl|testq|inc|incb|incw|incl|incq|"
             r"dec|decb|decw|decl|decq|"
             r"mul|mulb|mulw|mull|mulq|imul|imulb|imulw|imull|imulq|"
             r"div|divb|divw|divl|divq|idiv|idivb|idivw|idivl|idivq|"
             r"shl|shlb|shlw|shll|shlq|shr|shrb|shrw|shrl|shrq|"
             r"sar|sarb|sarw|sarl|sarq|sal|salb|salw|sall|salq|"
             r"rol|rolb|rolw|roll|rolq|ror|rorb|rorw|rorl|rorq|"
             r"rcl|rclb|rclw|rcll|rclq|rcr|rcrb|rcrw|rcrl|rcrq|"
             r"shld|shldl|shldq|shrd|shrdl|shrdq|"
             r"bsf|bsfl|bsfq|bsr|bsrl|bsrq|bzhi|popcnt|popcntl|popcntq|"
             r"lzcnt|tzcnt|movbe|"
             r"adcx|adcxl|adcxq|adox|adoxl|adoxq|"
             r"mulx|mulxl|mulxq|"
             r"andn|andnl|andnq|bextr|bextrl|bextrq|"
             r"pdep|pdq|pdepq|pext|pextl|pextq|"
             r"rorx|rorxl|rorxq|sarx|sarxl|sarxq|"
             r"shlx|shlxl|shlxq|shrx|shrxl|shrxq|"
             r"rdrand|rdrandl|rdrandq|rdseed|rdseedl|rdseedq|"
             r"rdfsbase|rdfsbasel|rdfsbaseq|rdgsbase|rdgsbasel|rdgsbaseq|"
             r"wrfsbase|wrfsbasel|wrfsbaseq|wrgsbase|wrgsbasel|wrgsbaseq)$"),
]

# x86 SIMD/FPU mnemonic families (checked for lowercase tokens only, after the
# explicit rules above).  Plain `movd`/`movq` are intentionally absent so that
# generic integer moves are not classified as SIMD.
SIMD_PREFIXES = (
    "vpx", "vps", "vpb", "vpc", "vpd", "vpe", "vpi", "vpl", "vpm", "vpo",
    "vpp", "vpr", "vpt", "vpu", "vpw", "vpa", "vpbl", "vzero",
    "vmov", "vbroa", "vperm", "vext", "vins", "vshu", "vcom", "vpco",
    "vucom", "vcvt", "vmax", "vmin", "vadd", "vsub", "vmul", "vdiv", "vsqrt",
    "vfm", "vand", "vxor", "vor", "vpandn", "vtest", "vred", "vget", "vgat",
    "vfix", "vrcp", "vrsq", "vsca", "vrnd", "vldmx", "vstmx", "vmask",
    "padd", "psub", "psll", "psrl", "psra", "pand", "por", "pxor", "pcmpeq",
    "pcmpgt", "punpck", "packss", "packus", "pavgb", "pavgw", "pmullw",
    "pmulhw", "pmulhuw", "pmuludq", "pmaddwd", "psadbw", "pshufb", "pshufd",
    "pshufhw", "pshuflw", "psrldq", "pslldq", "pextrb", "pextrw", "pextrd",
    "pextrq", "pinsrb", "pinsrw", "pinsrd", "pinsrq", "pmovzx", "pmovsx",
    "ptest", "pblendvb", "pblendw", "pclmul", "movaps", "movups", "movss",
    "movsd", "movdqa", "movdqu", "movhps", "movlps", "movhpd", "movlpd",
    "movntps", "movntdq", "movnti", "movntdqa", "movmskps", "movmskpd",
    "movd", "movq", "movdq2q", "movq2dq", "ldmxcsr", "stmxcsr", "shufps",
    "shufpd", "unpck", "minps", "maxps", "minpd", "maxpd", "addps", "addpd",
    "addss", "addsd", "subps", "subpd", "subss", "subsd", "mulps", "mulpd",
    "divps", "divpd", "sqrtps", "sqrtpd", "rcpps", "rsqrtps", "andps",
    "andnps", "orps", "xorps", "cmpps", "cmppd", "comiss", "comisd",
    "ucomiss", "ucomisd", "cvtsi2ss", "cvtsi2sd", "cvtss2si", "cvtsd2si",
    "cvtps2pd", "cvtpd2ps", "cvtps2dq", "cvttps2dq", "cvtdq2ps", "cvtdq2pd",
    "cvtpd2dq", "cvttpd2dq", "cvttss2si", "cvttsd2si",
    "fld", "fst", "fild", "fist", "fadd", "fsub", "fmul", "fdiv", "fabs",
    "fchs", "fsqrt", "fxch", "fcom", "fucom", "ftst", "fxam", "fscale",
    "fprem", "frndint", "fsin", "fcos", "fptan", "fpatan", "f2xm1", "fyl2x",
    "fnop", "fwait", "fincstp", "fdecstp", "ffree", "finit", "fninit",
    "fclex", "fnclex", "fstcw", "fnstcw", "fldcw", "fstsw", "fnstsw",
    "fsave", "fnsave", "frstor", "fstenv", "fnstenv", "fldenv", "fcmov",
    "fisttp", "fxrstor",
)

# Assembler/layout directives are not machine operations and get their own
# class so `misc` and the instruction classes stay honest.
DIRECTIVE_CLASS = {}

# Rule tables list both the lowercase instruction mnemonic and the uppercase
# executable macro that expands to it (e.g. `call`/`CALL`, `lock`/`LOCK_PREFIX`),
# so the reachability of an uppercase-only alternative is real and
# case-insensitive matching is intended, not accidental.
RULES = [(c, re.compile(p, re.IGNORECASE))
         for c, p in INSTR_RULES if c != "fpu_simd"]
FPU_EXPLICIT = re.compile(dict(INSTR_RULES)["fpu_simd"])


def classify(tok):
    """Map one first token to exactly one semantic class."""
    if tok.startswith("."):
        return DIRECTIVE_CLASS.get(tok, "directive")
    low = tok.lower()
    for cls, rx in RULES:
        if rx.match(low):
            return cls
    if tok == low:  # instruction mnemonics are lowercase; symbol macros are not
        if FPU_EXPLICIT.match(low):
            return "fpu_simd"
        for p in SIMD_PREFIXES:
            if low.startswith(p):
                return "fpu_simd"
        if re.match(r"^v?[a-z]+(ps|pd|ss|sd|dq|epi\d+)$", low):
            return "fpu_simd"
    if tok in SYMBOL_CLASS:
        return SYMBOL_CLASS[tok]
    return "misc"


TOKEN_RE = re.compile(r"^[ \t]*([.A-Za-z_][.A-Za-z0-9_]*)")


def first_token(line):
    m = TOKEN_RE.match(line)
    if not m:
        return None
    tok = m.group(1)
    if tok == ".":
        return None
    return tok

# Kernel asm symbol/macro invocations (uppercase identifiers) mapped to a
# semantic class.  Executable entry/call helpers stay `entry`; symbol, frame,
# unwinding and CFI macros are `metadata` — they carry source-layout and
# stack-unwind semantics but emit labels/directives, not machine operations.
SYMBOL_CLASS = {}
for _t in (
    "ENTRY", "ENDBR", "JMP_NOSPEC", "CALL_NOSPEC", "CALL", "THUNK", "RET",
    "RET_IRQ_RESTORE", "CALL_DEPTH_ACCOUNT", "CREDIT_CALL_DEPTH", "UACCESS",
    "ALTERNATIVE", "ALTERNATIVE_2",
):
    SYMBOL_CLASS[_t] = "entry"
for _t in (
    "SYM_FUNC_START", "SYM_FUNC_START_LOCAL", "SYM_FUNC_START_NOALIGN",
    "SYM_FUNC_START_LOCAL_NOALIGN", "SYM_FUNC_END", "SYM_FUNC_ALIAS",
    "SYM_FUNC_ALIAS_LOCAL", "SYM_FUNC_ALIAS_MEMFUNC", "SYM_CODE_START",
    "SYM_CODE_START_LOCAL", "SYM_CODE_START_LOCAL_NOALIGN",
    "SYM_CODE_START_NOALIGN", "SYM_CODE_END", "SYM_INNER_LABEL",
    "SYM_INNER_LABEL_ALIGN", "SYM_TYPED_FUNC_START", "SYM_ENTRY",
    "ENDP", "ENDPROC", "SYM_START", "SYM_PIC_ALIAS",
    "EXPORT_SYMBOL", "EXPORT_SYMBOL_GPL", "EXPORT_SYMBOL_FOR_KVM",
    "ANNOTATE_NOENDBR", "ANNOTATE_RETPOLINE_SAFE", "ANNOTATE_UNRET_SAFE",
    "ANNOTATE_REACHABLE", "ANNOTATE_INTRA_FUNCTION_CALL",
    "ANNOTATE_NOCFI_SYM",
    "FRAME_BEGIN", "FRAME_END", "UNWIND_HINT_FUNC",
    "UNWIND_HINT_END_OF_STACK", "UNWIND_HINT_REGS", "UNWIND_HINT_IRET_REGS",
    "UNWIND_HINT_IRET_ENTRY", "UNWIND_HINT_ENTRY", "UNWIND_HINT_SAVE",
    "UNWIND_HINT_RESTORE", "UNWIND_HINT_UNDEFINED", "CFI_STARTPROC",
    "CFI_ENDPROC", "CFI_OFFSET", "CFI_REL_OFFSET", "CFI_RESTORE",
    "CFI_DEF_CFA", "CFI_ADJUST_CFA_OFFSET", "CFI_SIGNAL_FRAME",
    "STACK_FRAME_NON_STANDARD", "STACK_FRAME_NON_STANDARD_FP",
    "STACKLEAK_ERASE",
):
    SYMBOL_CLASS[_t] = "metadata"


def dir_group_arch(rel):
    """Immediate directory group as used in the deliverable examples
    (`entry`, `entry/vdso`, `kernel`, `lib`, ...)."""
    m = re.match(r"^kernel/arch/x86/?(.*)$", rel)
    rest = m.group(1) if m else rel
    d = os.path.dirname(rest)
    if not d:
        return "x86"
    parts = d.split("/")
    if parts[0] in ("entry", "boot", "realmode"):
        return "/".join(parts[:2]) if len(parts) >= 2 else parts[0]
    return parts[0]


def dir_group_plain(rel):
    """Group by the first two path components below `kernel/`."""
    rest = rel.removeprefix("kernel/")
    parts = os.path.dirname(rest).split("/")
    parts = [p for p in parts if p]
    return "/".join(parts[:2]) if parts else "."


# Non-x86 source trees skipped by the whole-tree (non-arch) scope.  Paths are
# relative to the repository root.  Other architectures' asm is never built
# into the x86 kernel, and `tools/`/`scripts/` are host programs.
FOREIGN_DIRS = (
    "kernel/arch",
    "kernel/tools",
    "kernel/scripts",
    "kernel/lib/crypto/arm", "kernel/lib/crypto/arm64",
    "kernel/lib/crypto/mips", "kernel/lib/crypto/powerpc",
    "kernel/lib/crypto/riscv", "kernel/lib/crypto/s390",
    "kernel/lib/crypto/sparc",
    "kernel/lib/crc/arm", "kernel/lib/crc/arm64",
    "kernel/lib/crc/powerpc", "kernel/lib/crc/sparc",
    "kernel/lib/raid/xor/powerpc", "kernel/lib/raid/xor/riscv",
    "kernel/lib/raid/xor/sparc",
)

# `.S/.s/.asm` under `kernel/` outside `arch/` that are not x86 machine code:
# other-ISA firmware/glue and GPU (not CPU) shader programs.  They are kept
# in the per-class table (the cross-surface check needs their mnemonics) but
# carry their own `isa` class so the layer-4 CPU number can be read off as
# the x86 subtotal (`isa_occ["x86"]`).
NON_X86_FILES = (
    "kernel/drivers/block/swim_asm.S",             # m68k swim
    "kernel/drivers/scsi/arm/acornscsi-io.S",      # arm
    "kernel/drivers/net/wan/wanxlfw.S",            # arm/ppc firmware
    "kernel/drivers/memory/ti-emif-sram-pm.S",     # arm
    "kernel/drivers/watchdog/octeon-wdt-nmi.S",    # mips
    "kernel/drivers/soc/bcm/brcmstb/pm/s2-mips.S",  # mips
    "kernel/drivers/soc/bcm/brcmstb/pm/s3-mips.S",  # mips
    "kernel/drivers/char/hw_random/n2-asm.S",       # sparc64 (Niagara2 RNG)
)
NON_X86_DIRS = (
    "kernel/drivers/gpu/drm/amd/",                 # AMD GPU ISA
    "kernel/drivers/gpu/drm/i915/",                # Intel GPU ISA
    "kernel/drivers/gpu/drm/xe/",                  # Intel Xe GPU ISA
)


def isa_class(rel):
    if any(rel.startswith(d) for d in NON_X86_DIRS):
        return "gpu"
    if rel in NON_X86_FILES:
        return "foreign"
    return "x86"


def find_files(scan_dirs, foreign=()):
    out = []
    for base in scan_dirs:
        for dirpath, dirnames, filenames in os.walk(base):
            rel = os.path.relpath(dirpath, ROOT)
            keep = []
            for d in dirnames:
                if d == "generated":
                    continue
                child = os.path.normpath(os.path.join(rel, d))
                if any(child == f or child.startswith(f + "/") for f in foreign):
                    continue
                keep.append(d)
            dirnames[:] = sorted(keep)
            for fn in filenames:
                if fn.endswith(EXTS) and ".mod" not in fn:
                    out.append(os.path.join(dirpath, fn))
    return sorted(out)


def class_counts(path):
    per_class = Counter()
    per_tok = Counter()
    lines = 0
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                lines += 1
                tok = first_token(line)
                if tok is None:
                    continue
                per_class[classify(tok)] += 1
                per_tok[tok] += 1
    except OSError as e:
        print(f"warn: cannot read {path}: {e}", file=sys.stderr)
    return per_class, per_tok, lines


def main(scope):
    os.makedirs(OUT_DIR, exist_ok=True)
    if scope == "arch":
        files = find_files([ARCH_DIR])
        prefix, dir_group = "", dir_group_arch
        title = "# Assembly surface: `kernel/arch/x86` (.S/.s/.asm)"
        note = ""
    else:
        files = find_files([KERNEL_DIR], FOREIGN_DIRS)
        prefix, dir_group = "nonarch-", dir_group_plain
        title = ("# Assembly surface: x86 asm outside `kernel/arch/x86` "
                 "(.S/.s/.asm)")
        note = ("Scope is everything under `kernel/` that the x86 build "
                "compiles, excluding `arch/` and non-x86 source trees "
                "(`lib/*/<arch>`, `tools/`, `scripts/`).  The per-class "
                "table sums every inventoried file, so it includes another "
                "ISA's firmware/glue (`foreign`) and GPU shader programs "
                "(`gpu`) which the x86 build does not compile; the layer-4 "
                "CPU surface is the `isa x86` subtotal below.\n\n")
    nonarch = scope != "arch"
    files_out = os.path.join(OUT_DIR, prefix + "s-files.tsv")
    forms_out = os.path.join(OUT_DIR, prefix + "s-directives.tsv")
    summary_out = os.path.join(OUT_DIR, "SUMMARY-S.md" if scope == "arch"
                               else "SUMMARY-nonarch.md")

    file_rows = []
    token_files = defaultdict(set)
    token_occ = Counter()
    fc = defaultdict(Counter)
    grand = 0

    for path in files:
        rel = os.path.relpath(path, ROOT)
        per_class, per_tok, lines = class_counts(path)
        for tok, n in per_tok.items():
            token_files[tok].add(rel)
            token_occ[tok] += n
            grand += n
        fc[rel] = per_class
        ordered = per_class.most_common()
        class_ = ordered[0][0] if ordered else "misc"
        runner = ordered[1][0] if len(ordered) > 1 else "-"
        isa = isa_class(rel) if nonarch else "x86"
        file_rows.append((
            rel, dir_group(rel), *((isa,) if nonarch else ()), class_,
            len(per_tok), sum(per_tok.values()), lines,
            (f"runner-up={runner}" if runner != "-" else "single-class"),
        ))

    with open(files_out, "w", encoding="utf-8") as fh:
        fh.write("path\tdir_group\t" + ("isa\t" if nonarch else "")
                 + "class\tforms\toccurrences\tlines\tnotes\n")
        for row in file_rows:
            fh.write("\t".join(str(x) for x in row) + "\n")

    forms = sorted(token_occ)
    dir_rows = [(t, classify(t), len(token_files[t]), token_occ[t]) for t in forms]
    dir_rows.sort(key=lambda x: (-x[3], x[0]))
    with open(forms_out, "w", encoding="utf-8") as fh:
        fh.write("form\tclass\tfiles\toccurrences\n")
        for t, cls, nf, occ in dir_rows:
            fh.write(f"{t}\t{cls}\t{nf}\t{occ}\n")

    # per-ISA split (non-arch scope only): the layer-4 CPU surface is `x86`.
    isa_occ = Counter()
    if nonarch:
        for rel, c in fc.items():
            isa_occ[isa_class(rel)] += sum(c.values())

    total_occ = sum(token_occ.values())
    per_class_occ = Counter()
    per_class_files = defaultdict(set)
    for t, cls, nf, occ in dir_rows:
        per_class_occ[cls] += occ
    cls_idx = 3 if nonarch else 2
    for rel, cls in ((r[0], r[cls_idx]) for r in file_rows):
        per_class_files[cls].add(rel)
    # reconcile
    assert total_occ == grand == sum(per_class_occ.values()), (
        total_occ, grand, sum(per_class_occ.values()))
    assert sum(per_class_occ[c] for c in CLASS_NAMES) == total_occ

    # files that contain a given class at all (more useful for a per-class
    # total than the dominant-class file count alone).
    per_class_files_any = defaultdict(set)
    for rel, c in fc.items():
        for cls, n in c.items():
            if n > 0:
                per_class_files_any[cls].add(rel)

    with open(summary_out, "w", encoding="utf-8") as fh:
        fh.write(title + "\n\n")
        if note:
            fh.write(note)
        fh.write(f"- Files scanned: **{len(file_rows)}**\n")
        fh.write(f"- Distinct forms: **{len(dir_rows)}**\n")
        fh.write(f"- Total form occurrences: **{total_occ}**\n\n")
        fh.write("`files` = files whose dominant class is that class; "
                 "`files (any)` = files containing at least one form of that "
                 "class; `occurrences` = total forms of that class.\n\n")
        fh.write("## Per-class totals\n\n")
        fh.write("| class | files | files (any) | occurrences |\n")
        fh.write("|---|---:|---:|---:|\n")
        for cls in CLASS_NAMES:
            fh.write(f"| {cls} | {len(per_class_files[cls])} | "
                     f"{len(per_class_files_any[cls])} | {per_class_occ[cls]} |\n")
        fh.write(f"| **total** | **{len(file_rows)}** | "
                 f"**{len(file_rows)}** | **{total_occ}** |\n\n")
        fh.write(f"Reconciliation: sum of per-class occurrences "
                 f"({sum(per_class_occ.values())}) == sum of per-file "
                 f"occurrences ({grand}) == grand total ({total_occ}).\n\n")
        if nonarch:
            fh.write(f"ISA split: `x86` {isa_occ['x86']} = layer-4 CPU "
                     f"surface; `foreign` {isa_occ['foreign']} + `gpu` "
                     f"{isa_occ['gpu']} = other-ISA/GPU inventoried but "
                     f"not built by the x86 kernel.\n\n")
        fh.write("## Top files per class\n\n")
        for cls in CLASS_NAMES:
            fh.write(f"### {cls}\n\n")
            ranked = sorted(((rel, c[cls]) for rel, c in fc.items() if c[cls] > 0),
                            key=lambda x: (-x[1], x[0]))[:10]
            if not ranked:
                fh.write("_(none)_\n\n")
                continue
            fh.write("| file | occurrences |\n|---|---:|\n")
            for rel, occ in ranked:
                fh.write(f"| {rel} | {occ} |\n")
            fh.write("\n")

    print(f"scope={scope} files={len(file_rows)} distinct_forms={len(dir_rows)} "
          f"total_occurrences={total_occ}")
    for cls in CLASS_NAMES:
        print(f"  {cls}: files={len(per_class_files[cls])} "
              f"occ={per_class_occ[cls]}")
    if nonarch:
        print(f"  ISA x86={isa_occ['x86']} foreign={isa_occ['foreign']} "
              f"gpu={isa_occ['gpu']}")
        assert isa_occ["x86"] + isa_occ["foreign"] + isa_occ["gpu"] == grand
    print(f"RECONCILE per-class-sum={sum(per_class_occ.values())} grand={grand}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whole-tree", dest="scope", action="store_const",
                        const="nonarch", default="arch",
                        help="scan x86 asm outside kernel/arch/x86")
    main(parser.parse_args().scope)
