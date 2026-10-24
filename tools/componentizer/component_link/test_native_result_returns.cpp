// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <cstdint>
#include <climits>
#include <cassert>
#include <cstdio>
#include <vector>
using u32=uint32_t;using u8=uint8_t;using s64=int64_t;
#define U32_MAX UINT32_MAX
struct bpf_prog {u32 len;const bpf_insn *insnsi;};
static bool ebpfos_result2_call(const bpf_prog *,const bpf_insn *i)
{return i->code==(BPF_JMP|BPF_CALL) && i->imm==9001;}
#include "../../../kernel/kernel/ebpfos/native_result_returns.h"
static bpf_insn ins(unsigned code,unsigned dst=0,int imm=0,int off=0)
{bpf_insn i={};i.code=code;i.dst_reg=dst;i.imm=imm;i.off=off;return i;}
int main()
{
 const auto writer=ins(BPF_JMP|BPF_CALL,0,9001),mov=ins(BPF_ALU64|BPF_MOV|BPF_K),
  exit=ins(BPF_JMP|BPF_EXIT),add=ins(BPF_ALU64|BPF_ADD|BPF_K),call=ins(BPF_JMP|BPF_CALL,0,1);
 unsigned count=0;
 auto check=[&](std::vector<bpf_insn> code,bool expected){bpf_prog p={(u32)code.size(),code.data()};assert(ebpfos_result2_returns(&p)==expected);count++;};
 check({writer,mov,exit},true);check({mov,exit},false);check({writer,exit},false);
 check({writer,add,mov,exit},false);check({writer,call,mov,exit},false);
 check({writer,mov,ins(BPF_ALU64|BPF_MOV|BPF_K,3),exit},false);
 check({ins(BPF_JMP|BPF_JA,0,0,1),writer,mov,exit},false);
 check({ins(BPF_JMP|BPF_JA,0,0,0),writer,mov,exit},true);
 check({writer,mov,exit,ins(BPF_JMP|BPF_JA,0,0,-3)},false);
 check({ins(BPF_JMP|BPF_JEQ|BPF_K,0,0,3),writer,mov,exit,writer,mov,exit},true);
 check({ins(BPF_JMP32|BPF_JA,0,1),writer,mov,exit},false);
 check({ins(BPF_JMP|BPF_JEQ|BPF_K,0,0,3),writer,mov,exit,mov,exit},false);
 check({writer,ins(BPF_LD|BPF_DW|BPF_IMM),ins(0),exit},true);
 check({writer,ins(BPF_LD|BPF_DW|BPF_IMM)},false);
 check({writer,ins(BPF_LDX|BPF_MEM|BPF_DW),exit},true);
 check({writer,ins(BPF_LDX|BPF_MEM|BPF_W),exit},false);
 check({writer,mov,exit,writer},false);
 printf("native result return controls: %u PASS\n",count);
}
