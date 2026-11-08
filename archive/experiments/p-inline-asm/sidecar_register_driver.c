// SPDX-License-Identifier: GPL-2.0-only
// One KOperation family: payload bits versus actual callee-saved register uses.
// Compare the native GS byte load with its ordinary helper/load proof on the
// same CPU. Read only the boot-initialized CPU vendor string; never export it.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static struct bpf_insn code[96];
static unsigned count;
static void insn(unsigned op, unsigned dst, unsigned src, int off, int imm)
{
 code[count++] = (struct bpf_insn){.code=op,.dst_reg=dst,.src_reg=src,.off=off,.imm=imm};
}
static unsigned member(struct btf *btf, unsigned id, const char *name, unsigned *type)
{
 const struct btf_type *t=btf__type_by_id(btf,id);
 if (!t || !btf_is_struct(t)) exit(2);
 const struct btf_member *m=btf_members(t);
 for (unsigned i=0;i<btf_vlen(t);i++)
  if (!strcmp(btf__name_by_offset(btf,m[i].name_off),name)) {
   if (btf_member_bitfield_size(t,i) || btf_member_bit_offset(t,i)%8) exit(2);
   *type=m[i].type; return btf_member_bit_offset(t,i)/8;
  }
 fprintf(stderr,"missing member %s\n",name);exit(2);
}
static void root(unsigned var)
{
 insn(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,var);insn(0,0,0,0,0);
}
int main(int argc,char **argv)
{
 if (argc!=2) return 2;
 struct btf *btf=btf__load_vmlinux_btf();
 if (!btf || libbpf_get_error(btf)) return 2;
 int var=btf__find_by_name_kind(btf,"__percpu_area",BTF_KIND_VAR);
 int kop=btf__find_by_name_kind(btf,"bpf_ebpfos_kop_percpu_area_read8",BTF_KIND_FUNC);
 if (var<=0 || kop<=0) return 2;
 unsigned type=btf__type_by_id(btf,var)->type;
 unsigned offset=member(btf,type,"cpu_info",&type);
 offset+=member(btf,type,"x86_vendor_id",&type);
 const struct btf_type *array=btf__type_by_id(btf,type);
 if (!array || !btf_is_array(array) || btf_array(array)->nelems!=16 ||
     btf__resolve_size(btf,btf_array(array)->type)!=1) return 2;
 char log[65536],path[512];unsigned total=0;
 printf("byte,offset,payload_nibble,real_register_mask,checks,mismatches,jit_bytes\n");
 for (unsigned byte=0;byte<16;byte++) for (unsigned mask=0;mask<16;mask++) {
  count=0;unsigned jumps[8],njumps=0;
  for(unsigned i=0;i<4;i++)if(mask&(1u<<i))insn(BPF_ALU64|BPF_MOV|BPF_K,6+i,0,0,0x123400+17*i);
  root(var);insn(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr);
  insn(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,offset+byte);
  insn(BPF_LDX|BPF_B|BPF_MEM,0,0,0,0);
  insn(BPF_STX|BPF_DW|BPF_MEM,10,0,-8,0);
  root(var);
  unsigned long long payload=((unsigned long long)kop<<24)|(offset+byte);
  insn(BPF_ALU64|BPF_MOV|BPF_K,payload&15,BPF_PSEUDO_KOP_SIDECAR,(payload>>4)&65535,payload>>20);
  insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KOP_CALL,0,kop);
  insn(BPF_LDX|BPF_DW|BPF_MEM,1,10,-8,0);
  jumps[njumps++]=count;insn(BPF_JMP|BPF_JNE|BPF_X,0,1,0,0);
  for(unsigned i=0;i<4;i++)if(mask&(1u<<i)) {
   jumps[njumps++]=count;insn(BPF_JMP|BPF_JNE|BPF_K,6+i,0,0,0x123400+17*i);
  }
  insn(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);insn(BPF_JMP|BPF_EXIT,0,0,0,0);
  unsigned failure=count;insn(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1);insn(BPF_JMP|BPF_EXIT,0,0,0,0);
  for(unsigned i=0;i<njumps;i++)code[jumps[i]].off=failure-jumps[i]-1;
  LIBBPF_OPTS(bpf_prog_load_opts,opts,.prog_flags=BPF_F_SLEEPABLE,
              .log_buf=log,.log_size=sizeof(log),.log_level=1);
  int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"sidecar_regs","GPL",code,count,&opts);
  if(fd<0){fprintf(stderr,"load byte=%u mask=%u errno=%d\n%s",byte,mask,errno,log);return 1;}
  unsigned failures=0;
  for(unsigned trial=0;trial<32;trial++) {
   LIBBPF_OPTS(bpf_test_run_opts,run);
   int rc=bpf_prog_test_run_opts(fd,&run);
   if(rc || run.retval){fprintf(stderr,"run byte=%u mask=%u rc=%d value=%u\n",byte,mask,rc,run.retval);failures++;}
  }
  struct bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_prog_get_info_by_fd(fd,&info,&size)){perror("prog info size");return 1;}
  unsigned length=info.jited_prog_len;void *jit=calloc(length,1);
  if(!length){fprintf(stderr,"JIT disabled or JIT bytes unavailable\n");return 1;}
  memset(&info,0,sizeof(info));info.jited_prog_len=length;
  info.jited_prog_insns=(unsigned long)jit;
  if(!jit || bpf_prog_get_info_by_fd(fd,&info,&size)){perror("prog info bytes");return 1;}
  snprintf(path,sizeof(path),"%s/b%02u-m%02u.bin",argv[1],byte,mask);
  FILE *out=fopen(path,"wb");
  if(!out || fwrite(jit,1,length,out)!=length || fclose(out)){perror("write JIT");return 1;}
  free(jit);close(fd);total+=32;
  printf("%u,%u,%u,%u,32,%u,%u\n",byte,offset+byte,(offset+byte)&15,mask,failures,length);
  if(failures)return 1;
 }
 fprintf(stderr,"SIDECAR_REGISTER_CHECKS %u mismatches=0\n",total);
 btf__free(btf);return 0;
}
