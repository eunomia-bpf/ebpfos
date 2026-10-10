#!/usr/bin/env python3
"""Inventory of inline assembly in C/H sources under kernel/arch/x86.

Scans every ``*.c`` / ``*.h`` under ``kernel/arch/x86`` (excluding
``include/generated`` and build output), tokenizes it (comments stripped),
finds ``asm`` / ``__asm__`` / ``asm_inline`` / ``asm goto`` statements, takes
the template part (everything before the first top-level ``:``, i.e. C operand
constraints are stripped), splits it into ``;``/newline separated
instructions, and extracts the leading mnemonic of each instruction after
stripping assembler prefixes (``lock``, ``rep``, ...).

Each classified instruction is one *site*.  For every site we emit the
normalized instruction text (whitespace collapsed, trailing ``;`` and label
stripped) base64-encoded as ``form_b64`` so that an instruction split over
several C string literals collapses to one key.  ``occurrences_of_form`` is
the number of sites in the whole tree carrying the identical form.

Outputs (relative to the repo root):
  experiments/a-asm/inline-asm.tsv          path  line  class  form_b64  occurrences_of_form
  experiments/a-asm/inline-asm-summary.tsv  class  sites  files
  experiments/a-asm/SUMMARY-C.md            human-readable per-class report

The per-class site counts sum exactly to the number of classified
instructions the script prints.
"""

from __future__ import annotations
from pathlib import Path

import argparse
import base64
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = str(next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file()))
SCAN_ROOT = os.path.join(ROOT, "kernel", "arch", "x86")
OUT_DIR = os.path.join(ROOT, "experiments", "a-asm")
KERNEL_DIR = os.path.join(ROOT, "kernel")

# Directories under `kernel/` (outside `arch/`) that are compiled into the
# kernel image; the non-arch scan is restricted to these.
KERNEL_IMAGE_DIRS = (
    "init", "lib", "mm", "fs", "net", "ipc", "security", "block", "crypto",
    "rust", "io_uring", "sound", "virt", "drivers", "kernel", "usr",
    "include", "certs",
)

# Non-x86 source trees skipped by the whole-tree (non-arch) scope.  Their
# inline asm is other-ISA and never built into the x86 kernel.
FOREIGN_DIRS = (
    "arm", "arm64", "mips", "powerpc", "riscv", "s390", "sparc", "sh",
    "alpha", "ia64", "parisc", "nios2", "xtensa", "csky", "openrisc",
    "hexagon", "loongarch", "m68k", "microblaze", "arc", "um",
)

# Inline asm in a GPU directory is tagged `gpu`; a non-x86 single-arch file
# (wholly another ISA, or an `<arch>`-guarded header) is tagged `foreign`, so
# the x86 layer-4 number is read off as the `isa x86` subtotal — the same
# per-file split `scan-asm-files.py` makes.  Inline asm inside a *shared*
# x86-compiled file under `#ifdef CONFIG_<other arch>` cannot be seen
# textually and stays x86.  Prefixed `kernel/` like the `.S` scanner;
# `isa_class` receives repo-relative paths, so an unprefixed dir never
# matches.
NON_X86_DIRS = ("kernel/drivers/gpu/drm/amd/",
                "kernel/drivers/gpu/drm/i915/",
                "kernel/drivers/gpu/drm/xe/")

