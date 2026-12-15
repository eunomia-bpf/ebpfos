// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include "../link/state_admission.h"
#include "../../../runtime/link/entry_bpf.h"
#include "../../../runtime/tests/state_contract_fixture.h"
#include "inode_old.h"
#include "inode_good.h"
#include "inode_bad.h"
#include "sock_old.h"
#include "sock_good.h"
#include "sock_bad.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
static FILE *checks;
static int control;
static void check(const char *name, long actual, long expected)
{
 fprintf(checks,"%s,%ld,%ld,%d\n",name,actual,expected,actual==expected);fflush(checks);
 if(actual!=expected){fprintf(stderr,"%s: %ld != %ld errno=%d %s\n",name,actual,expected,errno,strerror(errno));exit(1);}
}
static int module_btf(void)
{
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)) {
  struct bpf_btf_info info={};char name[128];__u32 size=sizeof(info);
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"f7_fixture"))return fd;
  close(fd);
 }return -1;
}
static int program(struct btf *types, int btf, const char *name)
{
 int id=btf__find_by_name_kind(types,name,BTF_KIND_FUNC);check("source_function",id>0,1);
 int fd=rt_native_program_load(btf,id,name);check("native_program_loaded_before_state_check",fd>=0,1);return fd;
}
/* Key zero is the sole entry. Check the end directly so a repeated key cannot hang the guest. */
static void check_table(int map,void *value,int present)
{
 uint32_t key=0,unknown=1,next=UINT32_MAX;
 int expected=present?0:-ENOENT;

 check("map_lookup",bpf_map_lookup_elem(map,&key,value),expected);
 check("map_first",bpf_map_get_next_key(map,NULL,&next),expected);
 if(present)check("map_first_key",next,0);
 check("map_end",bpf_map_get_next_key(map,&key,&next),-ENOENT);
 next=UINT32_MAX;
 check("map_restart",bpf_map_get_next_key(map,&unknown,&next),expected);
 if(present)check("map_restart_key",next,0);
}
static int table(struct btf *types,int btf,const char *record,const char *variable,
 const char **fields,const int *programs,int count)
{
 int tid=btf__find_by_name_kind(types,record,BTF_KIND_STRUCT);
 int vid=btf__find_by_name_kind(types,variable,BTF_KIND_VAR);check("table_type",tid>0,1);check("table_variable",vid>0,1);
 printf("table %s type=%d variable=%d\n",variable,tid,vid);fflush(stdout);
 const struct btf_type *type=btf__type_by_id(types,tid);unsigned char *values=calloc(1,type->size);
 for(int j=0;j<count;j++) {
  int found=0;
  for(unsigned i=0;i<btf_vlen(type);i++)if(!strcmp(fields[j],btf__name_by_offset(types,btf_members(type)[i].name_off))) {
   uint64_t fd=programs[j];memcpy(values+btf_member_bit_offset(type,i)/8,&fd,8);found=1;
  }
  check("table_field",found,1);
 }
 int map=rt_operations_map_create(btf,tid,vid,type->size,"f7_methods");check("map_create",map>=0,1);
 uint32_t key=0;
 void *observed=calloc(1,type->size);
 if(!observed){perror("map readback");exit(1);}
 check_table(map,observed,0);
 check("map_populate",bpf_map_update_elem(map,&key,values,BPF_ANY),0);
 check_table(map,observed,1);
 check("map_delete",bpf_map_delete_elem(map,&key),0);
 check_table(map,observed,0);
 check("map_reinsert",bpf_map_update_elem(map,&key,values,BPF_ANY),0);
 check_table(map,observed,1);
 free(observed);free(values);return map;
}
static struct f7_probe probe(int fd,int mode,unsigned int command)
{
 static int diagnostics;
 struct f7_probe p={.fd=fd,.mode=mode};check("owner_control",ioctl(control,command,&p),0);
 if(command==F7_STEP && mode==0 && diagnostics++<2) {
  printf("L6 fd=%d type=%u cgroup=%llu table=%llx good=%u value=%u\n",fd,p.source_type,
   (unsigned long long)p.cgroup,(unsigned long long)p.table,p.active_good,p.value);fflush(stdout);
 }
 return p;
}
struct observations {struct f7_probe inode,sock;};
static void step(int file,int socketfd,int mode)
{
 if(mode==1) {
  check("real_ext4_inode_handle_fsync",fsync(file),0);int value;socklen_t size=sizeof(value);
  check("real_socket_getsockopt",getsockopt(socketfd,4242,0,&value,&size),0);
 } else {probe(file,mode,F7_STEP);probe(socketfd,mode,F7_STEP);}
}
static void transfer(int fd,void *data,size_t n,int sending)
{check("pipe_transfer",sending?write(fd,data,n):read(fd,data,n),n);}
static void child(int selected,int mode,int commands,int results)
{
 char path[64];snprintf(path,sizeof(path),"/output/checks-%d-%d.csv",mode,selected);checks=fopen(path,"w");
 fputs("check,actual,expected,passed\n",checks);
 if(selected) {
  int fd=open("/sys/fs/cgroup/selected/cgroup.procs",O_WRONLY);check("join_scope",fd>=0,1);
  char pid[32];int n=snprintf(pid,sizeof(pid),"%d",getpid());check("join_scope_write",write(fd,pid,n),n);close(fd);
 }
 int file=open(mode==1?"/dev/f7-inode":"/lower/data/shared",O_RDONLY),socketfd=socket(AF_MAX-2,SOCK_STREAM,0);
 check("shared_ext4_open",file>=0,1);check("shared_socket_open",socketfd>=0,1);
 if(mode==2)check("view_owner_boundary",ioctl(control,F7_BIND),0);
 struct observations o={probe(file,mode,F7_PROBE),probe(socketfd,mode,F7_PROBE)};
 check("handle_inode_selected",o.inode.selected,selected && mode==1);check("handle_sock_selected",o.sock.selected,selected);
 transfer(results,&o,sizeof(o),1);
 for(int i=0;i<128;i++) {
  char token;transfer(commands,&token,1,0);
  step(file,socketfd,mode);
  o=(struct observations){probe(file,mode,F7_PROBE),probe(socketfd,mode,F7_PROBE)};
  check("inode_accepts_peer_state",o.inode.value<=7,1);check("sock_accepts_peer_state",o.sock.value<=7,1);
  check("inode_own_store_range",o.inode.value<=(selected?3:7),1);
  check("sock_own_store_range",o.sock.value<=(selected?3:7),1);
  transfer(results,&o,sizeof(o),1);
 }
 char concurrent;transfer(commands,&concurrent,1,0);
 for(int i=0;i<512;i++)step(file,socketfd,mode);
 o=(struct observations){probe(file,mode,F7_PROBE),probe(socketfd,mode,F7_PROBE)};
 check("concurrent_inode_peer_invariant",o.inode.value<=7,1);
 check("concurrent_sock_peer_invariant",o.sock.value<=7,1);
 transfer(results,&o,sizeof(o),1);
 if(mode==2)check("view_rollback",ioctl(control,F7_UNBIND),0);
 close(file);close(socketfd);fclose(checks);_exit(0);
}
/* Compare the generated fields with the booted kernel before checking
 * split families. No module, operations map or rule is installed here. */
