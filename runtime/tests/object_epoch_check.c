// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include "../link/entry_bpf.h"
#include "../link/component_version.h"
static FILE *checks;
static void check(const char *name,long got,long wanted)
{fprintf(checks,"%s,%ld,%ld,%u\n",name,wanted,got,got==wanted);fflush(checks);if(got!=wanted){fprintf(stderr,"%s: %ld != %ld errno %d\n",name,got,wanted,errno);exit(1);}}
static int command(const char *name,unsigned int slot,unsigned long long a,unsigned long long b)
{
 char text[128];int n=snprintf(text,sizeof(text),"%s %u %llu %llu",name,slot,a,b);
 int fd=open("/proc/object_epoch_control",O_WRONLY);check("control_open",fd>=0,1);
 int result=write(fd,text,n),error=errno;close(fd);return result<0?-error:0;
}
static void put(const char *name,unsigned long value)
{
 char path[256],text[32];snprintf(path,sizeof(path),"/sys/module/object_epoch_fixture/parameters/%s",name);
 int fd=open(path,O_WRONLY),n=snprintf(text,sizeof(text),"%lu",value);check("parameter_open",fd>=0,1);check("parameter_write",write(fd,text,n),n);close(fd);
}
static unsigned long parameter(const char *name)
{
 char path[256];snprintf(path,sizeof(path),"/sys/module/object_epoch_fixture/parameters/%s",name);FILE *f=fopen(path,"r");unsigned long v=0;
 check("parameter_read",f&&fscanf(f,"%lu",&v)==1,1);fclose(f);return v;
}
static void snapshot(const char *name)
{
 unsigned char bytes[64*40+1];int fd=open("/proc/object_epoch_values",O_RDONLY);check("values_open",fd>=0,1);
 ssize_t n=read(fd,bytes,sizeof(bytes));check("values_size",n>=0&&n<=64*40&&n%40==0,1);close(fd);
 char path[256];snprintf(path,sizeof(path),"/output/%s.bin",name);FILE *f=fopen(path,"wb");check("snapshot_open",f!=NULL,1);check("snapshot_write",fwrite(bytes,1,n,f),n);fclose(f);
}
static int module_fd(void)
{
 uint32_t id=0;while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  char name[128]={};struct bpf_btf_info info={.name=(uintptr_t)name,.name_len=sizeof(name)};uint32_t size=sizeof(info);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"object_epoch_fixture"))return fd;close(fd);
 }return -1;
}
int main(int argc,char **argv)
{
 int oracle=argc==2&&!strcmp(argv[1],"--oracle"),verified=!(argc==2&&!strcmp(argv[1],"--native"));
 checks=fopen("/output/checks.csv","w");if(!checks)return 2;fprintf(checks,"check,expected,actual,passed\n");
 for(unsigned int i=0;i<64;++i)check("create_old",command("create",i,1,10+i),0);
 snapshot("initial");
 if(oracle){for(unsigned int i=0;i<64;++i)check("ordinary_old",command("old",i,5,0),0);snapshot("final");goto cleanup;}
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/object_epoch_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_fd();check("module_fd",btf>=0,1);uint32_t targets[2];int programs[2];struct rt_component_version *versions[2]={};
 const char *names[]={"v_object_forward","v_object_reverse"};
 for(unsigned int i=0;i<2;++i){
  targets[i]=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("target_type",targets[i]>0,1);
  char path[128];
  if(verified){
   snprintf(path,sizeof(path),"/%s.o",i?"reverse":"forward");check("callback_open",rt_component_version_open(path,&names[i],1,&names[i],1,&versions[i]),0);
   snprintf(path,sizeof(path),"/output/%s-logs",i?"reverse":"forward");check("callback_load",rt_component_version_load(versions[i],path,"object_epoch_fixture"),0);
   programs[i]=dup(rt_component_version_program(versions[i],0));check("callback_fd",programs[i]>=0,1);
   struct bpf_prog_info info={};uint32_t bytes=sizeof(info);check("callback_info",bpf_prog_get_info_by_fd(programs[i],&info,&bytes),0);
   check("callback_type",info.type,BPF_PROG_TYPE_TRACING);check("callback_tier",info.tier,BPF_PROG_TIER_VERIFIED);
  }else{
   snprintf(path,sizeof(path),"%s_native",names[i]);int id=btf__find_by_name_kind(types,path,BTF_KIND_FUNC);check("native_type",id>0,1);
   programs[i]=rt_native_program_load(btf,id,path);check("native_load",programs[i]>=0,1);
  }
 }
 int link=rt_entry_link_create(btf,targets,programs,2);check("conversion_link",link>=0,1);
 check("first_one",command("first",0,2,0),0);snapshot("one-new");
 unsigned long before=parameter("prepares");check("one_object_prepare",before,1);
 check("repeat_first",command("first",0,2,0),0);check("repeat_no_conversion",parameter("prepares"),before);
 check("ordinary_new",command("new",0,5,0),0);snapshot("cached-new");
 snapshot("before-early");before=parameter("prepares");put("fail_prepare",1);
 check("early_prepare_refused",command("first",2,2,0),-EFAULT);
 check("early_no_prepare",parameter("prepares"),before);snapshot("after-early");put("fail_prepare",0);
 check("hold_old_frame",command("hold",1,5,0),0);snapshot("before-held");before=parameter("prepares");
 check("active_refused",command("first",1,2,0),-EBUSY);check("active_free_refused",command("free",1,0,0),-EBUSY);
 check("active_no_prepare",parameter("prepares"),before);snapshot("after-held-refusal");
 check("release_old_frame",command("release",0,0,0),0);snapshot("released");
 check("invalid_old",command("invalid_old",2,0,0),0);snapshot("unknown-old");
 check("unknown_refused",command("first",2,2,0),-EINVAL);snapshot("after-unknown");
 check("repair_old",command("repair_old",2,0,0),0);snapshot("before-partial");put("fail_commit",1);
 check("partial_commit_refused",command("first",2,2,0),-ECANCELED);snapshot("after-partial");put("fail_commit",0);
 check("wide_current",command("count_new",0,1ULL<<40,0),0);snapshot("wide-current");
 check("current_inverse_refused",command("first",0,1,0),-EINVAL);snapshot("after-wide-refusal");
 check("repair_count",command("count_new",0,15,0),0);check("return_current",command("first",0,1,0),0);snapshot("returned-current");
 check("free_old_lifetime",command("free",3,0,0),0);check("create_new_lifetime",command("create",3,2,13),0);before=parameter("prepares");
 check("new_lifetime_first",command("first",3,2,0),0);check("new_lifetime_no_conversion",parameter("prepares"),before);snapshot("new-life");
 check("ordinary_new_lifetime",command("new",3,5,0),0);
 for(unsigned int i=2;i<64;++i)if(i!=3){check("first_remaining",command("first",i,2,0),0);check("ordinary_remaining",command("new",i,5,0),0);}
 snapshot("mixed-before-return");
 for(unsigned int i=0;i<64;++i)check("return_all_current",command("first",i,1,0),0);
 snapshot("final");
 if(verified)check("no_native_conversion",parameter("conversions"),0);else check("native_conversion_executed",parameter("conversions")>0,1);
 int detached=-1;for(unsigned int attempt=0;attempt<100;++attempt){detached=bpf_link_detach(link);if(!detached|| (errno!=EBUSY&&errno!=EADDRINUSE))break;usleep(10000);}
 check("detach_conversion_link",detached,0);close(link);
 for(unsigned int i=0;i<2;++i){close(programs[i]);rt_component_version_close(versions[i]);}
 close(btf);btf__free(types);btf__free(base);
 cleanup:for(unsigned int i=0;i<64;++i)check("free",command("free",i,0,0),0);snapshot("empty");
 fclose(checks);return 0;
}