# `.c/.h` selected by `CONFIG_<other arch>` in the kernel Makefiles
# (`lib/raid6/rvv.c` under CONFIG_RISCV_ISA_V, `arm_v7_pmu.c` under
# CONFIG_ARM_PMU, ...), or an `<arch>`-suffixed header, so the x86 build never
# compiles them.  Listed per-file like `NON_X86_FILES` in the `.S` scanner; an
# inline-asm block `#ifdef`-guarded inside an x86-compiled *shared* file is
# not listed — the textual scan cannot see it and means the tag is imperfect.
NON_X86_FILES = (
    "kernel/lib/raid6/rvv.c",                       # RISC-V vector
    "kernel/lib/raid6/recov_rvv.c",
    "kernel/lib/raid6/loongarch_simd.c",            # LoongArch SIMD
    "kernel/lib/raid6/recov_loongarch_simd.c",
    "kernel/lib/raid6/recov_s390xc.c",              # s390 z/Architecture
    "kernel/drivers/bus/arm-cci.c",                 # ARM CCI
    "kernel/drivers/perf/arm_v6_pmu.c",             # ARM PMU
    "kernel/drivers/perf/arm_v7_pmu.c",
    "kernel/drivers/perf/arm_xscale_pmu.c",
    "kernel/drivers/perf/riscv_pmu_sbi.c",          # RISC-V SBI PMU
    "kernel/drivers/clk/pxa/clk-pxa.c",             # Intel PXA (ARM)
    "kernel/drivers/clk/pxa/clk-pxa25x.c",
    "kernel/drivers/clk/pxa/clk-pxa27x.c",
    "kernel/drivers/clk/pxa/clk-pxa3xx.c",
    "kernel/drivers/cpufreq/sparc-us2e-cpufreq.c",  # SPARC
    "kernel/drivers/cpufreq/sparc-us3-cpufreq.c",
    "kernel/drivers/gpio/gpio-xtensa.c",            # Xtensa
    "kernel/drivers/misc/lkdtm/powerpc.c",          # powerpc
    "kernel/drivers/mtd/maps/pxa2xx-flash.c",       # Intel PXA (ARM)
    "kernel/drivers/usb/gadget/udc/pxa25x_udc.c",   # Intel PXA (ARM)
    "kernel/drivers/char/agp/parisc-agp.c",         # PA-RISC
    "kernel/drivers/soc/bcm/brcmstb/pm/pm-mips.c",  # MIPS
    "kernel/sound/soc/au1x/ac97c.c",                # MIPS Au1x
    "kernel/sound/soc/au1x/psc-ac97.c",
    "kernel/include/linux/arm-smccc.h",             # ARM SMCCC
    # Whole-file other-ISA sources whose *path* carries no arch token; the
    # arch is only visible in their Kconfig `depends on` (enumerated from
    # Kconfig, not guessed from the filename).
    "kernel/crypto/aegis128-neon-inner.c",          # ARM/arm64 NEON
    "kernel/drivers/ata/pata_ep93xx.c",             # ARM EP93xx
    "kernel/drivers/char/adi.c",                    # SPARC64
    "kernel/drivers/cpufreq/pmac32-cpufreq.c",      # powerpc32
    "kernel/drivers/cpufreq/sa1110-cpufreq.c",      # ARM SA-1110
    "kernel/drivers/cpufreq/tegra194-cpufreq.c",    # ARM Tegra194/234
    "kernel/drivers/clk/microchip/clk-core.c",      # MIPS PIC32
    "kernel/drivers/edac/thunderx_edac.c",          # ARM64
    "kernel/drivers/firmware/trusted_foundations.c",  # ARM
    "kernel/drivers/iommu/msm_iommu.c",             # ARM MSM
    "kernel/drivers/mmc/host/cavium-octeon.c",      # MIPS Octeon
    "kernel/drivers/mtd/nand/raw/orion_nand.c",     # ARM Orion
    "kernel/drivers/net/ethernet/8390/xsurf100.c",  # m68k Zorro
    "kernel/drivers/net/ethernet/amd/atarilance.c",  # m68k Atari
    "kernel/drivers/net/ethernet/apple/bmac.c",     # powerpc32 PMAC
    "kernel/drivers/net/ethernet/i825xx/ether1.c",  # ARM Acorn
    "kernel/drivers/net/ethernet/ibm/ibmveth.c",    # powerpc pseries
    "kernel/drivers/power/reset/at91-poweroff.c",   # ARM AT91
    "kernel/drivers/power/reset/at91-reset.c",
    "kernel/drivers/power/reset/at91-sama5d2_shdwc.c",
    "kernel/drivers/ps3/ps3-lpm.c",                 # powerpc PS3
    "kernel/drivers/scsi/mac_esp.c",                # m68k Mac
    "kernel/drivers/scsi/mac_scsi.c",
    "kernel/drivers/scsi/mesh.c",                   # powerpc32 PMAC
    "kernel/drivers/video/fbdev/amifb.c",           # m68k Amiga
    "kernel/drivers/video/fbdev/atafb_utils.h",     # m68k Atari
    "kernel/drivers/video/fbdev/fsl-diu-fb.c",      # powerpc
    "kernel/drivers/video/fbdev/platinumfb.c",      # powerpc32 PMAC
    "kernel/net/iucv/iucv.c",                       # s390
    "kernel/drivers/gpu/drm/vmwgfx/vmwgfx_msg_arm64.h",  # aarch64
)

# libstub builds one image per arch from one directory; the `<arch>`-suffixed
# source is that arch's, not x86's.
FOREIGN_ARCH_SUFFIXES = ("arm32-stub.c", "arm64.c", "loongarch.c",
                         "riscv-stub.c")


def isa_class(rel):
    if any(rel.startswith(d) for d in NON_X86_DIRS):
        return "gpu"
    if rel in NON_X86_FILES or rel.rsplit("/", 1)[-1] in FOREIGN_ARCH_SUFFIXES:
        return "foreign"
    return "x86"


def path_has_foreign_dir(rel):
    # Called only with directory paths (the walks prune dirs and only yield
    # files from kept dirs), so every component — including the last — must be
    # tested; dropping the last part would let a foreign directory's own
    # direct `.c/.h` files through (`lib/raid/xor/alpha/xor.c`).
    return any(p in FOREIGN_DIRS for p in rel.split("/"))

CLASSES = [
    "entry",
    "interrupt",
    "context_switch",
    "page_table",
    "msr",
    "atomics",
    "barriers",
    "percpu",
    "fpu_simd",
    "io_port",
    "string_ops",
    "syscall",
    "time",
    "crypto",
    "alu",
    "data_mov",
    "branch",
    "stack",
    "directive",
    "misc",
]

# ---------------------------------------------------------------------------
# C tokenizer (comments removed, strings/chars kept as single tokens)
# ---------------------------------------------------------------------------

ASM_KEYWORDS = {
    "asm",
    "__asm__",
    "__asm",
    "asm_inline",
    "asm_volatile_goto",
    "asm_goto_output",
    "asm_goto",
}

PREFIXES = {
    "lock", "rep", "repe", "repz", "repne", "repnz",
    "data16", "data32", "addr16", "addr32", "rex", "rex.w",
    "bnd", "notrack", "xacquire", "xrelease",
    "cs", "ds", "es", "fs", "gs", "ss",
}