static void field_layout(struct btf *base, const char *record, const char *member,
                         const struct rt_state_contract *contract)
{
 int id=btf__find_by_name_kind(base,record,BTF_KIND_STRUCT);
 check("record_found",id>0,1);
 const struct btf_type *type=btf__type_by_id(base,id);
 check("field_count",contract->count,1);
 const struct rt_state_field *field=contract->fields;
 check("field_name",strcmp(field->name,member),0);
 for(unsigned i=0;i<btf_vlen(type);i++) {
  const struct btf_member *m=&btf_members(type)[i];
  if(strcmp(btf__name_by_offset(base,m->name_off),member))continue;
  check("field_bit_offset",btf_member_bit_offset(type,i),field->offset*8);
  check("field_not_bitfield",btf_member_bitfield_size(type,i),0);
  check("field_width",btf__resolve_size(base,m->type)*8,field->bits);
  return;
 }
 check("field_found",0,1);
}

static void check_families(void)
{
 const struct rt_state_contract *inode[]={&inode_old,&inode_good,&inode_bad};
 const struct rt_state_contract *sock[]={&sock_old,&sock_good,&sock_bad};
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);
 check("base_btf",libbpf_get_error(base),0);
 for(int i=0;i<3;i++) {
  field_layout(base,"inode","i_generation",inode[i]);
  field_layout(base,"sock","sk_priority",sock[i]);
 }
 btf__free(base);
 const char *names[]={"old","good","bad"};
 FILE *rows=fopen("/output/families.csv","w");
 check("results_open",rows!=NULL,1);
 fputs("inode,sock,result,errno,object,field,reason\n",rows);
 for(int i=0;i<3;i++)for(int j=0;j<3;j++) {
  struct rt_state_family families[]={{inode,1},{sock,1},{inode+i,1},{sock+j,1}};
  struct rt_state_error error={};
  errno=0;
  int rc=rt_state_families(families,4,&error);
  fprintf(rows,"%s,%s,%d,%d,%s,%s,%s\n",names[i],names[j],rc,errno,
          error.object?:"",error.field?:"",error.reason?:"");
 }
 check("results_close",fclose(rows),0);
}

