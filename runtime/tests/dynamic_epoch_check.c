// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/mount.h>
#include <sys/wait.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include "../link/component_version.h"
#include "../link/entry_bpf.h"
#ifdef V_PRESERVE
#include "migration-data.h"
#define BYTES (GM_OLD_SIZE>GM_NEW_SIZE?GM_OLD_SIZE:GM_NEW_SIZE)
#else
#define BYTES 16
#endif
struct expected {uint64_t id,a,b,address,heap_address;};
struct observed {uint64_t id,address;unsigned char value[BYTES];};
static struct expected model[32];static unsigned count=4;static uint64_t next_id=5;
static FILE *checks,*states;static int create_fd,remove_fd,grouped;
static unsigned target_count=4;
static uint64_t second_a[3]={31,32,33};
#ifdef V_NESTED
static int nested_overflow;
#endif
static void check(const char *name,long actual,long expected)
{fprintf(checks,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(checks);if(actual!=expected){fprintf(stderr,"%s: %ld != %ld errno=%d\n",name,actual,expected,errno);exit(1);}}
static long rc(int error){return error<0?-errno:error;}
static unsigned long value(const char *name)
{
 char path[256];if(!strcmp(name,"sum"))snprintf(path,sizeof(path),"/proc/dyn_epoch_sum");
 else snprintf(path,sizeof(path),"/sys/module/dynamic_epoch_fixture/parameters/%s",name);
 FILE *file=fopen(path,"r");unsigned long result=0;check("parameter_read",file&&fscanf(file,"%lu",&result)==1,1);fclose(file);return result;
}
static void put(const char *name,unsigned long n)
{
 char path[256],text[32];int fd;
 if(!strcmp(name,"create"))fd=create_fd;else if(!strcmp(name,"remove"))fd=remove_fd;
 else {snprintf(path,sizeof(path),"/sys/module/dynamic_epoch_fixture/parameters/%s",name);fd=open(path,O_WRONLY);}
 check("parameter_open",fd>=0,1);int bytes=snprintf(text,sizeof(text),"%lu",n);
 check("parameter_seek",lseek(fd,0,SEEK_SET),0);check("parameter_write",write(fd,text,bytes),bytes);
 if(fd!=create_fd&&fd!=remove_fd)close(fd);
}
static unsigned long sum(void){unsigned long result=0;for(unsigned i=0;i<count;++i)result+=model[i].a+model[i].b;return result;}
static void second_snapshot(const char *name,int wide)
{
 if(!grouped)return;
 unsigned char data[48],expected[48]={};int fd=open("/proc/dyn_epoch_second",O_RDONLY);
 check("second_open",fd>=0,1);check("second_bytes",read(fd,data,sizeof(data)),sizeof(data));close(fd);
 for(unsigned i=0;i<3;++i){
  if(wide){uint64_t fields[]={second_a[i],41+i};memcpy(expected+i*16,fields,16);}
  else {uint32_t fields[]={second_a[i],41+i};memcpy(expected+i*16,fields,8);}
 }
 check("second_representation",memcmp(data,expected,sizeof(data)),0);check("second_layout",value("second_layout"),wide);
 char path[256];snprintf(path,sizeof(path),"/output/%s.secondary.bin",name);FILE *file=fopen(path,"wb");check("second_file",file!=NULL,1);check("second_write",fwrite(data,1,sizeof(data),file),sizeof(data));fclose(file);
}
static void snapshot(const char *name,int wide)
{
#ifdef V_HEAP
 uint64_t addresses[32];int heap=open("/proc/dyn_epoch_heap_addresses",O_RDONLY);check("heap_addresses_open",heap>=0,1);
 check("heap_addresses_bytes",read(heap,addresses,sizeof(addresses)),count*sizeof(addresses[0]));close(heap);
 for(unsigned i=0;i<count;++i){check("heap_pointer_live",addresses[i]!=0,1);
  if(model[i].heap_address)check("heap_address",addresses[i],model[i].heap_address);else model[i].heap_address=addresses[i];
 }
 char heap_path[256];snprintf(heap_path,sizeof(heap_path),"/output/%s.heap.bin",name);FILE *heap_file=fopen(heap_path,"wb");check("heap_snapshot_file",heap_file!=NULL,1);
 check("heap_snapshot_bytes",fwrite(addresses,1,count*sizeof(addresses[0]),heap_file),count*sizeof(addresses[0]));fclose(heap_file);
#endif
 struct observed actual[32];size_t at=0;ssize_t n;int fd=open("/proc/dyn_epoch_population",O_RDONLY);check("population_open",fd>=0,1);
 while(at<sizeof(actual)&&(n=read(fd,(char *)actual+at,sizeof(actual)-at))>0)at+=n;close(fd);
 check("population_bytes",at,count*sizeof(actual[0]));
 for(unsigned i=0;i<count;++i){
  check("object_id",actual[i].id,model[i].id);
  if(model[i].address)check("object_address",actual[i].address,model[i].address);else model[i].address=actual[i].address;
  unsigned char expected[BYTES]={};
  if(wide){
#ifdef V_PRESERVE
   memcpy(expected,&model[i].a,8);memcpy(expected+BYTES-8,&model[i].b,8);
#else
   uint64_t fields[]={model[i].a,model[i].b};memcpy(expected,fields,16);
#endif
  }
  else {uint32_t fields[]={model[i].a,model[i].b};memcpy(expected,fields,8);}
#ifdef V_NESTED
  for(unsigned j=0;j<2;++j){
   uint64_t c=model[i].a+model[i].id+j,d=model[i].id*2+j;
   if(nested_overflow&&i==count-1&&j==1)d=1ULL<<40;
   if(wide){uint64_t fields[]={c,d};memcpy(expected+40+j*16,fields,16);}
   else {uint32_t fields[]={c,d};memcpy(expected+40+j*8,fields,8);}
  }
#endif
#ifdef V_PRESERVE
  static const struct {unsigned offset,bytes;} ranges[]=GM_PRESERVED_RANGES;
  for(unsigned j=0;j<GM_PRESERVED_COUNT;++j)
   memcpy(expected+ranges[j].offset,actual[i].value+ranges[j].offset,ranges[j].bytes);
#endif
  check("object_representation",memcmp(actual[i].value,expected,BYTES),0);
 }
#ifdef V_PRESERVE
 check("preserved_state",value("preserved_valid"),1);
#endif
 check("observed_sum",value("sum"),sum());check("live_count",value("live"),count);check("layout",value("layout"),wide);
 char path[256];snprintf(path,sizeof(path),"/output/%s.bin",name);FILE *file=fopen(path,"wb");check("snapshot_file",file!=NULL,1);check("snapshot_write",fwrite(actual,1,at,file),at);fclose(file);
 fprintf(states,"%s,%u,%u,%lu\n",name,count,wide,sum());fflush(states);second_snapshot(name,wide);
}
static uint64_t create(unsigned long seed)
{
#ifdef V_SHARED_OWNER
 unsigned long before=value(next_id&1?"peer_allocations":"primary_allocations");
 put(next_id&1?"create_peer":"create",seed);
 check(next_id&1?"peer_allocation":"primary_allocation",value(next_id&1?"peer_allocations":"primary_allocations"),before+1);
#else
 put("create",seed);
#endif
 uint64_t id=next_id++;model[count++]=(struct expected){.id=id,.a=seed,.b=7};return id;
}
static uint64_t remove_object(uint64_t id)
{
 unsigned i=0;for(;i<count;++i)if(!id||model[i].id==id)break;check("model_remove",i<count,1);
 uint64_t address=model[i].address;put("remove",id);memmove(model+i,model+i+1,(count-i-1)*sizeof(model[0]));--count;return address;
}
static void add(unsigned long n){put("add",n);for(unsigned i=0;i<count;++i)model[i].a+=n;}
static int module_btf(void)
{
 uint32_t id=0;while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;char name[128]={};struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};uint32_t size=sizeof(info);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"dynamic_epoch_fixture"))return fd;close(fd);
 }return -1;
}
static int update(int link,int *next,int *old,int forward,int reverse)
{int error=-EBUSY;for(unsigned i=0;i<100;++i){error=rc(rt_entry_epoch_update(link,next,old,target_count,forward,reverse));if(error!=-EBUSY&&error!=-EADDRINUSE)return error;usleep(10000);}return error;}
static int detach(int link)
{int error=-EBUSY;for(unsigned i=0;i<100;++i){error=rc(bpf_link_detach(link));if(error!=-EBUSY&&error!=-EADDRINUSE)return error;usleep(10000);}return error;}
static int load_native(int btf,struct btf *types,const char *name)
{int id=btf__find_by_name_kind(types,name,BTF_KIND_FUNC);check("native_function",id>0,1);int fd=rt_native_program_load(btf,id,name);check("native_program",fd>=0,1);return fd;}
int main(int argc,char **argv)
{
 int verified=1;for(int i=1;i<argc;++i){if(!strcmp(argv[i],"--native"))verified=0;else if(!strcmp(argv[i],"--group"))grouped=1;else return 2;}
 checks=fopen("/output/checks.csv","w");states=fopen("/output/states.csv","w");if(!checks||!states)return 2;
 (void)argv;fprintf(checks,"check,expected,actual,passed\n");fprintf(states,"phase,objects,layout,sum\n");
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);check("affinity",sched_setaffinity(0,sizeof(cpus),&cpus),0);
 create_fd=open("/sys/module/dynamic_epoch_fixture/parameters/create",O_WRONLY);remove_fd=open("/sys/module/dynamic_epoch_fixture/parameters/remove",O_WRONLY);
 check("command_fds",create_fd>=0&&remove_fd>=0,1);
 for(unsigned i=0;i<count;++i)model[i]=(struct expected){.id=i+1,.a=3,.b=7};snapshot("initial",0);
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/dynamic_epoch_fixture",base);check("module_btf",libbpf_get_error(types),0);int btf=module_btf();check("module_fd",btf>=0,1);
 const char *entries[8]={"v_dyn_sum","v_dyn_add","v_dyn_create","v_dyn_remove"};
 char names[8][128];FILE *plan=fopen("/targets.txt","r");
 if(plan){target_count=0;while(target_count<8&&fgets(names[target_count],sizeof(names[0]),plan)){
  names[target_count][strcspn(names[target_count],"\n")]=0;entries[target_count]=names[target_count];++target_count;
 }check("planned_targets",target_count>0&&(feof(plan)||fgetc(plan)==EOF),1);fclose(plan);}
 uint32_t targets[8];int first[8],second[8];
 for(unsigned i=0;i<target_count;++i){char name[128];targets[i]=btf__find_by_name_kind(types,entries[i],BTF_KIND_FUNC);check("target",targets[i]>0,1);snprintf(name,sizeof(name),"%s_v1",entries[i]);first[i]=load_native(btf,types,name);snprintf(name,sizeof(name),"%s_v2",entries[i]);second[i]=load_native(btf,types,name);}
 int callbacks[2];struct rt_component_version *versions[2]={};const char *callback_names[]={"v_dyn_forward","v_dyn_reverse"};
 for(unsigned i=0;i<2;++i){
  if(verified){char path[64];snprintf(path,sizeof(path),"/%s.o",i?"reverse":"forward");check("open_callback",rt_component_version_open(path,&callback_names[i],1,&callback_names[i],1,&versions[i]),0);snprintf(path,sizeof(path),"/output/%s-logs",i?"reverse":"forward");check("load_callback",rt_component_version_load(versions[i],path,"dynamic_epoch_fixture"),0);callbacks[i]=dup(rt_component_version_program(versions[i],0));check("callback_fd",callbacks[i]>=0,1);
   struct bpf_prog_info info={};uint32_t size=sizeof(info);check("callback_info",bpf_prog_get_info_by_fd(callbacks[i],&info,&size),0);check("callback_type",info.type,BPF_PROG_TYPE_TRACING);check("callback_tier",info.tier,BPF_PROG_TIER_VERIFIED);
  }else callbacks[i]=load_native(btf,types,callback_names[i]);
 }
 int link=rt_entry_epoch_link(btf,targets,first,target_count);check("epoch_link",link>=0,1);
 create(5);remove_object(2);create(9);snapshot("before",0);
