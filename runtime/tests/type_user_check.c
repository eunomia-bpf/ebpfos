// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/mount.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include "../link/component_version.h"
#include "../link/entry_bpf.h"
static FILE *checks,*states;
static void check(const char *name,long actual,long expected)
{fprintf(checks,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(checks);if(actual!=expected){fprintf(stderr,"%s: %ld != %ld errno=%d\n",name,actual,expected,errno);exit(1);}}
static unsigned long parameter(const char *name)
{char path[256];snprintf(path,sizeof(path),"/sys/module/type_user_fixture/parameters/%s",name);FILE *file=fopen(path,"r");unsigned long value=0;check("parameter_read",file&&fscanf(file,"%lu",&value)==1,1);fclose(file);return value;}
static void put(const char *name,unsigned long value)
{char path[256];snprintf(path,sizeof(path),"/sys/module/type_user_fixture/parameters/%s",name);FILE *file=fopen(path,"w");check("parameter_open",file!=NULL,1);check("parameter_write",fprintf(file,"%lu",value)>0,1);check("parameter_close",fclose(file),0);}
static void state(const char *name,unsigned long a,int wide)
{
 FILE *file=fopen("/proc/users_state","r");unsigned long sum=0,offset=0;check("state_open",file!=NULL,1);
 check("state_read",fscanf(file,"%lu %lu",&sum,&offset),2);fclose(file);
 check("sum",sum,4*(a+7));check("folded_offset",offset,wide?8:4);check("layout",parameter("layout"),wide);
 unsigned char values[64],expected[64]={};int fd=open("/proc/users_values",O_RDONLY);check("values_open",fd>=0,1);
 check("values_read",read(fd,values,64),64);close(fd);
 for(unsigned i=0;i<4;++i)if(wide){uint64_t fields[]={a,7};memcpy(expected+i*16,fields,16);}else{uint32_t fields[]={a,7};memcpy(expected+i*16,fields,8);}
 check("all_values",memcmp(values,expected,64),0);
 char path[256];snprintf(path,sizeof(path),"/output/%s.bin",name);file=fopen(path,"wb");check("snapshot_open",file!=NULL,1);check("snapshot_write",fwrite(values,1,64,file),64);fclose(file);
 fprintf(states,"%s,%lu,%u,%lu\n",name,a,wide,offset);fflush(states);
}
static struct rt_component_version *load(const char *name,const char *path)
{
 struct rt_component_version *version;
#ifdef V_PRIVATE_USERS
 const char *members[]={name,"layout_sum"};size_t count=!strcmp(name,"rt_users_read")||!strcmp(name,"rt_users_add")?2:1;
 check("component_open",rt_component_version_open(path,members,count,&name,1,&version),0);
 check("private_member_count",rt_component_version_count(version),count);
 if(count==2){check("private_member_native",rt_component_version_member_kind(version,0),3);check("private_member_internal",rt_component_version_member_entry(version,0),0);}
#else
 check("component_open",rt_component_version_open(path,&name,1,&name,1,&version),0);
#endif
 check("component_load",rt_component_version_load(version,NULL,"type_user_fixture"),0);return version;
}
static int update(int link,struct rt_component_version **next,struct rt_component_version **old,int forward,int reverse)
{int error=-EBUSY;for(unsigned i=0;i<100;++i){error=rt_component_versions_update_epoch(next,3,link,old,3,forward,reverse);if(error!=-EBUSY&&error!=-EADDRINUSE)return error;usleep(10000);}return error;}
int main(int argc,char **argv)
{
 int verified=argc==1;(void)argv;checks=fopen("/output/checks.csv","w");states=fopen("/output/states.csv","w");if(!checks||!states)return 2;
 fprintf(checks,"check,expected,actual,passed\n");fprintf(states,"phase,a,layout,offset\n");
 const char *names[]={"rt_users_read","rt_users_offset","rt_users_add"};struct rt_component_version *first[3],*second[3];
 for(unsigned i=0;i<3;++i){char path[256];snprintf(path,sizeof(path),"/%s-v1.o",names[i]);first[i]=load(names[i],path);snprintf(path,sizeof(path),"/%s-v2.o",names[i]);second[i]=load(names[i],path);}
 struct rt_component_version *wrong=load("rt_users_unrelated","/wrong.o"),*callbacks[2];int fd[2];
 for(unsigned i=0;i<2;++i){const char *name=i?"v_users_reverse":"v_users_forward";char path[64];snprintf(path,sizeof(path),"/%s-%s.o",i?"reverse":"forward",verified?"verified":"native");callbacks[i]=load(name,path);fd[i]=rt_component_version_program(callbacks[i],0);
  struct bpf_prog_info info={};uint32_t bytes=sizeof(info);check("callback_info",bpf_prog_get_info_by_fd(fd[i],&info,&bytes),0);check("callback_type",info.type,verified?BPF_PROG_TYPE_TRACING:BPF_PROG_TYPE_NATIVE);
  if(verified)check("callback_tier",info.tier,BPF_PROG_TIER_VERIFIED);
 }
 state("initial",3,0);
 struct rt_component_version *duplicate[]={first[0],first[0],first[1]};check("duplicate_target",rt_component_versions_link_epoch(duplicate,3,"type_user_fixture"),-EEXIST);
 int link=rt_component_versions_link_epoch(first,3,"type_user_fixture");check("epoch_link",link>=0,1);
 struct rt_component_version *shuffled[]={second[2],second[0],second[1]};
 check("missing_component",rt_component_versions_update_epoch(shuffled,2,link,first,3,fd[0],fd[1]),-EINVAL);
 struct rt_component_version *substitution[]={second[0],second[2],wrong};unsigned long applies=parameter("applies");
 check("same_count_wrong_target",rt_component_versions_update_epoch(substitution,3,link,first,3,fd[0],fd[1]),-EXDEV);
 check("no_wrong_migration",parameter("applies"),applies);state("after-refusal",3,0);
 put("fail_after",2);check("partial_failure",update(link,shuffled,first,fd[0],fd[1]),-ECANCELED);state("after-partial",3,0);put("fail_after",0);
 put("hold",1);pid_t child=fork();if(!child){FILE *file=fopen("/proc/users_state","r");unsigned long a,b;int ok=file&&fscanf(file,"%lu %lu",&a,&b)==2;_exit(ok?0:1);}
 check("old_child",child>0,1);for(unsigned i=0;i<1000&&parameter("ready")!=1;++i)usleep(1000);check("old_frame_ready",parameter("ready"),1);
 check("old_frame_refused",rt_component_versions_update_epoch(shuffled,3,link,first,3,fd[0],fd[1]),-EADDRINUSE);
 put("hold",0);int status;check("old_wait",waitpid(child,&status,0),child);check("old_return",status,0);
 check("forward",update(link,shuffled,first,fd[0],fd[1]),0);state("forward",3,1);put("add",5);state("new-current",8,1);
 check("reverse",update(link,first,shuffled,fd[1],fd[0]),0);state("reverse-current",8,0);
 check("forward_again",update(link,shuffled,first,fd[0],fd[1]),0);put("add",2);state("before-detach",10,1);
 check("bpffs",mount("bpf","/sys/fs/bpf","bpf",0,NULL),0);check("pin",rt_component_link_pin(link,"/sys/fs/bpf/users"),0);close(link);link=rt_component_link_open("/sys/fs/bpf/users");check("reopen",link>=0,1);
 check("detach",rt_component_link_detach(link),0);state("after-detach",10,0);check("unpin",unlink("/sys/fs/bpf/users"),0);close(link);
 for(unsigned i=0;i<100;++i){link=rt_component_versions_link_epoch(first,3,"type_user_fixture");if(link>=0||link!=-EBUSY)break;usleep(10000);}check("last_link",link>=0,1);
 check("last_forward",update(link,shuffled,first,fd[0],fd[1]),0);
 for(unsigned i=0;i<3;++i){rt_component_version_close(first[i]);rt_component_version_close(second[i]);}
 for(unsigned i=0;i<2;++i)rt_component_version_close(callbacks[i]);rt_component_version_close(wrong);close(link);
 for(unsigned i=0;i<1000&&parameter("layout")!=0;++i)usleep(10000);state("after-last-close",10,0);
 check(verified?"no_native_conversion":"native_conversion_executed",verified?parameter("native_conversions"):parameter("native_conversions")>0,verified?0:1);
 fclose(checks);fclose(states);return 0;
}