int main(int argc, char **argv)
{
 checks=fopen("/output/checks.csv","w");fputs("check,actual,expected,passed\n",checks);
 if(argc==2 && !strcmp(argv[1],"--families")) {
  check_families();
  return fclose(checks)!=0;
 }
 if(argc!=1)return 2;
 control=open("/dev/f7-state",O_RDWR);check("owner_open",control>=0,1);
 check("cgroup_mount",mount("none","/sys/fs/cgroup","cgroup2",0,NULL),0);
 check("scope_create",mkdir("/sys/fs/cgroup/selected",0755),0);
 struct stat scope;check("scope_identity",stat("/sys/fs/cgroup/selected",&scope),0);
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/f7_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_btf();check("module_btf_fd",btf>=0,1);
 int programs[3][4],maps[3][3];const char *variants[]={"old","good","bad"};
 const char *prefix[]={"f7_fsync_","f7_getsockopt_","f7_inode_","f7_sock_"};
 const char *filefields[]={"fsync"},*sockfields[]={"getsockopt"},*methods[]={"inode","sock"};
 for(int v=0;v<3;v++) {
  for(int i=0;i<4;i++){char name[64];snprintf(name,sizeof(name),"%s%s",prefix[i],variants[v]);programs[v][i]=program(types,btf,name);}
  maps[v][0]=table(types,btf,"file_operations","f7_inode_ops",filefields,programs[v],1);
  maps[v][1]=table(types,btf,"proto_ops","f7_socket_ops",sockfields,&programs[v][1],1);
  maps[v][2]=table(types,btf,"f7_methods","f7_original_methods",methods,&programs[v][2],2);
 }
 struct bpf_kernel_rule_version versions[2]={
  {.operations_count=3,.operations_fds=(uintptr_t)maps[0]},
  {.operations_count=3,.operations_fds=(uintptr_t)maps[1]}};
 struct bpf_insn insns[]={
  {.code=BPF_LDX|BPF_MEM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_REG_1,.off=offsetof(struct bpf_kernel_rule_ctx,cgroup)},
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_2,.imm=(uint32_t)scope.st_ino},
  {.imm=(uint64_t)scope.st_ino>>32},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=1},
  {.code=BPF_JMP|BPF_JNE|BPF_X,.dst_reg=BPF_REG_1,.src_reg=BPF_REG_2,.off=1},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=2},
  {.code=BPF_JMP|BPF_EXIT}};
 char log[65536]={};int rule=rt_kernel_rule_load(insns,sizeof(insns)/sizeof(insns[0]),log,sizeof(log),"f7_scope_rule");
 FILE *logs=fopen("/output/verifier.log","w");fputs(log,logs);fclose(logs);check("normal_verified_rule",rule>=0,1);
 /* Separate component fragments still describe the same two live objects.
  * Every peer, including a locally valid bad singleton, must be compared
  * against the original of its object across these interleaved fragments. */
 const struct rt_state_contract *inode_original[]={&inode_old},*sock_original[]={&sock_old};
 const struct rt_state_contract *inode_peer[]={&inode_good},*sock_peer[]={&sock_good};
 const struct rt_state_contract *inode_no[]={&inode_bad},*sock_no[]={&sock_bad};
 struct rt_state_family families[]={{inode_original,1},{sock_original,1},{inode_peer,1},{sock_peer,1}};
 struct rt_state_error error;
 check("compatible_inode_accepts_more_inputs",inode_good.fields[0].accept_max>inode_old.fields[0].accept_max,1);
 check("compatible_sock_accepts_more_inputs",sock_good.fields[0].accept_max>sock_old.fields[0].accept_max,1);
 check("incompatible_inode_valid_alone",rt_state_compatible(&inode_bad,&inode_bad,&error),0);
 check("incompatible_sock_valid_alone",rt_state_compatible(&sock_bad,&sock_bad,&error),0);
 int file=open("/lower/data/shared",O_RDONLY),socketfd=socket(AF_MAX-2,SOCK_STREAM,0);
 check("initial_inode_open",file>=0,1);check("initial_sock_open",socketfd>=0,1);
 probe(file,0,F7_INIT);probe(socketfd,0,F7_INIT);
 int link=rt_kernel_rule_link_state(rule,versions,2,families,4,&error);check("compatible_rule_admitted",link>=0,1);
 check("compatible_split_domains_admitted",link>=0,1);
 struct bpf_link_info before={},after={};uint32_t size=sizeof(before);
 check("before_rule_info",bpf_link_get_info_by_fd(link,&before,&size),0);
 versions[1].operations_fds=(uintptr_t)maps[2];families[2].versions=inode_no;
 check("incompatible_inode_refused",rt_kernel_rule_link_state(rule,versions,2,families,4,&error),-1);
 check("incompatible_split_inode_refused",!strcmp(error.object,inode_old.object),1);
 check("inode_contract_errno",errno,EPROTO);check("inode_reason",!strcmp(error.reason,"writer leaves peer invariant"),1);
 families[2].versions=inode_peer;families[3].versions=sock_no;
 check("incompatible_sock_refused",rt_kernel_rule_link_state(rule,versions,2,families,4,&error),-1);
 check("incompatible_split_sock_refused",!strcmp(error.object,sock_old.object),1);
 check("sock_contract_errno",errno,EPROTO);check("sock_reason",!strcmp(error.reason,"writer leaves peer invariant"),1);
 size=sizeof(after);check("after_rule_info",bpf_link_get_info_by_fd(link,&after,&size),0);
 check("failed_admission_keeps_epoch",after.kernel_rule.epoch,before.kernel_rule.epoch);
 check("failed_admission_keeps_program",after.prog_id,before.prog_id);
 check("failed_admission_keeps_inode",probe(file,0,F7_PROBE).value,0);
 check("failed_admission_keeps_sock",probe(socketfd,0,F7_PROBE).value,0);
 for(int mode=0;mode<3;mode++) {
  if(mode){probe(file,mode,F7_INIT);probe(socketfd,mode,F7_INIT);}
  int command[2][2],result[2][2];pid_t children[2];struct observations observed[2];
  for(int i=0;i<2;i++) {
   check("command_pipe",pipe(command[i]),0);check("result_pipe",pipe(result[i]),0);
   children[i]=fork();check("fork_scope",children[i]>=0,1);
   if(!children[i]){close(command[i][1]);close(result[i][0]);child(i,mode,command[i][0],result[i][1]);}
   close(command[i][0]);close(result[i][1]);transfer(result[i][0],&observed[i],sizeof(observed[i]),0);
  }
  check("identical_real_ext4_inode",observed[0].inode.inode==observed[1].inode.inode && observed[0].inode.inode!=0,1);
  check("identical_real_linux_sock",observed[0].sock.sock==observed[1].sock.sock && observed[0].sock.sock!=0,1);
  unsigned expected=0;
  for(int iteration=0;iteration<128;iteration++)for(int i=0;i<2;i++) {
   char token=1;transfer(command[i][1],&token,1,1);transfer(result[i][0],&observed[i],sizeof(observed[i]),0);
   expected=(expected+1)&(i?3:7);
   check("inode_observes_peer_writes",observed[i].inode.value,expected);
   check("sock_observes_peer_writes",observed[i].sock.value,expected);
  }
  for(int i=0;i<2;i++){char token=1;transfer(command[i][1],&token,1,1);}
  for(int i=0;i<2;i++)transfer(result[i][0],&observed[i],sizeof(observed[i]),0);
  for(int i=0;i<2;i++){int status;waitpid(children[i],&status,0);check("scope_exit",status,0);close(command[i][1]);close(result[i][0]);}
 }
 check("rule_rollback",bpf_link_detach(link),0);close(link);
 struct f7_probe retained=probe(file,0,F7_STEP);check("original_accepts_retained_inode",retained.value<=7,1);
 retained=probe(socketfd,0,F7_STEP);check("original_accepts_retained_sock",retained.value<=7,1);
 close(file);close(socketfd);close(control);close(rule);
 for(int v=0;v<3;v++){for(int i=0;i<3;i++)close(maps[v][i]);for(int i=0;i<4;i++)close(programs[v][i]);}
 close(btf);btf__free(types);btf__free(base);fclose(checks);return 0;
}