#ifdef V_CAPTURE
 for(unsigned i=1;i<=6;++i){
  unsigned long commits=value("commits");put("bad_workspace",i);
  check("workspace_alias_refused",update(link,second,first,callbacks[0],callbacks[1]),-EEXIST);
  check("no_workspace_alias_commit",value("commits"),commits);
  char phase[64];snprintf(phase,sizeof(phase),"after-workspace-%u",i);snapshot(phase,0);put("bad_workspace",0);
 }
#endif
 put("bad_count",1);check("count_bound",update(link,second,first,callbacks[0],callbacks[1]),-E2BIG);snapshot("after-count-refusal",0);put("bad_count",0);
 put("fail_after",2);check("partial_failure",update(link,second,first,callbacks[0],callbacks[1]),-ECANCELED);snapshot("after-partial",0);put("fail_after",0);
#ifdef V_SPANS
 for(unsigned i=1;i<=2;++i){
  unsigned long commits=value("commits");put("overlap_population",i);
  check(i==1?"duplicate_object_refused":"overlapping_objects_refused",update(link,second,first,callbacks[0],callbacks[1]),-EEXIST);
  check("no_overlapping_commit",value("commits"),commits);
  snapshot(i==1?"after-duplicate":"after-overlap",0);put("overlap_population",0);
 }
