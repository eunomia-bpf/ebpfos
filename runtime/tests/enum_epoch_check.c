// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <unistd.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include "../link/entry_bpf.h"
#include "../link/component_version.h"
#include "enum_epoch_types.h"
#ifdef RT_ENUM_UNCHANGED_HOLDER
#define ENTRY_COUNT 3
#else
#define ENTRY_COUNT 2
#endif
static FILE *checks;
static void check(const char *name,long value,long wanted)
{fprintf(checks,"%s,%ld,%ld,%u\n",name,wanted,value,value==wanted);fflush(checks);
 if(value!=wanted){fprintf(stderr,"%s: %ld != %ld errno %d\n",name,value,wanted,errno);exit(1);}}
static long rc(int value){return value<0?-errno:value;}
static unsigned long parameter(const char *name)
{
 char path[256];snprintf(path,sizeof(path),"/sys/module/enum_epoch_fixture/parameters/%s",name);
 FILE *file=fopen(path,"r");unsigned long value=0;check("parameter_read",file&&fscanf(file,"%lu",&value)==1,1);fclose(file);return value;
}
static void put(const char *name,unsigned long value)
{
 char path[256],text[32];snprintf(path,sizeof(path),"/sys/module/enum_epoch_fixture/parameters/%s",name);
 int file=open(path,O_WRONLY),bytes=snprintf(text,sizeof(text),"%lu",value);check("parameter_open",file>=0,1);
 check("parameter_write",write(file,text,bytes),bytes);close(file);
}
static void raw(const char *name,unsigned char bytes[96])
{
 int file=open("/proc/enum_epoch_values",O_RDONLY);check("population_open",file>=0,1);
 check("population_bytes",read(file,bytes,96),96);close(file);
 char path[256];snprintf(path,sizeof(path),"/output/%s.bin",name);FILE *out=fopen(path,"wb");check("snapshot_file",out!=NULL,1);
 check("snapshot_bytes",fwrite(bytes,1,96,out),96);fclose(out);
}
static void snapshot(const char *name,int wide,unsigned int steps,unsigned int total)
{
 unsigned char bytes[96];raw(name,bytes);unsigned long expected=0;
 static const int64_t old[]={V_OLD_IDLE,V_OLD_READY,V_OLD_BUSY},next[]={V_NEW_IDLE,V_NEW_READY,V_NEW_BUSY};
 for(unsigned int i=0;i<6;++i){
  unsigned int phase=(i+steps)%3;unsigned long count=10+i+total;int64_t status;uint64_t observed;
  if(wide){struct v_enum_new value;memcpy(&value,bytes+i*16,16);status=value.status;observed=value.count;}
  else {struct v_enum_old value;memcpy(&value,bytes+i*16,16);status=value.status;observed=value.count;check("old_spare",value.spare,0);}
  check("enum_bits",status,wide?next[phase]:old[phase]);check("current_count",observed,count);expected+=count*10+phase;
 }
 FILE *file=fopen("/proc/enum_epoch_observe","r");unsigned long value=0;check("observe_read",file&&fscanf(file,"%lu",&value)==1,1);fclose(file);
 check("source_semantics",value,expected);check("layout",parameter("layout"),wide);
}
static int module_fd(void)
{
 uint32_t id=0;while(!bpf_btf_get_next_id(id,&id)){
  int file=bpf_btf_get_fd_by_id(id);if(file<0)continue;
  char name[128]={};struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};uint32_t size=sizeof(info);
  if(!bpf_btf_get_info_by_fd(file,&info,&size)&&!strcmp(name,"enum_epoch_fixture"))return file;close(file);
 }return -1;
}
static int native(int btf,struct btf *types,const char *name)
{int id=btf__find_by_name_kind(types,name,BTF_KIND_FUNC);check("native_type",id>0,1);
 int file=rt_native_program_load(btf,id,name);check("native_load",file>=0,1);return file;}