# macros that expand to an instruction-bearing string we can see directly
BUFFER_MACROS = {"ALTERNATIVE", "ALTERNATIVE_2", "ANNOTATE_IGNORE_ALTERNATIVE"}
STRINGIFY_MACROS = {"__stringify", "stringify", "__ASM_STRINGIFY", "ASM_STRINGIFY"}
TEXT_MACROS = {"LOCK_PREFIX"}  # expands to "lock; "

# Cheap case-sensitive hint: a file whose bytes lack "asm" cannot contain an
# asm keyword or macro, so it is never read.  Comments/strings only add false
# positives, never drop a real file; output is identical.
ASM_HINT = re.compile(rb"asm")


def tokenize(path):
    """Return list of (kind, text, line) with kind in ident/str/char/punct/num.

    Comments are dropped.  String tokens carry the raw contents between the
    quotes (escapes preserved so they can be decoded per template).
    """
    try:
        raw = open(path, "rb").read()
    except OSError:
        return []
    if ASM_HINT.search(raw) is None:
        return []
    src = raw.decode("utf-8", "replace")

    toks = []
    i = 0
    n = len(src)
    line = 1
    while i < n:
        c = src[i]
        if c.isspace():
            if c == "\n":
                line += 1
            i += 1
            continue
        # comments
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    line += 1
                i += 1
            i += 2
            continue
        # C line continuation outside strings (macro definitions)
        if c == "\\" and i + 1 < n and src[i + 1] == "\n":
            i += 2
            line += 1
            continue
        # strings / chars
        if c in ('"', "'"):
            quote = c
            start_line = line
            i += 1
            buf = []
            while i < n:
                ch = src[i]
                if ch == "\\" and i + 1 < n:
                    buf.append(ch)
                    buf.append(src[i + 1])
                    if src[i + 1] == "\n":
                        line += 1
                    i += 2
                    continue
                if ch == quote:
                    i += 1
                    break
                if ch == "\n":
                    line += 1
                buf.append(ch)
                i += 1
            toks.append(("str" if quote == '"' else "char", "".join(buf), start_line))
            continue
        if c.isalpha() or c == "_" or (c == "." and i + 1 < n and src[i + 1].isalpha()):
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_$."):
                j += 1
            toks.append(("ident", src[i:j], line))
            i = j
            continue
        if c.isdigit():
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_xX."):
                j += 1
            toks.append(("num", src[i:j], line))
            i = j
            continue
        toks.append(("punct", c, line))
        i += 1
    return toks


# ---------------------------------------------------------------------------
# asm statement extraction
# ---------------------------------------------------------------------------

def find_matching(toks, open_idx):
    """Index of the token closing the paren opened at open_idx, or None."""
    depth = 0
    for k in range(open_idx, len(toks)):
        t = toks[k]
        if t[0] == "punct":
            if t[1] in "([{":
                depth += 1
            elif t[1] in ")]}":
                depth -= 1
                if depth == 0:
                    return k
    return None


def _decode_escapes(s):
    out = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            nxt = s[i + 1]
            mapping = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\",
                       '"': '"', "'": "'", "0": "\0"}
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
            if nxt == "\n":  # line continuation inside string
                i += 2
                continue
            out.append(nxt)
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def build_template(seg):
    """Turn the pre-':' token slice into decoded template text.

    Emits: string literal contents (escapes decoded), ``lock`` for
    LOCK_PREFIX, the single argument of ``__stringify``.  Adjacent string
    tokens are concatenated; everything else is separated by a newline so the
    instruction splitter sees each literal on its own line.
    """
    parts = []  # (kind, text)
    k = 0
    while k < len(seg):
        kind, text, _line = seg[k]
        if kind == "str":
            parts.append(("str", _decode_escapes(text)))
        elif kind == "ident" and text in TEXT_MACROS:
            parts.append(("other", "lock"))
        elif kind == "ident" and text in STRINGIFY_MACROS:
            arg = _single_macro_arg(seg, k)
            if arg:
                parts.append(("other", arg[0]))
                k = arg[1]
        k += 1
    text = ""
    prev = None
    for kind, piece in parts:
        if prev == "str" and kind == "str":
            text += piece
        else:
            if text:
                text += "\n"
            text += piece
        prev = kind
    return text


def _single_macro_arg(seg, k):
    """Return (text, last_index) for a single-argument macro call at k."""
    j = k + 1
    if j >= len(seg) or seg[j][0] != "punct" or seg[j][1] != "(":
        return None
    depth = 0
    last = None
    j += 1
    while j < len(seg):
        kind, text, _ = seg[j]
        if kind == "punct":
            if text == "(":
                depth += 1
            elif text == ")":
                if depth == 0:
                    break
                depth -= 1
            elif depth == 0 and text == ",":
                break
        elif depth == 0:
            last = text
        j += 1
    if last is None:
        return None
    return last, j


def split_instructions(template):
    """Split decoded template into normalized instruction strings."""
    raw = re.split(r"[;\n]", template)
    merged = []
    pending = []
    for frag in raw:
        frag = frag.strip()
        if not frag:
            continue
        toks = frag.split()
        # strip leading numeric labels like "1:" / "2:"
        while toks and re.fullmatch(r"\d+:", toks[0]):
            toks = toks[1:]
        if not toks:
            continue
        if all(t.lower() in PREFIXES for t in toks):
            pending.extend(toks)
            continue
        cur = pending + toks
        pending = []
        merged.append(" ".join(cur))
    if pending:
        merged.append(" ".join(pending))
    return merged


