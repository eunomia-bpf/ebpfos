// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include "../link/entry_bpf.h"
static FILE *table;
static unsigned assertions;
static void check(const char *name,long actual,long expected)
{
 fprintf(table,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(table);
 if(actual!=expected){fprintf(stderr,"%s: expected %ld got %ld errno %d\n",name,expected,actual,errno);exit(1);}++assertions;
}
static long result(int rc){return rc<0?-errno:rc;}
static void write_file(const char *path,const char *value)
{
 int fd=open(path,O_WRONLY);check("write_open",fd>=0,1);
 check("write_value",write(fd,value,strlen(value)),strlen(value));close(fd);
}

static int module_btf(void)
{
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  struct bpf_btf_info info={};char name[128];uint32_t len=sizeof(info);int fd=bpf_btf_get_fd_by_id(id);
  if(fd<0)continue;
  info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&len)&&!strcmp(name,"operations_entry_fixture"))return fd;
  close(fd);
 }
 return -1;
}
struct layout {uint32_t type,variable,size,offset[2];};
static struct layout layout(struct btf *btf,const char *name,const char *variable,const char *first,const char *second)
{
 struct layout l={};l.type=btf__find_by_name_kind(btf,name,BTF_KIND_STRUCT);
 l.variable=btf__find_by_name_kind(btf,variable,BTF_KIND_VAR);
 check("table_struct",(int)l.type>0,1);check("table_variable",(int)l.variable>0,1);
 const struct btf_type *record=btf__type_by_id(btf,l.type);l.size=record->size;
 const struct btf_member *members=btf_members(record);unsigned found=0;
 for(unsigned i=0;i<btf_vlen(record);++i){
  const char *field=btf__name_by_offset(btf,members[i].name_off);
  if(!strcmp(field,first)){l.offset[0]=btf_member_bit_offset(record,i)/8;++found;}
  if(!strcmp(field,second)){l.offset[1]=btf_member_bit_offset(record,i)/8;++found;}
 }
 check("two_methods",found,2);return l;
}
static int new_map(int btf,struct layout l,const char *name)
{int fd=rt_operations_map_create(btf,l.type,l.variable,l.size,name);check("map_create",fd>=0,1);return fd;}
static int populate(int map,struct layout l,int a,int b)
{
 void *value=calloc(1,l.size);uint32_t key=0;uint64_t one=a,two=b;
 memcpy(value+l.offset[0],&one,sizeof(one));memcpy(value+l.offset[1],&two,sizeof(two));
 int rc=bpf_map_update_elem(map,&key,value,BPF_ANY);free(value);return rc;
}
static void map_ids(int map,struct layout l,int a,int b)
{
 uint32_t key=0;void *value=calloc(1,l.size);uint64_t observed[2];
 check("map_lookup",result(bpf_map_lookup_elem(map,&key,value)),0);
 memcpy(&observed[0],value+l.offset[0],8);memcpy(&observed[1],value+l.offset[1],8);
 int programs[]={a,b};
 for(int i=0;i<2;++i){struct bpf_prog_info pi={};uint32_t size=sizeof(pi);check("program_info",result(bpf_prog_get_info_by_fd(programs[i],&pi,&size)),0);check("method_program_id",observed[i],pi.id);}
 free(value);
}
static int opened(void){int fd=open("/dev/v-operations",O_RDWR);check("open_object",fd>=0,1);return fd;}
static void probe(int fd,long seek,long ioctl_tag,long step,long other)
{
 check("seek",lseek(fd,7,SEEK_SET),seek+7);check("ioctl",ioctl(fd,3,0),ioctl_tag+3);
 if(step>=0){check("step",ioctl(fd,0x400,0),step+7);check("other",ioctl(fd,0x401,0),other+9);}
}
/* These programs use ordinary map helpers, not any selected method. */
#define INS(C,D,S,O,V) ((struct bpf_insn){.code=(C),.dst_reg=(D),.src_reg=(S),.off=(O),.imm=(V)})
static int helper_baseline[2];
static void helper_control(int map,int update,int private_table,int supported_methods)
{
 struct bpf_insn code[16];unsigned n=0;
 code[n++]=INS(BPF_ST|BPF_MEM|BPF_W,10,0,-4,0);
 if(update==1){code[n++]=INS(BPF_ST|BPF_MEM|BPF_DW,10,0,-24,0);code[n++]=INS(BPF_ST|BPF_MEM|BPF_DW,10,0,-16,0);}
 code[n++]=INS(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_MAP_FD,0,map);code[n++]=INS(0,0,0,0,0);
 code[n++]=INS(BPF_ALU64|BPF_MOV|BPF_X,2,10,0,0);code[n++]=INS(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,-4);
 if(update==1){
  code[n++]=INS(BPF_ALU64|BPF_MOV|BPF_X,3,10,0,0);code[n++]=INS(BPF_ALU64|BPF_ADD|BPF_K,3,0,0,-24);
  code[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,4,0,0,BPF_ANY);
 }
 code[n++]=INS(BPF_JMP|BPF_CALL,0,0,0,update==2?BPF_FUNC_map_delete_elem:update?BPF_FUNC_map_update_elem:BPF_FUNC_map_lookup_elem);
 if(!update){
  code[n++]=INS(BPF_JMP|BPF_JEQ|BPF_K,0,0,2,0);
  code[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1);code[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
  code[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
 }
 code[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 static char log[65536];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_prog_load_opts,opts,.log_buf=log,.log_size=sizeof(log),.log_level=2,.prog_flags=BPF_F_SLEEPABLE);
 int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,update?"map_write":"map_read","GPL",code,n,&opts);
 char path[64];snprintf(path,sizeof(path),"/output/helper-%s-%s.log",private_table?"private":"array",update==2?"delete":update?"update":supported_methods==2?"lookup-absent":"lookup");FILE *f=fopen(path,"w");if(f){fwrite(log,1,strnlen(log,sizeof(log)),f);fclose(f);}
 if(supported_methods) check("helper_method_load",fd>=0,1);
 if(fd<0){check("helper_cold_refusal",private_table&&helper_baseline[update]&&errno==EINVAL,1);return;}
 LIBBPF_OPTS(bpf_test_run_opts,run);
 check("helper_test_run",result(bpf_prog_test_run_opts(fd,&run)),0);
 check(supported_methods?(update==2?"helper_delete":update?"helper_update":supported_methods==2?"helper_lookup_absent":"helper_lookup_present"):
       private_table?(update?"helper_update_refused":"helper_lookup_private"):(update?"helper_array_update":"helper_array_lookup"),
       run.retval,supported_methods?(update?0:supported_methods==1):private_table?(update?(uint32_t)-EOPNOTSUPP:0):(update?0:1));
 if(!private_table)helper_baseline[update]=1;
 close(fd);
}
static int ready(void)
{
 char value[16]={};int fd=open("/sys/module/operations_entry_fixture/parameters/ready",O_RDONLY);
 if(fd<0)return -1;
 int n=read(fd,value,sizeof(value));close(fd);return n>0?atoi(value):-1;
}
static uint32_t program_id(int fd)
{struct bpf_prog_info pi={};uint32_t size=sizeof(pi);check("program_info",result(bpf_prog_get_info_by_fd(fd,&pi,&size)),0);return pi.id;}
static struct bpf_link_info inspect(int link)
{
 struct bpf_link_info info={};uint32_t size=sizeof(info);check("link_info",result(bpf_link_get_info_by_fd(link,&info,&size)),0);
 check("entry_link",info.type,BPF_LINK_TYPE_ENTRY);check("two_operations",info.entry.operations_count,2);return info;
}
int main(int argc,char **argv)
{
 table=fopen("/output/operations-entry.csv","w");if(!table)return 2;
 fprintf(table,"check,expected,actual,passed\n");
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/operations_entry_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_btf();check("module_fd",btf>=0,1);
 struct layout files=layout(types,"file_operations","v_ops_files","llseek","unlocked_ioctl");
 struct layout methods=layout(types,"v_operations","v_ops_callbacks","step","other");
 const char *names[]={"v_ops_seek_v1","v_ops_ioctl_v1","v_ops_step_v1","v_ops_other_v1","v_ops_seek_v2","v_ops_ioctl_v2","v_ops_step_v2","v_ops_other_v2","v_ops_bad"};int programs[9];
 for(int i=0;i<9;++i){int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("native_function",id>0,1);programs[i]=rt_native_program_load(btf,id,names[i]);check("native_load",programs[i]>=0,1);}
 int maps[7];
 maps[0]=new_map(btf,files,"files_v1");maps[1]=new_map(btf,methods,"methods_v1");
 maps[2]=new_map(btf,files,"files_v2");maps[3]=new_map(btf,methods,"methods_v2");
 maps[4]=new_map(btf,files,"files_mixed");maps[5]=new_map(btf,files,"files_bpf");maps[6]=new_map(btf,files,"unready");
 if(argc>1&&!strcmp(argv[1],"--map-methods")){
  check("methods_initial_update",result(populate(maps[1],methods,programs[2],programs[3])),0);
  uint32_t retained=program_id(programs[2]),key=0;
  close(programs[2]);programs[2]=-1;
  helper_control(maps[1],0,1,1);
  helper_control(maps[1],1,1,1);
  void *value=calloc(1,methods.size);uint64_t observed[2];
  check("helper_updated_value",result(bpf_map_lookup_elem(maps[1],&key,value)),0);
  for(int i=0;i<2;++i){memcpy(&observed[i],value+methods.offset[i],8);check("helper_cleared_method",observed[i],0);}
  int previous=bpf_prog_get_fd_by_id(retained);check("old_map_program_retained",previous>=0,1);close(previous);
  check("methods_replacement",result(populate(maps[1],methods,programs[6],programs[7])),0);
  map_ids(maps[1],methods,programs[6],programs[7]);
  helper_control(maps[1],2,1,1);
  helper_control(maps[1],0,1,2);
  check("helper_deleted_value",result(bpf_map_lookup_elem(maps[1],&key,value)),-ENOENT);
  check("methods_reinsert",result(populate(maps[1],methods,programs[6],programs[7])),0);
  map_ids(maps[1],methods,programs[6],programs[7]);
  check("syscall_delete",result(bpf_map_delete_elem(maps[1],&key)),0);
  check("syscall_deleted_value",result(bpf_map_lookup_elem(maps[1],&key,value)),-ENOENT);
  previous=bpf_prog_get_fd_by_id(retained);check("deleted_map_retains_old_code",previous>=0,1);close(previous);
  free(value);for(int i=0;i<7;++i)close(maps[i]);
  for(int i=0;i<9;++i)if(programs[i]>=0)close(programs[i]);
  close(btf);btf__free(types);btf__free(base);fclose(table);return 0;
 }
 check("bad_final_member",result(populate(maps[0],files,programs[0],programs[8])),-EPROTOTYPE);
 uint32_t key=0;void *value=calloc(1,files.size);
 check("failed_map_unpublished",result(bpf_map_lookup_elem(maps[0],&key,value)),-ENOENT);
 uint64_t valid_seek=programs[0],valid_ioctl=programs[1];
 memcpy(value+files.offset[0],&valid_seek,8);memcpy(value+files.offset[1],&valid_ioctl,8);
 ((unsigned char *)value)[0]=1;
 check("non_method_data_refused",result(bpf_map_update_elem(maps[0],&key,value,BPF_ANY)),-EINVAL);free(value);
 check("populate_files_v1",result(populate(maps[0],files,programs[0],programs[1])),0);
 check("populate_methods_v1",result(populate(maps[1],methods,programs[2],programs[3])),0);
 check("populate_files_v2",result(populate(maps[2],files,programs[4],programs[5])),0);
 check("populate_methods_v2",result(populate(maps[3],methods,programs[6],programs[7])),0);
 check("immutable_map",result(populate(maps[0],files,programs[4],programs[5])),-EBUSY);
 int array=bpf_map_create(BPF_MAP_TYPE_ARRAY,"helper_baseline",sizeof(uint32_t),methods.size,1,NULL);check("helper_array_create",array>=0,1);
 helper_control(array,0,0,0);helper_control(array,1,0,0);
 helper_control(maps[1],0,1,0);helper_control(maps[1],1,1,0);close(array);
 map_ids(maps[0],files,programs[0],programs[1]);map_ids(maps[1],methods,programs[2],programs[3]);
 FILE *device=fopen("/sys/class/misc/v-operations/dev","r");check("device_metadata",device!=NULL,1);
 unsigned major,minor;check("device_numbers",fscanf(device,"%u:%u",&major,&minor),2);fclose(device);
 if(access("/dev/v-operations",F_OK))check("device_node",mknod("/dev/v-operations",S_IFCHR|0600,makedev(major,minor)),0);
 int original=opened();probe(original,10,20,30,40);
 int first[]={maps[0],maps[1]},second[]={maps[2],maps[3]},unready[]={maps[0],maps[6]};
 struct rt_entry_objects v1={.operations=first,.operations_count=2},v2={.operations=second,.operations_count=2},bad=v1;
 bad.operations=unready;check("unready_link",result(rt_entry_objects_link(&bad)),-ENODATA);
 int link=rt_entry_objects_link(&v1);check("global_create",link>=0,1);
 int old=opened();probe(old,110,220,330,440);probe(original,10,20,30,40);
 check("owner_conflict",result(rt_entry_objects_link(&v2)),-EBUSY);
 bad=v2;bad.operations_count=1;check("partial_update",result(rt_entry_objects_update(link,&bad,NULL)),-EINVAL);
 check("stale_update",result(rt_entry_objects_update(link,&v2,&v2)),-EPERM);
 int reversed[]={maps[3],maps[2]};bad=v2;bad.operations=reversed;check("retarget_refused",result(rt_entry_objects_update(link,&bad,&v1)),-EINVAL);
 check("global_update",result(rt_entry_objects_update(link,&v2,&v1)),0);
 int next=opened();probe(next,1110,2220,3330,4440);probe(old,110,220,330,440);
 check("global_rollback",result(rt_entry_objects_update(link,&v1,&v2)),0);
 int rollback=opened();probe(rollback,110,220,330,440);
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);
 check("map_pin",result(bpf_obj_pin(maps[0],"/sys/fs/bpf/operations-map")),0);close(maps[0]);maps[0]=bpf_obj_get("/sys/fs/bpf/operations-map");first[0]=maps[0];check("map_reopen",maps[0]>=0,1);
 check("link_pin",result(bpf_obj_pin(link,"/sys/fs/bpf/operations-link")),0);close(link);link=bpf_obj_get("/sys/fs/bpf/operations-link");check("link_reopen",link>=0,1);
 struct bpf_link_info state=inspect(link);check("global_scope",state.entry.cgroup_id,0);
 check("bpftool_maps",system("/bpftool -j map show > /output/operations-maps.json 2>/output/map.err"),0);
 check("bpftool_programs",system("/bpftool -j prog show > /output/operations-programs.json 2>/output/prog.err"),0);
 check("bpftool_links",system("/bpftool -j link show > /output/operations-links.json 2>/output/link.err"),0);
 check("bpftool_dump",system("/bpftool -j map dump pinned /sys/fs/bpf/operations-map > /output/operations-dump.json 2>/output/dump.err"),0);
 static char logs[2][65536];
 struct bpf_object *object=bpf_object__open_file("/versions.o",NULL);check("bpf_open",libbpf_get_error(object),0);
 struct bpf_program *bp[]={bpf_object__find_program_by_name(object,"load_seek"),bpf_object__find_program_by_name(object,"load_ioctl")};
 const char *attach[]={"v_ops_seek","v_ops_ioctl"};
 for(int i=0;i<2;++i){check("bpf_program",bp[i]!=NULL,1);bpf_program__set_type(bp[i],BPF_PROG_TYPE_TRACING);bpf_program__set_expected_attach_type(bp[i],BPF_TRACE_REPLACE);bpf_program__set_flags(bp[i],BPF_F_EBPFOS_COMPONENT);bpf_program__set_log_buf(bp[i],logs[i],sizeof(logs[i]));bpf_program__set_log_level(bp[i],2);check("bpf_target",bpf_program__set_attach_target(bp[i],0,attach[i]),0);}
 int loaded=bpf_object__load(object);
 for(int i=0;i<2;++i){char path[64];snprintf(path,sizeof(path),"/output/verifier-%d.log",i);FILE *log=fopen(path,"w");if(log){fwrite(logs[i],1,strnlen(logs[i],sizeof(logs[i])),log);fclose(log);}}
 check("bpf_verify_and_jit",loaded,0);
 int verified[]={bpf_program__fd(bp[0]),bpf_program__fd(bp[1])};
 FILE *compiled=fopen("/output/bpf-info.csv","w");if(compiled)fprintf(compiled,"member,id,type,verified_insns,jited_prog_len\n");
 for(int i=0;i<2;++i){struct bpf_prog_info pi={};uint32_t size=sizeof(pi);check("bpf_info",result(bpf_prog_get_info_by_fd(verified[i],&pi,&size)),0);check("verified_instructions",pi.verified_insns>0,1);check("jited_instructions",pi.jited_prog_len>0,1);if(compiled)fprintf(compiled,"%d,%u,%u,%u,%u\n",i,pi.id,pi.type,pi.verified_insns,pi.jited_prog_len);}
 if(compiled)fclose(compiled);
 check("populate_mixed",result(populate(maps[4],files,programs[4],verified[1])),0);
 check("populate_bpf",result(populate(maps[5],files,verified[0],verified[1])),0);
 int mixed[]={maps[4],maps[3]},bpf[]={maps[5],maps[3]};struct rt_entry_objects vm=v1,vb=v1;vm.operations=mixed;vb.operations=bpf;
 check("mixed_update",result(rt_entry_objects_update(link,&vm,&v1)),0);int fm=opened();probe(fm,1110,3220,-1,-1);
 check("bpf_update",result(rt_entry_objects_update(link,&vb,&vm)),0);int fb=opened();probe(fb,3110,3220,-1,-1);
 check("restore_native",result(rt_entry_objects_update(link,&v2,&vb)),0);
 check("held_setup",result(rt_entry_objects_update(link,&v1,&v2)),0);int held=opened();
 uint32_t old_id=program_id(programs[0]);
 close(original);close(old);close(next);close(rollback);close(fm);close(fb);
 write_file("/sys/module/operations_entry_fixture/parameters/hold","1");
 pid_t child=fork();
 if(!child){close_range(3,held-1,0);close_range(held+1,UINT_MAX,0);long value=lseek(held,7,SEEK_SET);close(held);FILE *f=fopen("/output/held-frame.csv","w");if(f){fprintf(f,"old_return,expected\n%ld,117\n",value);fclose(f);}_exit(value==117?0:7);}
 check("held_child",child>0,1);close(held);
 for(int i=0;i<1000&&ready()!=1;++i)usleep(10000);
 check("old_frame_ready",ready(),1);
 check("update_while_held",result(rt_entry_objects_update(link,&v2,&v1)),0);int fresh=opened();probe(fresh,1110,2220,3330,4440);close(fresh);
 check("map_unpin",result(unlink("/sys/fs/bpf/operations-map")),0);check("link_unpin",result(unlink("/sys/fs/bpf/operations-link")),0);close(link);
 int restored=opened();probe(restored,10,20,30,40);close(restored);
 for(int i=0;i<7;++i)close(maps[i]);
 for(int i=0;i<9;++i)close(programs[i]);
 bpf_object__close(object);close(btf);btf__free(types);btf__free(base);
 int retained=bpf_prog_get_fd_by_id(old_id);check("old_program_retained",retained>=0,1);if(retained>=0)close(retained);
 write_file("/sys/module/operations_entry_fixture/parameters/hold","0");int status;check("held_wait",waitpid(child,&status,0),child);check("old_frame_return",status,0);
 int gone=0;
 for(int i=0;i<1000;++i){int fd=bpf_prog_get_fd_by_id(old_id);if(fd<0&&errno==ENOENT){gone=1;break;}if(fd>=0)close(fd);usleep(10000);}
 check("old_program_retired",gone,1);fprintf(stderr,"operations-entry-passed,%u\n",assertions);fclose(table);return 0;
}
