// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include "../link/entry_bpf.h"
static FILE *checks,*observations;static unsigned passed;static int mixed;
static void check(const char *name,long actual,long expected)
{
 fprintf(checks,"%s,%ld,%ld,%d\n",name,expected,actual,actual==expected);fflush(checks);
 if(actual!=expected){fprintf(stderr,"%s: expected %ld got %ld errno %d\n",name,expected,actual,errno);exit(1);}++passed;
}
static long result(int rc){return rc<0?-errno:rc;}
static int module_fd(const char *wanted)
{
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  struct bpf_btf_info info={};char name[128]={};uint32_t size=sizeof(info);int fd=bpf_btf_get_fd_by_id(id);
  if(fd<0)continue;info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,wanted))return fd;
  close(fd);
 }
 return -1;
}
struct layout{uint32_t type,var,size,offset[2];};
static struct layout layout(struct btf *types,const char *type,const char *var,const char *one,const char *two)
{
 struct layout l={};l.type=btf__find_by_name_kind(types,type,BTF_KIND_STRUCT);l.var=btf__find_by_name_kind(types,var,BTF_KIND_VAR);
 check("structure",(int)l.type>0,1);check("variable",(int)l.var>0,1);
 const struct btf_type *record=btf__type_by_id(types,l.type);l.size=record->size;const struct btf_member *members=btf_members(record);unsigned found=0;
 for(unsigned i=0;i<btf_vlen(record);++i){const char *name=btf__name_by_offset(types,members[i].name_off);if(!strcmp(name,one)){l.offset[0]=btf_member_bit_offset(record,i)/8;++found;}if(!strcmp(name,two)){l.offset[1]=btf_member_bit_offset(record,i)/8;++found;}}
 check("two_methods",found,2);return l;
}
static int populated(int btf,struct layout l,int a,int b,const char *name)
{
 int fd=rt_operations_map_create(btf,l.type,l.var,l.size,name);check("map_create",fd>=0,1);
 void *value=calloc(1,l.size);uint64_t x=a,y=b;uint32_t key=0;memcpy(value+l.offset[0],&x,8);memcpy(value+l.offset[1],&y,8);
 check("map_populate",result(bpf_map_update_elem(fd,&key,value,BPF_ANY)),0);free(value);return fd;
}
static int opened(void){int fd=open("/dev/v-operations",O_RDWR);check("object_open",fd>=0,1);return fd;}
static void observe(const char *phase,int fd,long seek,long tag,long step,long other)
{
 long a=lseek(fd,7,SEEK_SET),b=ioctl(fd,3,0),c=step<0?-1:ioctl(fd,0x400,0),d=step<0?-1:ioctl(fd,0x401,0);
 fprintf(observations,"%s,%ld,%ld,%ld,%ld\n",phase,a,b,c,d);fflush(observations);
 check("seek",a,seek+7);check("ioctl",b,tag+3);if(step>=0){check("step",c,step+7);check("other",d,other+9);}
}
static void fresh(const char *phase,long seek,long tag,long step,long other)
{int fd=opened();observe(phase,fd,seek,tag,step,other);close(fd);}
static void entry_values(long a,long b)
{
 if(!mixed)return;
 FILE *f=fopen("/proc/entry_link_probe","r");long x=-1,y=-1;check("entry_open",f!=NULL,1);check("entry_read",fscanf(f,"%ld,%ld",&x,&y),2);fclose(f);check("entry_a",x,a);check("entry_b",y,b);
}
static void stress_reader(int stop,int ack)
{
 unsigned long count=0,errors=0;char byte;
 while(read(stop,&byte,1)!=1){
  int fd=open("/dev/v-operations",O_RDWR);long a=-1,b=-1,c=-1,d=-1;
  if(fd>=0){a=lseek(fd,7,SEEK_SET);b=ioctl(fd,3,0);c=ioctl(fd,0x400,0);d=ioctl(fd,0x401,0);close(fd);}
  if(!((a==117&&b==223)||(a==1117&&b==2223))||
     !((c==337&&d==449)||(c==3337&&d==4449)))++errors;
  if(++count==1)write(ack,"1",1);
 }
 FILE *out=fopen("/output/composition-stress.csv","w");
 if(out){fprintf(out,"iterations,errors\n%lu,%lu\n",count,errors);fclose(out);}
 _exit(errors||!count?9:0);
}
static void move(const char *group)
{
 char path[128],value[32];snprintf(path,sizeof(path),"%s/cgroup.procs",group);snprintf(value,sizeof(value),"%d",getpid());int fd=open(path,O_WRONLY);check("group_move_open",fd>=0,1);check("group_move",write(fd,value,strlen(value)),strlen(value));close(fd);
}
#include "cgroup_composition_check.h"
int main(int argc,char **argv)
{
 if(argc==3&&!strcmp(argv[1],"--cgroup-exec")){struct cg_sample sample=cg_sample(-1);return write(atoi(argv[2]),&sample,sizeof(sample))==sizeof(sample)?0:17;}
 mixed=argc>1&&!strcmp(argv[1],"--mixed");
 int baseline=argc>1&&!strcmp(argv[1],"--baseline"),epoch=argc>1&&!strcmp(argv[1],"--migration");
 checks=fopen("/output/composition.csv","w");observations=fopen("/output/composition-observations.csv","w");if(!checks||!observations)return 2;
 fprintf(checks,"check,expected,actual,passed\n");fprintf(observations,"phase,seek,ioctl,step,other\n");
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL),*types=btf__parse_split("/sys/kernel/btf/operations_entry_fixture",base);
 check("base_btf",libbpf_get_error(base),0);check("module_btf",libbpf_get_error(types),0);int btf=module_fd("operations_entry_fixture");check("module_fd",btf>=0,1);
 struct layout files=layout(types,"file_operations","v_ops_files","llseek","unlocked_ioctl"),methods=layout(types,"v_operations","v_ops_callbacks","step","other");
 const char *names[]={"v_ops_seek_v1","v_ops_ioctl_v1","v_ops_step_v1","v_ops_other_v1","v_ops_seek_v2","v_ops_ioctl_v2","v_ops_step_v2","v_ops_other_v2"};int programs[8];
 for(int i=0;i<8;++i){int type=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("native_type",type>0,1);programs[i]=rt_native_program_load(btf,type,names[i]);check("native_load",programs[i]>=0,1);}
 int maps[6];maps[0]=populated(btf,files,programs[0],programs[1],"files_one");maps[1]=populated(btf,methods,programs[2],programs[3],"methods_one");maps[2]=populated(btf,files,programs[4],programs[5],"files_two");maps[3]=populated(btf,methods,programs[6],programs[7],"methods_two");
 FILE *device=fopen("/sys/class/misc/v-operations/dev","r");check("device_metadata",device!=NULL,1);unsigned major,minor;check("device_numbers",fscanf(device,"%u:%u",&major,&minor),2);fclose(device);
 if(access("/dev/v-operations",F_OK))check("device_node",mknod("/dev/v-operations",S_IFCHR|0600,makedev(major,minor)),0);
 int original=opened();observe("original",original,10,20,30,40);
 struct rt_entry_objects a1={.operations=&maps[0],.operations_count=1},b1={.operations=&maps[1],.operations_count=1},a2=a1,b2=b1;a2.operations=&maps[2];b2.operations=&maps[3];
 int entry_btf=-1,entry_programs[4]={-1,-1,-1,-1},entry_first[2],entry_second[2];uint32_t entry_targets[2];struct btf *entry_types=NULL;
 if(argc>1&&!strncmp(argv[1],"--cgroup",8)){close(original);cgroup_composition(base,btf,files,a1,b1,a2,b2,programs[1],!strcmp(argv[1],"--cgroup-baseline"),!strcmp(argv[1],"--cgroup-migration"));goto native_cleanup;}
 if(mixed){
  entry_types=btf__parse_split("/sys/kernel/btf/entry_link_fixture",base);check("entry_btf",libbpf_get_error(entry_types),0);entry_btf=module_fd("entry_link_fixture");check("entry_module_fd",entry_btf>=0,1);
  const char *targets[]={"entry_target_a","entry_target_b"},*versions[]={"entry_version_a1","entry_version_b1","entry_version_a2","entry_version_b2"};
  for(int j=0;j<2;++j){entry_targets[j]=btf__find_by_name_kind(entry_types,targets[j],BTF_KIND_FUNC);check("entry_target",(int)entry_targets[j]>0,1);}
  for(int j=0;j<4;++j){int id=btf__find_by_name_kind(entry_types,versions[j],BTF_KIND_FUNC);check("entry_version",id>0,1);entry_programs[j]=rt_native_program_load(entry_btf,id,versions[j]);check("entry_program",entry_programs[j]>=0,1);}
  for(int j=0;j<2;++j){entry_first[j]=entry_programs[j];entry_second[j]=entry_programs[j+2];}
  a1.target_fd=entry_btf;a1.targets=entry_targets;a1.programs=entry_first;a1.count=2;a2=a1;a2.operations=&maps[2];a2.programs=entry_second;entry_values(8,11);
 }
 int a=rt_entry_objects_link(&a1);check("first_component",a>=0,1);entry_values(108,211);int first=opened();observe("first_only",first,110,220,30,40);
 int b=rt_entry_objects_link(&b1);
 if(baseline){check("baseline_disjoint_refused",result(b),-EBUSY);fresh("baseline_unchanged",110,220,30,40);check("baseline_detach",result(bpf_link_detach(a)),0);close(a);fresh("baseline_original",10,20,30,40);close(first);close(original);goto native_cleanup;}
 check("second_component",b>=0,1);int both=opened();observe("both_one",both,110,220,330,440);observe("old_first_unchanged",first,110,220,30,40);observe("old_original_unchanged",original,10,20,30,40);
 int stop[2],ack[2];check("stress_stop_pipe",pipe2(stop,O_NONBLOCK),0);check("stress_ack_pipe",pipe(ack),0);
 pid_t reader=fork();if(!reader){close(stop[1]);close(ack[0]);stress_reader(stop[0],ack[1]);}
 check("stress_child",reader>0,1);close(stop[0]);close(ack[1]);char ready;check("stress_ready",read(ack[0],&ready,1),1);close(ack[0]);
 for(int cycle=0;cycle<16;++cycle){
  check("cycle_a_second",result(rt_entry_objects_update(a,&a2,&a1)),0);
  check("cycle_b_second",result(rt_entry_objects_update(b,&b2,&b1)),0);
  check("cycle_a_first",result(rt_entry_objects_update(a,&a1,&a2)),0);
  check("cycle_b_first",result(rt_entry_objects_update(b,&b1,&b2)),0);
 }
 check("stress_stop",write(stop[1],"1",1),1);close(stop[1]);int status;check("stress_wait",waitpid(reader,&status,0),reader);check("stress_clean",status,0);
 check("conflict_first",result(rt_entry_objects_link(&a2)),-EBUSY);check("conflict_second",result(rt_entry_objects_link(&b2)),-EBUSY);
 check("stale_first",result(rt_entry_objects_update(a,&a2,&a2)),-EPERM);check("update_first",result(rt_entry_objects_update(a,&a2,&a1)),0);fresh("a_two_b_one",1110,2220,330,440);entry_values(1008,2011);
 check("update_second",result(rt_entry_objects_update(b,&b2,&b1)),0);int two=opened();observe("both_two",two,1110,2220,3330,4440);observe("old_both_unchanged",both,110,220,330,440);
 check("rollback_second",result(rt_entry_objects_update(b,&b1,&b2)),0);fresh("rollback_b_only",1110,2220,330,440);
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);
 check("pin_first",result(bpf_obj_pin(a,"/sys/fs/bpf/composition-a")),0);check("pin_second",result(bpf_obj_pin(b,"/sys/fs/bpf/composition-b")),0);close(a);close(b);a=bpf_obj_get("/sys/fs/bpf/composition-a");b=bpf_obj_get("/sys/fs/bpf/composition-b");check("reopen_first",a>=0,1);check("reopen_second",b>=0,1);fresh("both_pinned",1110,2220,330,440);
 check("cgroup_mount",result(mount("none","/sys/fs/cgroup","cgroup2",0,NULL)),0);check("cgroup_mkdir",mkdir("/sys/fs/cgroup/composition",0755),0);int group=open("/sys/fs/cgroup/composition",O_DIRECTORY|O_RDONLY);check("group_fd",group>=0,1);
 struct rt_entry_objects selected=b2;selected.cgroup=1;selected.target_fd=group;int cg=rt_entry_objects_link(&selected);check("cgroup_component",cg>=0,1);
 move("/sys/fs/cgroup/composition");int local=opened();observe("cgroup_b_global_a",local,1110,2220,3330,4440);move("/sys/fs/cgroup");fresh("outside_cgroup",1110,2220,330,440);observe("created_in_cgroup",local,1110,2220,3330,4440);
 check("list_links",system("/bpftool -j link show > /output/composition-links.json"),0);check("list_maps",system("/bpftool -j map show > /output/composition-maps.json"),0);
 check("cgroup_detach",result(bpf_link_detach(cg)),0);close(cg);close(group);close(local);check("cgroup_remove",rmdir("/sys/fs/cgroup/composition"),0);
 static char logs[2][65536];struct bpf_object *object=bpf_object__open_file("/versions.o",NULL);check("bpf_open",libbpf_get_error(object),0);
 struct bpf_program *bp[]={bpf_object__find_program_by_name(object,"load_seek"),bpf_object__find_program_by_name(object,"load_ioctl")};const char *attach[]={"v_ops_seek","v_ops_ioctl"};
 for(int j=0;j<2;++j){check("bpf_program",bp[j]!=NULL,1);bpf_program__set_type(bp[j],BPF_PROG_TYPE_TRACING);bpf_program__set_expected_attach_type(bp[j],BPF_TRACE_REPLACE);bpf_program__set_flags(bp[j],BPF_F_EBPFOS_COMPONENT);bpf_program__set_log_buf(bp[j],logs[j],sizeof(logs[j]));bpf_program__set_log_level(bp[j],2);check("bpf_target",bpf_program__set_attach_target(bp[j],0,attach[j]),0);}
 int loaded=bpf_object__load(object);for(int j=0;j<2;++j){char path[64];snprintf(path,sizeof(path),"/output/composition-verifier-%d.log",j);FILE *f=fopen(path,"w");if(f){fwrite(logs[j],1,strnlen(logs[j],sizeof(logs[j])),f);fclose(f);}}check("bpf_verify_and_jit",loaded,0);
 maps[4]=populated(btf,files,bpf_program__fd(bp[0]),bpf_program__fd(bp[1]),"files_jit");maps[5]=populated(btf,files,bpf_program__fd(bp[0]),programs[1],"files_mixed");
 struct rt_entry_objects aj=a1,am=a1;aj.operations=&maps[4];am.operations=&maps[5];
 check("mixed_first",result(rt_entry_objects_update(a,&am,&a2)),0);int native_jit=opened();observe("a_mixed_b_one",native_jit,3110,220,330,440);
 check("jit_first",result(rt_entry_objects_update(a,&aj,&am)),0);int jit=opened();observe("a_jit_b_one",jit,3110,3220,-1,-1);entry_values(108,211);observe("retained_mixed_and_b",native_jit,3110,220,330,440);close(native_jit);
 check("list_programs",system("/bpftool -j prog show > /output/composition-programs.json"),0);
 check("restore_first",result(rt_entry_objects_update(a,&a1,&aj)),0);fresh("a_one_b_one",110,220,330,440);
 if(epoch){check("migration_commands",system("/usr/bin/python3.12 /repo/runtime/tests/component_epoch_guest.py cli > /output/migration.stdout 2>/output/migration.stderr"),0);fresh("after_migration_other_bindings",110,220,330,440);observe("jit_object_after_migration",jit,3110,3220,-1,-1);}
 check("detach_first",result(bpf_link_detach(a)),0);fresh("only_b_remains",10,20,330,440);entry_values(8,11);check("unpin_first",unlink("/sys/fs/bpf/composition-a"),0);close(a);observe("old_both_after_detach",both,110,220,330,440);
 check("detach_second",result(bpf_link_detach(b)),0);fresh("all_original",10,20,30,40);check("unpin_second",unlink("/sys/fs/bpf/composition-b"),0);close(b);
 a=rt_entry_objects_link(&a1);b=rt_entry_objects_link(&b1);check("close_first_create",a>=0,1);check("close_second_create",b>=0,1);close(a);fresh("last_close_keeps_b",10,20,330,440);close(b);fresh("last_close_b_original",10,20,30,40);
 int joint_maps[]={maps[0],maps[1]},joint_next[]={maps[2],maps[3]};struct rt_entry_objects joint={.operations=joint_maps,.operations_count=2},next=joint;next.operations=joint_next;
 int joint_link=rt_entry_objects_link(&joint);check("joint_component_create",joint_link>=0,1);fresh("joint_first",110,220,330,440);check("joint_update",result(rt_entry_objects_update(joint_link,&next,&joint)),0);fresh("joint_second",1110,2220,3330,4440);check("joint_conflict",result(rt_entry_objects_link(&a1)),-EBUSY);check("joint_detach",result(bpf_link_detach(joint_link)),0);close(joint_link);fresh("joint_original",10,20,30,40);
 close(jit);close(two);close(both);close(first);close(original);bpf_object__close(object);close(maps[4]);close(maps[5]);
 native_cleanup:
 if(mixed){for(int j=0;j<4;++j)close(entry_programs[j]);close(entry_btf);btf__free(entry_types);}
 for(int j=0;j<4;++j)close(maps[j]);for(int j=0;j<8;++j)close(programs[j]);close(btf);btf__free(types);btf__free(base);fprintf(stderr,"composition-passed,%u\n",passed);fclose(checks);fclose(observations);return 0;
}