def normalize_instr(instr):
    s = re.sub(r"\s+", " ", instr).strip()
    s = s.rstrip(";").strip()
    return s


def mnemonic_of(instr):
    """Return (mnemonic, prefixes) for a normalized instruction."""
    toks = instr.split()
    prefixes = []
    while toks and toks[0].lower() in PREFIXES:
        prefixes.append(toks[0].lower())
        toks = toks[1:]
    if not toks:
        return "", prefixes
    first = toks[0]
    m = re.match(r"^([A-Za-z][A-Za-z0-9_]*|\.[A-Za-z][A-Za-z0-9_.]*)", first)
    if not m:
        return "", prefixes
    return m.group(1).lower(), prefixes


# ---------------------------------------------------------------------------
# classification
# ---------------------------------------------------------------------------

BARRIERS = {
    # SMAP toggles match the `.S` barriers rule (`ASM_CLAC`/`ASM_STAC`/`CLAC`/
    # `STAC`), so an inline `clac`/`stac` keeps the same class across surfaces.
    "lfence", "sfence", "mfence", "pause", "serialize", "verw",
    "clac", "stac",
}
ATOMICS = {
    "lock", "cmpxchg", "cmpxchg8b", "cmpxchg16b", "xadd", "xchg",
    "cmpxchgb", "cmpxchgw", "cmpxchgl", "cmpxchgq",
    "xaddb", "xaddw", "xaddl", "xaddq",
    "xchgb", "xchgw", "xchgl", "xchgq", "cmpxchg_double",
    # bit-test ops share the `.S` scanner's `atomics` class (like `lock`).
    "bt", "btl", "btq", "btw", "bts", "btsl", "btsq", "btsw",
    "btr", "btrl", "btrq", "btrw", "btc", "btcl", "btcq", "btcw",
}

# Base mnemonic sets.  These mirror scan-asm-files.py's ordered data_mov /
# branch / alu rules so a mnemonic keeps one class across the `.S` and inline
# surfaces.  Modifier suffixes (operand-size b/w/l/q, `v`-prefixed AVX forms)
# are matched by prefix in classify().
DATA_MOV = {
    "mov", "movabs", "movzx", "movsx", "movzbl", "movzbw", "movzbq",
    "movzwl", "movzwq", "movsbl", "movsbw", "movsbq", "movswl", "movswq",
    "movslq", "movsxd",
    "lea", "bswap",
    "cmova", "cmovae", "cmovb", "cmovbe", "cmovc", "cmove", "cmovg",
    "cmovge", "cmovl", "cmovle", "cmovne", "cmovnz", "cmovz", "cmovo",
    "cmovno", "cmovs", "cmovns", "cmovp", "cmovnp",
}
BRANCH = {
    "ja", "jae", "jb", "jbe", "jc", "je", "jg", "jge", "jl", "jle", "jne",
    "jnz", "jz", "js", "jns", "jo", "jno", "jp", "jpe", "jnp", "jpo",
    "jnb", "jnc", "jna", "jnae", "jnbe", "jng", "jnge", "jnl", "jnle",
    "jecxz", "jrcxz", "loop", "loope", "loopne", "loopz", "loopnz",
    "seta", "setae", "setb", "setbe", "setc", "sete", "setg", "setge",
    "setl", "setle", "setne", "setnz", "setz", "seto", "setno", "sets",
    "setns", "setp", "setnp",
}
BASE_ALU = {
    "add", "adc", "sub", "sbb", "and", "or", "xor", "not", "neg", "cmp",
    "test", "inc", "dec", "mul", "imul", "div", "idiv",
    "shl", "shr", "sar", "sal", "rol", "ror", "rcl", "rcr", "shld", "shrd",
    "bsf", "bsr", "popcnt", "movbe",
}


def _base_form(m):
    """Strip one operand-size suffix and a leading VEX `v`, if present."""
    for suffix in ("q", "l", "w", "b"):
        if m.endswith(suffix) and m[:-1] in DATA_MOV | BRANCH | BASE_ALU:
            return m[:-1]
    if len(m) > 1 and m[0] == "v" and m[1:] in DATA_MOV | BASE_ALU:
        return m[1:]
    return m


MSR = {"rdmsr", "wrmsr", "rdmsrl", "wrmsrl", "rdmsrq", "wrmsrq",
       "rdmsr_safe", "wrmsr_safe",
       # parity with `.S`: base/GS bases and hypervisor calls live in msr
       "rdgsbase", "wrgsbase", "enclu", "tdcall", "seamcall",
       "vmcall", "vmlaunch", "vmresume", "vmmcall"}
ENTRY = {"call", "calll", "callq", "callw", "jmp", "jmpl", "jmpq", "jmpw",
         "ljmp", "ljmpl", "ljmpw", "lcall", "lcalll", "lcallq",
         "lret", "lretl", "lretq", "lretw", "ret", "retl", "retq", "retw"}
PAGE_TABLE = {"invlpg", "invpcid", "invlpga", "mov_cr3"}
# Stack-frame ops (matches scan-asm-files.py: push/pop are `stack`,
# `context_switch` is descriptor/CR3 switching).
STACK = {"push", "pushw", "pushl", "pushq", "pushf", "pushfl", "pushfq",
         "pusha", "pushal", "push_cd", "pop", "popw", "popl", "popq",
         "popf", "popfl", "popfq", "popa", "popal", "pop_cd",
         "leave", "enter"}