#endif
 if(grouped){
  unsigned long commits=value("commits");
  put("bad_second",1);check("second_count_bound",update(link,second,first,callbacks[0],callbacks[1]),-E2BIG);
  check("prepare_all_before_commit",value("commits"),commits);snapshot("after-second-count",0);put("bad_second",0);
  put("fail_second",2);check("second_partial_failure",update(link,second,first,callbacks[0],callbacks[1]),-ECANCELED);
  snapshot("after-second-partial",0);put("fail_second",0);
#ifdef V_SPANS
  for(unsigned i=1;i<=2;++i){
   unsigned long commits=value("commits");put("overlap_second",i);
   check(i==1?"duplicate_population_refused":"overlapping_populations_refused",update(link,second,first,callbacks[0],callbacks[1]),-EEXIST);
   check("no_cross_population_commit",value("commits"),commits);
   snapshot(i==1?"after-cross-duplicate":"after-cross-overlap",0);put("overlap_second",0);
  }
#endif
 }
 put("hold",1);pid_t child=fork();if(!child){unsigned long result=value("sum");_exit(result==sum()?0:9);}check("old_child",child>0,1);
 for(unsigned i=0;i<1000&&value("ready")!=1;++i)usleep(1000);check("old_frame_ready",value("ready"),1);unsigned long applies=value("applies");
 check("old_frame_refused",rc(rt_entry_epoch_update(link,second,first,target_count,callbacks[0],callbacks[1])),-EADDRINUSE);check("no_frame_migration",value("applies"),applies);
 put("hold",0);int status;check("old_wait",waitpid(child,&status,0),child);check("old_return",status,0);
