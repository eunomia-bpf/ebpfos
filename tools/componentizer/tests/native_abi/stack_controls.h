// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <linux/bpf.h>

static bpf_insn stack_insn(unsigned code,unsigned dst=0,unsigned src=0,int off=0,int imm=0)
{
 bpf_insn insn{};insn.code=code;insn.dst_reg=dst;insn.src_reg=src;insn.off=off;insn.imm=imm;return insn;
}
