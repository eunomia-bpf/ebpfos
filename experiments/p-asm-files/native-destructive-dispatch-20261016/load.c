#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/capability.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
static char logbuf[1024*1024];
static struct bpf_insn insn(unsigned char code,unsigned char dst,unsigned char src,short off,int imm){return(struct bpf_insn){.code=code,.dst_reg=dst,.src_reg=src,.off=off,.imm=imm};}
static int drop(void){struct __user_cap_header_struct h={.version=_LINUX_CAPABILITY_VERSION_3};struct __user_cap_data_struct d[2]={};if(syscall(SYS_capget,&h,d))return 1;d[CAP_SYS_BOOT/32].effective&=~(1u<<(CAP_SYS_BOOT%32));d[CAP_SYS_BOOT/32].permitted&=~(1u<<(CAP_SYS_BOOT%32));return syscall(SYS_capset,&h,d);}
int main(int argc,char **argv){
 struct btf *btf=btf__parse(argc==2?argv[1]:"/sys/kernel/btf/vmlinux",NULL);if(libbpf_get_error(btf))return 2;
 unsigned chosen=0,bytes=0;const char *name=NULL;
 for(unsigned i=1;i<btf__type_cnt(btf);i++){
  const struct btf_type *f=btf__type_by_id(btf,i);if(!btf_is_func(f))continue;const char *n=btf__name_by_offset(btf,f->name_off);
  if(strncmp(n,"__ebpfos_checked_destructive_status_p",strlen("__ebpfos_checked_destructive_status_p"))||strstr(n,"_type"))continue;
  const struct btf_type *p=btf__type_by_id(btf,f->type);if(!btf_is_func_proto(p)||btf_vlen(p)!=2||strstr(n,"_null"))continue;
  if(p->type && !btf_is_int(btf__type_by_id(btf,btf__resolve_type(btf,p->type))))continue;
  const struct btf_type *a=btf__type_by_id(btf,btf__resolve_type(btf,btf_params(p)[0].type));if(!btf_is_ptr(a))continue;
  const struct btf_type *s=btf__type_by_id(btf,btf__resolve_type(btf,a->type));if(!btf_is_int(s)||s->size!=8)continue;
  char witness[256];snprintf(witness,sizeof(witness),"%s_type",n);int wid=btf__find_by_name_kind(btf,witness,BTF_KIND_FUNC);if(wid<0)continue;
  const struct btf_type *w=btf__type_by_id(btf,btf__type_by_id(btf,wid)->type);if(!btf_is_func_proto(w))continue;
  int okay=1;for(unsigned j=0;j<btf_vlen(w);j++){const struct btf_type *m=btf__type_by_id(btf,btf__resolve_type(btf,btf_params(w)[j].type));if(!btf_is_int(m)||m->size>8)okay=0;}
  unsigned extent=(btf_vlen(w)+2)*8;if(extent>128)continue;
  if(okay){chosen=i;bytes=extent;name=n;break;}
 }
 if(!chosen)return 3;
 if(argc==2){printf("selected=%s bytes=%u\n",name,bytes);return 0;}
 struct bpf_insn code[32];unsigned count=0;
 for(unsigned off=8;off<=bytes;off+=8)code[count++]=insn(BPF_ST|BPF_DW|BPF_MEM,BPF_REG_10,0,-(short)off,off==8?1:0);
 code[count++]=insn(BPF_ALU64|BPF_MOV|BPF_X,BPF_REG_1,BPF_REG_10,0,0);code[count++]=insn(BPF_ALU64|BPF_ADD|BPF_K,BPF_REG_1,0,0,-(int)bytes);
 code[count++]=insn(BPF_ALU64|BPF_MOV|BPF_K,BPF_REG_2,0,0,bytes);
 code[count++]=insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,chosen);
 code[count++]=insn(BPF_LDX|BPF_DW|BPF_MEM,BPF_REG_0,BPF_REG_10,-8,0);code[count++]=insn(BPF_JMP|BPF_EXIT,0,0,0,0);
 fflush(NULL);pid_t child=fork();if(!child){if(drop())_exit(4);LIBBPF_OPTS(bpf_prog_load_opts,o,.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT,.log_buf=logbuf,.log_size=sizeof(logbuf),.log_level=2);int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"p_no_boot","GPL",code,count,&o);printf("P_CAP_REFUSAL,%d,%d,%s\n",fd,fd<0?errno:0,name);puts(logbuf);fflush(NULL);_exit(fd<0&&strstr(logbuf,"destructive kfunc calls require CAP_SYS_BOOT")?0:5);}
 int status;waitpid(child,&status,0);if(!WIFEXITED(status)||WEXITSTATUS(status))return 6;
 LIBBPF_OPTS(bpf_prog_load_opts,o,.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT,.log_buf=logbuf,.log_size=sizeof(logbuf),.log_level=2);int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"p_effect","GPL",code,count,&o);printf("P_TYPED_LOAD,%d,%d,%s,%u\n",fd,fd<0?errno:0,name,bytes);puts(logbuf);if(fd<0)return 7;
 unsigned char machine[8192];unsigned long long address=0;
 struct bpf_prog_info info={.jited_prog_len=sizeof(machine),.jited_prog_insns=(unsigned long)machine,.nr_jited_ksyms=1,.jited_ksyms=(unsigned long)&address};unsigned length=sizeof(info);
 if(!bpf_obj_get_info_by_fd(fd,&info,&length)&&info.jited_prog_len&&info.jited_prog_len<=sizeof(machine)){
  FILE *f=fopen("/output/boundary-jit.bin","wb");if(f){fwrite(machine,1,info.jited_prog_len,f);fclose(f);}unsigned long target=0;char symbol[1024],kind;unsigned long value;f=fopen("/proc/kallsyms","r");if(f){char *line=NULL;size_t capacity=0;while(getline(&line,&capacity,f)>0)if(sscanf(line,"%lx %c %1023s",&value,&kind,symbol)==3&&!strcmp(symbol,name)){target=value;break;}free(line);fclose(f);}printf("P_BOUNDARY_JIT,%llx,%u,%lx,%s\n",address,info.jited_prog_len,target,name);
 }
 LIBBPF_OPTS(bpf_test_run_opts,run);int rc=bpf_prog_test_run_opts(fd,&run);printf("P_TYPED_INVALID_TARGET,%d,%u\n",rc,run.retval);close(fd);return rc||run.retval!=1?8:0;
}