#ifdef V_LIFETIME
 put("hold",1);child=fork();if(!child){
  int probe=open("/proc/dyn_epoch_remove_probe",O_RDONLY);if(probe<0)_exit(10);
  char byte;errno=0;ssize_t result=read(probe,&byte,1);int error=errno;close(probe);
  _exit(result==-1&&error==ENOENT?0:11);
 }
 check("lifetime_child",child>0,1);
 for(unsigned i=0;i<1000&&value("ready")!=1;++i)usleep(1000);
 check("lifetime_frame_ready",value("ready"),1);applies=value("applies");
 check("lifetime_frame_refused",rc(rt_entry_epoch_update(link,second,first,target_count,callbacks[0],callbacks[1])),-EADDRINUSE);
 check("no_lifetime_frame_migration",value("applies"),applies);
 put("hold",0);check("lifetime_wait",waitpid(child,&status,0),child);check("lifetime_return",status,0);
#endif
 check("forward",update(link,second,first,callbacks[0],callbacks[1]),0);snapshot("forward",1);
 if(grouped){
  put("second",1ULL<<40);second_a[1]=1ULL<<40;unsigned long commits=value("commits");
  check("second_conversion_refused",update(link,first,second,callbacks[1],callbacks[0]),-EINVAL);
  check("convert_all_before_commit",value("commits"),commits);snapshot("after-second-range",1);
  put("second",53);second_a[1]=53;
 }
 create(11);add(3);uint64_t reused=remove_object(5);uint64_t fresh=create(13);remove_object(6);snapshot("new-objects",1);