CONTEXT_SWITCH = {"lgdt", "lgdtl", "lidt", "lidtl", "ltr", "str", "lldt",
                  "lmsw", "sgdt", "sgdtl", "sidt", "sldt"}
FPU_SIMD = {
    "vzeroall", "vzeroupper", "femms",
    "fxsave", "fxsave64", "fxrstor", "fxrstor64", "fnsave", "frstor",
    "fsave", "fldenv", "fstenv", "fnstenv", "fldcw", "fnstcw", "fstcw",
    "xsave", "xsave64", "xsaveopt", "xsavec", "xsaves", "xrstor",
    "xrstor64", "xrstors", "xrstors64", "xgetbv", "xsetbv",
    "ldmxcsr", "stmxcsr", "clts", "finit", "fninit", "emms", "fwait",
    "fld", "fst", "fstp", "fadd", "fsub", "fmul", "fdiv",
    # sized x87 / MMX store-forms that `.S` sends here via its prefix rules
    "fild", "fist", "fistp", "fildl", "fistpl", "fistl", "fldl", "flds",
    "fmull", "fdivl", "fdivs", "fsubp", "faddp", "fmulp", "fdivp",
    "fnclex", "fnstsw", "fnstcw", "fstsw", "fstcw", "movntiq", "movntil",
    "fsincos", "fsqrt", "fptan", "fyl2x", "fchs", "fabs",
    "movaps", "movups", "movapd", "movupd", "movdqa", "movdqu",
    "movdqa64", "movdqu64", "movdqu8", "movntdqa",
    "movss", "movsd", "movhlps", "movlhps", "movhps", "movlps",
    "movhpd", "movlpd", "movmskps", "movmskpd", "movntps", "movntdq",
    "movnti", "movq2dq", "movdq2q",
    "addps", "addpd", "addss", "addsd", "subps", "subpd", "subss",
    "subsd", "mulps", "mulpd", "mulss", "mulsd", "divps", "divpd",
    "divss", "divsd", "sqrtps", "sqrtpd", "sqrtss", "sqrtsd",
    "minps", "minpd", "minss", "minsd", "maxps", "maxpd", "maxss",
    "maxsd", "andps", "andpd", "andnps", "andnpd", "orps", "orpd",
    "xorps", "xorpd", "cmpps", "cmppd", "cmpss", "cmpsd", "comiss",
    "comisd", "ucomiss", "ucomisd", "unpcklps", "unpckhps",
    "unpcklpd", "unpckhpd", "shufps", "shufpd", "cvtsi2ss",
    "cvtsi2sd", "cvtss2si", "cvtsd2si", "cvtss2sd", "cvtsd2ss",
    "cvtps2pd", "cvtpd2ps", "cvtdq2ps", "cvtps2dq", "cvttps2dq",
    "cvtdq2pd", "cvtpd2dq", "cvttpd2dq", "rcpps", "rcpss", "rsqrtps",
    "rsqrtss", "pavgb", "pavgw", "paddb", "paddw", "paddd", "paddq",
    "psubb", "psubw", "psubd", "psubq", "pand", "pandn", "por",
    "pxor", "pcmpeqb", "pcmpeqw", "pcmpeqd", "pcmpgtb", "pcmpgtw",
    "pcmpgtd", "packsswb", "packssdw", "packuswb", "punpcklbw",
    "punpcklwd", "punpckldq", "punpckhbw", "punpckhwd", "punpckhdq",
    "psllw", "pslld", "psllq", "psrlw", "psrld", "psrlq", "psraw",
    "psrad", "pmullw", "pmulhw", "pmuludq", "pmaddwd", "psadbw",
    "pmaxub", "pminub", "pmaxsw", "pminsw", "pextrw", "pinsrw",
    "pshufw", "pshufd", "pshufhw", "pshuflw", "punsafe",
    "stmxcsr", "fxam",
}
# AVX/VEX forms: v-prefixed copies are caught generically below.
IO_PORT = {"inb", "outb", "inw", "outw", "inl", "outl",
           "insb", "outsb", "insw", "outsw", "insl",
           "outsl", "insd", "outsd"}
STRING_OPS = {"movs", "movsb", "movsw", "movsl", "movsq", "stos", "stosb",
              "stosw", "stosl", "stosq", "lods", "lodsb", "lodsw",
              "lodsl", "lodsq", "scas", "scasb", "scasw", "scasl",
              "scasq", "cmps", "cmpsb", "cmpsw", "cmpsl", "cmpsq"}
SYSCALL = {"syscall", "sysret", "sysretl", "sysretq", "sysenter",
           "sysexit", "swapgs"}
INTERRUPT = {"int", "int3", "into", "iret", "iretd", "iretq",
             "cli", "sti", "ud2", "ud0", "ud1", "hlt", "wbinvd", "cpuid"}
