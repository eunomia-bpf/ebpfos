// SPDX-License-Identifier: MIT
/* Execute paired identity/root relocations against one shared map backing. */
#include <linux/bpf.h>
static char log_buffer[65536];
static unsigned long values[512];
static int bpf(int command, union bpf_attr *attr)
{
 return syscall(__NR_bpf, command, attr, sizeof(*attr));
}
int main(int argc, char **argv)
{
 struct bpf_insn code[512];
 struct stat status;
 struct bpf_prog_info info = {0};
 union bpf_attr attr = {0};
 unsigned int key=0, relocated=0, scalar=0;
 unsigned long canonical=0xffff888002000040UL;
 unsigned long identities[4]={canonical,0,canonical+8,canonical};
 int input, map, program;
 if (argc!=2 || (input=open(argv[1],O_RDONLY))<0 || fstat(input,&status) ||
     status.st_size<=0 || status.st_size>(long)sizeof(code) || status.st_size%8 ||
     read(input,code,status.st_size)!=status.st_size) return 1;
 close(input);
 attr.map_type=BPF_MAP_TYPE_ARRAY; attr.max_entries=1;
 attr.key_size=4; attr.value_size=sizeof(values);
 map=bpf(BPF_MAP_CREATE,&attr); if(map<0)return 1;
 for(unsigned int i=0;i<status.st_size/sizeof(code[0]);i++) {
  if(code[i].code!=(BPF_LD|BPF_DW|BPF_IMM))continue;
  if(code[i].src_reg==BPF_PSEUDO_MAP_VALUE) {
   if(code[i].imm!=1 || code[i+1].imm<0 || code[i+1].imm>88)return 1;
   code[i].imm=map; relocated++;
  } else {
   unsigned long constant=(unsigned int)code[i].imm | ((unsigned long)(unsigned int)code[i+1].imm<<32);
   if(code[i].src_reg || constant!=canonical)return 1;
   scalar++;
  }
  i++;
 }
 if(!relocated || scalar!=1)return 1;
 memset(&attr,0,sizeof(attr)); attr.prog_type=BPF_PROG_TYPE_SYSCALL;
 attr.prog_flags=BPF_F_SLEEPABLE; attr.insns=(unsigned long)code;
 attr.insn_cnt=status.st_size/sizeof(code[0]); attr.license=(unsigned long)"GPL";
 attr.log_buf=(unsigned long)log_buffer; attr.log_size=sizeof(log_buffer); attr.log_level=1;
 program=bpf(BPF_PROG_LOAD,&attr);
 printf("load_fd=%d errno=%d\n%s\n",program,program<0?errno:0,log_buffer);
 if(program<0)return 1;
 memset(&attr,0,sizeof(attr)); attr.info.bpf_fd=program;
 attr.info.info_len=sizeof(info); attr.info.info=(unsigned long)&info;
 if(bpf(BPF_OBJ_GET_INFO_BY_FD,&attr) || !info.jited_prog_len)return 1;
 values[8]=31;
 for(unsigned int i=9;i<512;i++)values[i]=0xa5a5a5a5a5a5a5a5UL;
 for(unsigned int iteration=0;iteration<4;iteration++) {
  unsigned long expected_calls=iteration==3?2:1;
  values[0]=identities[iteration];
  memset(&attr,0,sizeof(attr)); attr.map_fd=map; attr.key=(unsigned long)&key; attr.value=(unsigned long)values;
  if(bpf(BPF_MAP_UPDATE_ELEM,&attr))return 1;
  memset(&attr,0,sizeof(attr)); attr.test.prog_fd=program;
  if(bpf(BPF_PROG_TEST_RUN,&attr) || attr.test.retval!=((iteration==0 || iteration==3)?77U:0U))return 1;
  unsigned int returned=attr.test.retval;
  memset(&attr,0,sizeof(attr)); attr.map_fd=map; attr.key=(unsigned long)&key; attr.value=(unsigned long)values;
  if(bpf(BPF_MAP_LOOKUP_ELEM,&attr))return 1;
  if(values[0]!=identities[iteration] || values[1]!=77 || values[2]!=expected_calls ||
     values[3]!=(iteration>=2) || values[4]!=42 || values[5]!=42 || values[8]!=31)return 1;
  for(unsigned int i=6;i<8;i++)if(values[i])return 1;
  for(unsigned int i=9;i<512;i++)if(values[i]!=(i==11?0xa5a5a5a50000002aUL:0xa5a5a5a5a5a5a5a5UL))return 1;
  printf("case=%u returned=%u calls=%lu descriptor=%lu alias_seen=%lu rejected=%lu\n",iteration,returned,values[2],values[8],values[4],values[3]);
 }
 printf("upstream_jited_bytes=%u scalar_identity_relocations=%u shared_map_relocations=%u\n",info.jited_prog_len,scalar,relocated);
 puts("LLVM_READONLY_PUBLISHED_ROOT_EXECUTION_PASS");
 return 0;
}