#ifdef V_SPANS
 unsigned long span_commits=value("commits");put("overlap_population",2);
 check("reverse_overlap_refused",update(link,first,second,callbacks[1],callbacks[0]),-EEXIST);
 check("no_reverse_overlap_commit",value("commits"),span_commits);snapshot("after-reverse-overlap",1);put("overlap_population",0);
 if(grouped){
  put("overlap_second",1);check("reverse_cross_duplicate_refused",update(link,first,second,callbacks[1],callbacks[0]),-EEXIST);
  check("no_reverse_cross_commit",value("commits"),span_commits);snapshot("after-reverse-cross-duplicate",1);put("overlap_second",0);
 }
#endif
 for(unsigned i=0;i<count;++i)if(model[i].id==fresh)check("address_reused",model[i].address,reused);
 model[count-1].b=1ULL<<40;put("last",1ULL<<40);snapshot("before-range-refusal",1);
 check("reverse_range_refused",update(link,first,second,callbacks[1],callbacks[0]),-EINVAL);snapshot("after-range-refusal",1);
 model[count-1].b=7;put("last",7);
#ifdef V_NESTED
 nested_overflow=1;put("nested",1ULL<<40);snapshot("before-nested-range",1);
 check("nested_reverse_range_refused",update(link,first,second,callbacks[1],callbacks[0]),-EINVAL);
 snapshot("after-nested-range",1);nested_overflow=0;put("nested",model[count-1].id*2+1);
#endif
 check("reverse_current",update(link,first,second,callbacks[1],callbacks[0]),0);snapshot("reverse-current",0);
 if(grouped){
  put("second",71);second_a[1]=71;unsigned long undoes=value("second_undoes");
  put("bad_count",1);check("early_prepare_failure",update(link,second,first,callbacks[0],callbacks[1]),-E2BIG);
  check("unvisited_not_restored",value("second_undoes"),undoes);snapshot("after-early-failure",0);put("bad_count",0);
 }
 remove_object(3);create(17);snapshot("old-objects",0);
 check("forward_again",update(link,second,first,callbacks[0],callbacks[1]),0);create(19);remove_object(4);snapshot("before-detach",1);
 check("bpffs",rc(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);check("pin",rc(bpf_obj_pin(link,"/sys/fs/bpf/dynamic-epoch")),0);close(link);link=bpf_obj_get("/sys/fs/bpf/dynamic-epoch");check("reopen",link>=0,1);
 check("detach_inverse",detach(link),0);snapshot("after-detach",0);check("unpin",unlink("/sys/fs/bpf/dynamic-epoch"),0);close(link);
 while(count)remove_object(0);snapshot("empty-old",0);
 link=rt_entry_epoch_link(btf,targets,first,target_count);check("empty_link",link>=0,1);check("empty_forward",update(link,second,first,callbacks[0],callbacks[1]),0);snapshot("empty-new",1);
 create(23);snapshot("after-empty-create",1);
 for(unsigned i=0;i<2;++i){if(versions[i])rt_component_version_close(versions[i]);close(callbacks[i]);}
 close(link);for(unsigned i=0;i<1000&&value("layout")!=0;++i)usleep(10000);snapshot("after-last-close",0);
 if(verified)check("no_native_conversion",value("native_conversions"),0);else check("native_conversion_executed",value("native_conversions")>0,1);
 for(unsigned i=0;i<target_count;++i){close(first[i]);close(second[i]);}close(btf);btf__free(types);btf__free(base);close(create_fd);close(remove_fd);
 fclose(states);fclose(checks);return 0;
}