TIME = {"rdtsc", "rdtscp", "rdpmc", "rdtscp_l", "rdtsc_l"}
CRYPTO = {
    "aesenc", "aesenclast", "aesdec", "aesdeclast", "aesimc",
    "aeskeygenassist", "pclmulqdq", "vpclmulqdq", "sha1msg1",
    "sha1msg2", "sha1nexte", "sha1rnds4", "sha256msg1", "sha256msg2",
    "sha256rnds2",
    "gf2p8affineinvqb", "gf2p8affineqb", "gf2p8mulb", "aesdec128kl",
    "aesenc128kl", "aesdec256kl", "aesenc256kl", "aesdecwide128kl",
    "aesencwide128kl", "aesdecwide256kl", "aesencwide256kl",
}

FPU_SIMD_PREFIXES = ("v",)  # handled with an explicit SSE/AVX base check

# Bit/byte-shuffle SIMD instructions whose base is not a bare `v`/p-prefixed
# SIMD stem and so are missed by FPU_SIMD / _is_simd.
SHUFFLE_LIKE = {"pshufb", "pshufw", "vpshufb", "palignr", "vpalignr"}

# ADX/BMI integer arithmetic and carry chains.  These are x86-only mnemonics
# that fit no narrower class; they are ordinary integer arithmetic and belong
# with the other ALU ops, not in the residual `misc`.
ALU_MISC = {
    "adc", "adcx", "adox", "sbb", "adcl", "adcq", "adcw", "adcb",
    "adcxl", "adcxq", "adoxl", "adoxq", "sbbl", "sbbq",
    "mul", "mulx", "mulxl", "mulxq", "imul", "imull", "imulq",
    "andn", "andnl", "andnq", "bextr", "bextrl", "bextrq",
    "bzhi", "bzhil", "bzhiq", "pdep", "pdq", "pdepq",
    "pext", "pextl", "pextq", "rorx", "rorxl", "rorxq",
    "sarx", "sarxl", "sarxq", "shlx", "shlxl", "shlxq",
    "shrx", "shrxl", "shrxq", "tzcnt", "tzcntl", "tzcntq",
    "lzcnt", "lzcntl", "lzcntq", "rdfsbase", "rdgsbase",
    "wrfsbase", "wrgsbase", "rdrand", "rdseed",
}


def _is_simd(m):
    if m in FPU_SIMD:
        return True
    # VEX/EVEX encoded forms: v<base> where <base> is a known SIMD mnemonic
    if m.startswith("v") and len(m) > 1:
        base = m[1:]
        if base in FPU_SIMD:
            return True
        if base.startswith("broa"):
            return True
        # common scalar/vector bases not enumerated above
        stem = re.match(r"(mov|add|sub|mul|div|sqrt|min|max|and|or|xor|"
                        r"cmp|ucom|com|unpck|shuf|cvt|rcp|rsqrt|p|fm)",
                        base)
        if stem and base not in ("vmov",):
            return True
    return False


def classify(mnemonic, prefixes, instr):
    m = mnemonic
    low = instr.lower()
    if m.startswith("."):
        return "directive"  # assembler/layout directive, not a machine op
    # percpu: explicit %gs:/%fs: segment override operand
    if "%gs:" in low or "%fs:" in low or "%%gs:" in low or "%%fs:" in low:
        return "percpu"
    if not m:
        return "barriers"  # empty compiler barrier: asm volatile("" ::: "memory")
    if "lock" in prefixes:
        return "atomics"
    if "rep" in prefixes or "repe" in prefixes or "repz" in prefixes \
            or "repne" in prefixes or "repnz" in prefixes:
        if m in STRING_OPS or m in ("movsb", "movsw", "movsl", "movsq",
                                    "stosb", "stosw", "stosl", "stosq",
                                    "lodsb", "scasb", "cmpsb"):
            return "string_ops"
        if m in IO_PORT:
            return "io_port"
        if m in ("nop", "pause"):
            return "barriers"
    if m in BARRIERS:
        return "barriers"
    if m in ATOMICS:
        return "atomics"
    # plain (non-locked) addl/orl/... are ordinary arithmetic -> misc
    if m in MSR or m.endswith("msr") or m.endswith("msrl") or m.endswith("msrq"):
        return "msr"
    if m in PAGE_TABLE:
        return "page_table"
    # cr3 manipulation is a page-table operation
    if m in ("movl", "movq", "mov") and re.search(r"%+cr3", low):
        return "page_table"
    if m in ENTRY:
        return "entry"
    if m in STACK:
        return "stack"
    if m in CONTEXT_SWITCH:
        return "context_switch"
    if _is_simd(m):
        return "fpu_simd"
    if m in IO_PORT:
        return "io_port"
    if m in STRING_OPS:
        return "string_ops"
    if m in SYSCALL:
        return "syscall"
    if m in INTERRUPT:
        if m == "int" and ("$0x80" in instr or "$128" in instr or " 0x80" in instr):
            return "syscall"
        return "interrupt"
    if m in TIME:
        return "time"
    if m in CRYPTO:
        return "crypto"
    if m.startswith("aes") or m.startswith("vaes") or m.startswith("sha") \
            or m.startswith("gf2p8"):
        return "crypto"
    if m in ("wrmsr",):
        return "msr"
    if m in SHUFFLE_LIKE:
        return "fpu_simd"
    if m in ALU_MISC:
        return "alu"
    # Shared with scan-asm-files.py: base data-movement, branch/conditional-set
    # and integer-arithmetic mnemonics keep one class across both surfaces.
    base = _base_form(m)
    if base in DATA_MOV:
        return "data_mov"
    if base in BRANCH:
        return "branch"
    if base in BASE_ALU:
        return "alu"
    return "misc"