static int update(int link,int *next,int *old,int conversion,int inverse)
{
 int value=-EBUSY;for(unsigned int i=0;i<100;++i){value=rc(rt_entry_epoch_update(link,next,old,ENTRY_COUNT,conversion,inverse));
  if(value!=-EBUSY&&value!=-EADDRINUSE)return value;usleep(10000);
 }return value;
}
static int detach(int link)
{int value=-EBUSY;for(unsigned int i=0;i<100;++i){value=rc(bpf_link_detach(link));if(value!=-EBUSY&&value!=-EADDRINUSE)return value;usleep(10000);}return value;}
static uint64_t revision(int link)
{struct bpf_link_info info={};uint32_t bytes=sizeof(info);check("link_info",bpf_link_get_info_by_fd(link,&info,&bytes),0);return info.entry.revision;}
int main(int argc,char **argv)
{
 int oracle=argc==2&&!strcmp(argv[1],"--oracle"),verified=!(argc==2&&!strcmp(argv[1],"--native"));
 checks=fopen("/output/checks.csv","w");if(!checks)return 2;fprintf(checks,"check,expected,actual,passed\n");
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);check("affinity",sched_setaffinity(0,sizeof(cpus),&cpus),0);
 snapshot("initial",0,0,0);
 if(oracle){put("step",5);snapshot("mutated",0,1,5);put("step",2);snapshot("final",0,2,7);fclose(checks);return 0;}
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/enum_epoch_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_fd();check("module_fd",btf>=0,1);uint32_t targets[ENTRY_COUNT];int first[ENTRY_COUNT],second[ENTRY_COUNT],callbacks[2];
 const char *entries[]={"v_enum_read","v_enum_step",
#ifdef RT_ENUM_UNCHANGED_HOLDER
 "v_enum_hold",
#endif
 },*names[]={"v_enum_forward","v_enum_reverse"};
 struct rt_component_version *versions[2]={};
 for(unsigned int i=0;i<ENTRY_COUNT;++i){
  targets[i]=btf__find_by_name_kind(types,entries[i],BTF_KIND_FUNC);check("target",targets[i]>0,1);
  char name[128];snprintf(name,sizeof(name),"%s_v1",entries[i]);first[i]=native(btf,types,name);
  snprintf(name,sizeof(name),"%s_v2",entries[i]);second[i]=native(btf,types,name);
  if(i>=2)continue;
  if(verified){
   char path[128];snprintf(path,sizeof(path),"/%s.o",i?"reverse":"forward");
   check("open_callback",rt_component_version_open(path,&names[i],1,&names[i],1,&versions[i]),0);
   snprintf(path,sizeof(path),"/output/%s-logs",i?"reverse":"forward");
   check("load_callback",rt_component_version_load(versions[i],path,"enum_epoch_fixture"),0);
   callbacks[i]=dup(rt_component_version_program(versions[i],0));check("callback_fd",callbacks[i]>=0,1);
   struct bpf_prog_info info={};uint32_t bytes=sizeof(info);check("callback_info",bpf_prog_get_info_by_fd(callbacks[i],&info,&bytes),0);
   check("callback_type",info.type,BPF_PROG_TYPE_TRACING);check("callback_tier",info.tier,BPF_PROG_TIER_VERIFIED);
  }else callbacks[i]=native(btf,types,names[i]);
 }
 int link=rt_entry_epoch_link(btf,targets,first,ENTRY_COUNT);check("create_epoch",link>=0,1);
 unsigned char before[96],after[96];
 put("invalid",1);raw("invalid-old",before);uint64_t rev=revision(link);
 check("unknown_old_refused",update(link,second,first,callbacks[0],callbacks[1]),-EINVAL);
 raw("after-invalid-old",after);check("unknown_old_unchanged",memcmp(before,after,96),0);check("unknown_old_revision",revision(link),rev);
 put("repair",2);snapshot("repaired-old",0,0,0);raw("before-partial",before);
 put("fail_after",3);check("partial_commit_refused",update(link,second,first,callbacks[0],callbacks[1]),-ECANCELED);
 raw("after-partial",after);check("partial_commit_rollback",memcmp(before,after,96),0);snapshot("rolled-back",0,0,0);put("fail_after",0);
 check("forward",update(link,second,first,callbacks[0],callbacks[1]),0);snapshot("forward",1,0,0);
 put("step",5);snapshot("mutated",1,1,5);
 check("reverse_current",update(link,first,second,callbacks[1],callbacks[0]),0);snapshot("returned-current",0,1,5);
 check("forward_again",update(link,second,first,callbacks[0],callbacks[1]),0);put("step",2);snapshot("second-mutation",1,2,7);
 put("invalid",1);raw("invalid-new",before);rev=revision(link);
 check("unknown_new_refused",detach(link),-EINVAL);raw("after-invalid-new",after);
 check("unknown_new_unchanged",memcmp(before,after,96),0);check("unknown_new_revision",revision(link),rev);
 put("repair",1);check("detach_current",detach(link),0);snapshot("final",0,2,7);
 if(verified)check("no_native_conversion",parameter("conversions"),0);
 else check("native_conversion_executed",parameter("conversions")>0,1);
 close(link);for(unsigned int i=0;i<ENTRY_COUNT;++i){close(first[i]);close(second[i]);if(i<2){close(callbacks[i]);rt_component_version_close(versions[i]);}}
 close(btf);btf__free(types);btf__free(base);fclose(checks);return 0;
}