# ---------------------------------------------------------------------------
# driver
# ---------------------------------------------------------------------------

def iter_files(scope):
    # Non-arch scope = kernel-image source (`init`, `lib`, `mm`, `fs`, ...)
    # minus `arch/`; the arch tree is scan 1 and `.build/` is out-of-tree
    # build output.  `tools/`, `samples/` and `Documentation/` are not built
    # into the kernel image and are excluded.
    if scope == "arch":
        roots = [SCAN_ROOT]
    else:
        roots = [os.path.join(KERNEL_DIR, d) for d in KERNEL_IMAGE_DIRS
                 if os.path.isdir(os.path.join(KERNEL_DIR, d))]
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            rel = os.path.relpath(dirpath, ROOT)
            keep = []
            for d in dirnames:
                if d == "generated" or d.startswith(".tmp_"):
                    continue
                child = os.path.normpath(os.path.join(rel, d))
                if scope != "arch" and (path_has_foreign_dir(child)
                                        or ".build" in child.split(os.sep)):
                    continue
                keep.append(d)
            dirnames[:] = sorted(keep)
            if scope != "arch" and (path_has_foreign_dir(rel)
                                    or ".build" in rel.split(os.sep)):
                continue
            for fn in sorted(filenames):
                if fn.endswith((".c", ".h")):
                    yield os.path.join(dirpath, fn)


def scan_file(path):
    """Yield (line, mnemonic, class, form) instruction sites in one file."""
    toks = tokenize(path)
    i = 0
    out = []
    while i < len(toks):
        kind, text, line = toks[i]
        if kind == "ident" and text in ASM_KEYWORDS:
            j = i + 1
            while j < len(toks) and toks[j][0] == "ident":
                j += 1
            if j < len(toks) and toks[j][0] == "punct" and toks[j][1] == "(":
                close = find_matching(toks, j)
                if close is None:
                    i += 1
                    continue
                # leading segment before first top-level ':'
                depth = 0
                seg = []
                k = j + 1
                while k < close:
                    t = toks[k]
                    if t[0] == "punct":
                        if t[1] in "([{":
                            depth += 1
                        elif t[1] in ")]}":
                            depth -= 1
                        elif t[1] == ":" and depth == 0:
                            break
                    seg.append(t)
                    k += 1
                template = build_template(seg)
                instrs = split_instructions(template)
                for ins in instrs:
                    norm = normalize_instr(ins)
                    if not norm:
                        continue
                    mn, prefixes = mnemonic_of(norm)
                    cls = classify(mn, prefixes, norm)
                    out.append((line, mn, cls, norm))
                i = close + 1
                continue
        i += 1
    return out


def emit(scope):
    nonarch = scope != "arch"
    prefix = "nonarch-" if nonarch else ""
    sites = []  # (relpath, line, mnemonic, class, form)
    for path in iter_files(scope):
        rel = os.path.relpath(path, ROOT)
        for line, mn, cls, form in scan_file(path):
            sites.append((rel, line, mn, cls, form))

    form_counts = Counter(f for _, _, _, _, f in sites)
    class_sites = Counter(c for _, _, _, c, _ in sites)
    class_files = defaultdict(set)
    class_forms = defaultdict(set)
    mnemonic_classes = defaultdict(Counter)
    file_class = defaultdict(Counter)
    isa_sites = Counter()
    for rel, line, mn, cls, form in sites:
        class_files[cls].add(rel)
        class_forms[cls].add(form)
        mnemonic_classes[cls][mn] += 1
        file_class[rel][cls] += 1
        if nonarch:
            isa_sites[isa_class(rel)] += 1

    os.makedirs(OUT_DIR, exist_ok=True)

    # inline-asm.tsv ------------------------------------------------------
    with open(os.path.join(OUT_DIR, prefix + "inline-asm.tsv"), "w") as fh:
        fh.write("path\tline\tclass\tform_b64\toccurrences_of_form\n")
        for rel, line, mn, cls, form in sorted(sites):
            b64 = base64.b64encode(form.encode()).decode()
            fh.write(f"{rel}\t{line}\t{cls}\t{b64}\t{form_counts[form]}\n")

    # inline-asm-summary.tsv ---------------------------------------------
    with open(os.path.join(OUT_DIR, prefix + "inline-asm-summary.tsv"), "w") as fh:
        fh.write("class\tsites\tfiles\n")
        for cls in CLASSES:
            if class_sites.get(cls):
                fh.write(f"{cls}\t{class_sites[cls]}\t{len(class_files[cls])}\n")

    # SUMMARY-C.md / SUMMARY-nonarch-C.md --------------------------------
    total_sites = len(sites)
    distinct_forms = len(form_counts)
    lines = []
    if not nonarch:
        lines.append("# Inline assembly inventory — kernel/arch/x86 C/H sources\n")
        lines.append("Layer-4 (machine primitives) inline-asm surface, C sources only.")
        lines.append("Assembly `.S` surface is inventoried separately in "
                     "`s-files.tsv` / `s-directives.tsv` (AsmFiles).\n")
    else:
        lines.append("# Inline assembly inventory — x86 C/H outside "
                     "`kernel/arch/x86`\n")
        lines.append("Layer-4 inline-asm surface in the kernel-image source "
                     "under `kernel/` excluding `arch/x86` and non-x86 source "
                     "trees (`drivers/.../<arch>`, `lib/*/<arch>`).  The "
                     "per-class table also sums other-ISA file sites "
                     "(`foreign`) and sites in AMD/Intel GPU directories "
                     "(`gpu`); the layer-4 CPU surface is the `ISA split` x86 "
                     "subtotal.  The arch-x86-only byte counts are in the "
                     "committed `SUMMARY-S.md` / `SUMMARY-C.md`.\n")
    lines.append("## Method\n")
    root_txt = "`kernel/arch/x86`" if not nonarch else "`kernel/` (non-arch)"
    lines.append(f"* Scan root: {root_txt}, extensions `.c` and `.h`, "
                 "excluding `include/generated` and build output.")
    lines.append("* `asm` / `__asm__` / `asm_inline` / `asm goto` statements are "
                 "tokenized (comments stripped); the template is taken before "
                 "the first top-level `:` so C operand constraints are removed.")
    lines.append("* The template is split on `;`/newline; assembler prefixes "
                 "(`lock`, `rep`, `rep*`, segment overrides, ...) are stripped "
                 "and the leading mnemonic of each instruction is classified.")
    lines.append("* One **site** = one classified instruction. `form_b64` is "
                 "the base64 of the normalized instruction text (whitespace "
                 "collapsed, trailing `;`/labels stripped), so an instruction "
                 "spread over several C string literals is one key. "
                 "`occurrences_of_form` counts sites sharing that form.\n")
    lines.append("## Totals\n")
    lines.append(f"* classified instruction sites: **{total_sites}**")
    lines.append(f"* distinct instruction forms: **{distinct_forms}**")
    lines.append(f"* classes with at least one site: {len(class_sites)}\n")
    if nonarch:
        lines.append(f"* ISA split: x86 {isa_sites['x86']}, "
                     f"foreign {isa_sites['foreign']}, "
                     f"gpu {isa_sites['gpu']}\n")
    lines.append("## Per-class totals\n")
    lines.append("| class | sites | files | distinct forms | top mnemonics |")
    lines.append("|---|---:|---:|---:|---|")
    for cls in CLASSES:
        top = ", ".join(f"`{m}` ({c})" for m, c in
                        mnemonic_classes[cls].most_common(5)) or "—"
        lines.append(f"| {cls} | {class_sites.get(cls, 0)} | "
                     f"{len(class_files.get(cls, ()))} | "
                     f"{len(class_forms.get(cls, ()))} | {top} |")
    lines.append(f"| **total** | **{sum(class_sites.values())}** | "
                 f"**{len({r for r, *_ in sites})}** | "
                 f"**{distinct_forms}** | |\n")
    lines.append("## Top files per class\n")
    for cls in CLASSES:
        if not class_sites.get(cls):
            continue
        ranked = sorted(
            ((rel, cc[cls]) for rel, cc in file_class.items() if cc.get(cls)),
            key=lambda x: (-x[1], x[0]))[:5]
        lines.append(f"### {cls} ({class_sites[cls]} sites, "
                     f"{len(class_files[cls])} files)\n")
        for rel, cnt in ranked:
            lines.append(f"* `{rel}` — {cnt}")
        lines.append("")
    lines.append("## Reconciliation\n")
    lines.append("Sum of per-class sites = "
                 f"{sum(class_sites.values())} = classified instruction sites "
                 f"printed by `scan-inline-asm.py` = {total_sites}. "
                 f"Distinct forms = {distinct_forms}.")
    cmd = ("python3 experiments/a-asm/scan-inline-asm.py"
           + (" --whole-tree" if nonarch else ""))
    lines.append(f"\nCommand: `{cmd}`")
    summary_name = "SUMMARY-C.md" if not nonarch else "SUMMARY-nonarch-C.md"
    with open(os.path.join(OUT_DIR, summary_name), "w") as fh:
        fh.write("\n".join(lines) + "\n")

    # printed report ------------------------------------------------------
    print(f"scope={scope} files scanned with asm: {len(file_class)}")
    print(f"classified instruction sites: {total_sites}")
    print(f"distinct instruction forms: {distinct_forms}")
    if nonarch:
        print(f"ISA x86={isa_sites['x86']} foreign={isa_sites['foreign']} "
              f"gpu={isa_sites['gpu']}")
        assert (isa_sites["x86"] + isa_sites["foreign"]
                + isa_sites["gpu"] == total_sites)
    print()
    print(f"{'class':<16}{'sites':>8}{'files':>8}{'forms':>8}")
    for cls in CLASSES:
        print(f"{cls:<16}{class_sites.get(cls, 0):>8}"
              f"{len(class_files.get(cls, ())):>8}"
              f"{len(class_forms.get(cls, ())):>8}")
    print(f"{'TOTAL':<16}{sum(class_sites.values()):>8}"
          f"{len({r for r, *_ in sites}):>8}{distinct_forms:>8}")
    print()
    print("top unmapped mnemonics (class=misc):",
          ", ".join(m for m, _ in mnemonic_classes["misc"].most_common(20)))
    print(f"RECONCILE sites={sum(class_sites.values())} "
          f"distinct_forms={distinct_forms} files={len(file_class)}")
    return total_sites, class_sites


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--whole-tree", dest="scope", action="store_const",
                        const="nonarch", default="arch",
                        help="scan inline asm outside kernel/arch/x86")
    emit(parser.parse_args().scope)
