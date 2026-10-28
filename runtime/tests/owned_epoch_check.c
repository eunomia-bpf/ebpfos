// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <sys/mount.h>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include "../link/entry_bpf.h"
#ifdef V_EPOCH_BPF_CALLBACKS
#include "../link/component_version.h"
#endif
static FILE *checks,*attempts;static unsigned passed;
static void check(const char *name,long actual,long wanted)
{
 fprintf(checks,"%s,%ld,%ld,%u\n",name,wanted,actual,wanted==actual);fflush(checks);
 if(actual!=wanted){fprintf(stderr,"%s expected %ld got %ld errno %d\n",name,wanted,actual,errno);exit(1);}++passed;
}
static long result(int rc){return rc<0?-errno:rc;}
static unsigned long value(const char *name)
{
 char path[256];if(!strcmp(name,"observe"))snprintf(path,sizeof(path),"/proc/owned_epoch_observe");
 else snprintf(path,sizeof(path),"/sys/module/owned_epoch_fixture/parameters/%s",name);
 FILE *f=fopen(path,"r");unsigned long v=0;if(!f||fscanf(f,"%lu",&v)!=1)exit(3);fclose(f);return v;
}
static void put(const char *name,const char *data)
{
 char path[256];snprintf(path,sizeof(path),"/sys/module/owned_epoch_fixture/parameters/%s",name);
 int fd=open(path,O_WRONLY);check("parameter_open",fd>=0,1);check("parameter_write",write(fd,data,strlen(data)),strlen(data));close(fd);
}
static void snapshot(const char *name,unsigned char bytes[4096])
{
 int fd=open("/proc/owned_epoch_population",O_RDONLY);check("snapshot_open",fd>=0,1);
 unsigned at=0;ssize_t count;while(at<4096&&(count=read(fd,bytes+at,4096-at))>0)at+=count;
 close(fd);check("snapshot_bytes",at,4096);
 char path[128];snprintf(path,sizeof(path),"/output/%s.bin",name);FILE *file=fopen(path,"wb");if(!file)exit(4);
 check("snapshot_write",fwrite(bytes,1,4096,file),4096);fclose(file);
}
static int module_btf(void)
{
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  struct bpf_btf_info info={};char name[128]={};uint32_t size=sizeof(info);info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,"owned_epoch_fixture"))return fd;
  close(fd);
 }
 return -1;
}
static int update(int link,int *programs,int *expected,int migration,int reverse)
{
 int rc=-EBUSY;
 for(unsigned i=0;i<100;++i){
  rc=result(rt_entry_epoch_update(link,programs,expected,2,migration,reverse));
  fprintf(attempts,"update,%u,%d\n",i,rc);fflush(attempts);
  if(rc!=-EBUSY&&rc!=-EADDRINUSE)return rc;
  usleep(10000);
 }
 return rc;
}
static int detach(int link)
{
 int rc=-EBUSY;
 for(unsigned i=0;i<100;++i){
  rc=result(bpf_link_detach(link));fprintf(attempts,"detach,%u,%d\n",i,rc);fflush(attempts);
  if(rc!=-EBUSY&&rc!=-EADDRINUSE)return rc;
  usleep(10000);
 }
 return rc;
}
static struct bpf_link_info info(int fd)
{ struct bpf_link_info i={};uint32_t size=sizeof(i);check("link_info",result(bpf_link_get_info_by_fd(fd,&i,&size)),0);return i; }
static uint32_t program_id(int fd)
{ struct bpf_prog_info i={};uint32_t size=sizeof(i);check("program_info",result(bpf_prog_get_info_by_fd(fd,&i,&size)),0);return i.id; }
int main(int argc,char **argv)
{
 checks=fopen("/output/owned-epoch.csv","w");attempts=fopen("/output/epoch-attempts.csv","w");if(!checks||!attempts)return 2;
 fprintf(checks,"check,expected,actual,passed\n");fprintf(attempts,"operation,attempt,rc\n");
 FILE *observations=fopen("/output/observations.csv","w");if(!observations)return 2;
 unsigned char saved[4096],current[4096];snapshot("initial",saved);
 fprintf(observations,"phase,sum\ninitial,%lu\n",value("observe"));fflush(observations);
 if(argc==2&&!strcmp(argv[1],"--oracle")){
  check("native_initial",value("observe"),2560);put("add","5");check("native_first",value("observe"),3840);
  fprintf(observations,"after_first,%lu\n",value("observe"));snapshot("oracle-first",current);
  put("add","2");check("native_second",value("observe"),4352);
  fprintf(observations,"after_second,%lu\n",value("observe"));snapshot("oracle-second",current);fclose(observations);fclose(checks);fclose(attempts);return 0;
 }
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/owned_epoch_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_btf();check("module_fd",btf>=0,1);
 const char *names[]={"v_epoch_sum_v1","v_epoch_add_v1","v_epoch_sum_v2","v_epoch_add_v2","v_epoch_forward","v_epoch_reverse","v_epoch_bad","v_epoch_unused_version","v_epoch_signed"};int programs[9];
 for(int i=0;i<9;++i){int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("native_function",id>0,1);programs[i]=rt_native_program_load(btf,id,names[i]);check("native_load",programs[i]>=0,1);}
#ifdef V_EPOCH_BPF_CALLBACKS
 struct rt_component_version *callbacks=NULL;
 const char *callback_names[]={"v_epoch_forward","v_epoch_reverse"};
#ifdef V_EPOCH_BPF_CONVERSION
 struct rt_component_version *reverse_callbacks=NULL;
 check("open_BPF_callbacks",rt_component_version_open("/forward.o",callback_names,1,callback_names,1,&callbacks),0);
 check("open_BPF_reverse",rt_component_version_open("/reverse.o",callback_names+1,1,callback_names+1,1,&reverse_callbacks),0);
 check("load_BPF_reverse",rt_component_version_load(reverse_callbacks,"/output/reverse-logs","owned_epoch_fixture"),0);
#else
 check("open_BPF_callbacks",rt_component_version_open("/callbacks.o",callback_names,2,callback_names,2,&callbacks),0);
#endif
 check("load_BPF_callbacks",rt_component_version_load(callbacks,"/output/bpf-logs","owned_epoch_fixture"),0);
 for(int i=0;i<2;++i){
  close(programs[4+i]);
#ifdef V_EPOCH_BPF_CONVERSION
  programs[4+i]=rt_component_version_program(i?reverse_callbacks:callbacks,0);
#else
  programs[4+i]=rt_component_version_program(callbacks,i);
#endif
  /* Own a separate fd just as the native branch does. */
  programs[4+i]=dup(programs[4+i]);check("callback_fd",programs[4+i]>=0,1);
  struct bpf_prog_info state={};uint32_t bytes=sizeof(state);
  check("callback_info",bpf_prog_get_info_by_fd(programs[4+i],&state,&bytes),0);
  check("callback_verified_type",state.type,BPF_PROG_TYPE_TRACING);
  check("callback_verified_tier",state.tier,BPF_PROG_TIER_VERIFIED);
 }
#endif
 uint32_t targets[]={btf__find_by_name_kind(types,"v_epoch_sum",BTF_KIND_FUNC),btf__find_by_name_kind(types,"v_epoch_add",BTF_KIND_FUNC)};
 int first[]={programs[0],programs[1]},second[]={programs[2],programs[3]};
 check("native_sum",value("observe"),2560);
 int plain=rt_entry_link_create(btf,targets,first,2);check("plain_create",plain>=0,1);
 check("plain_epoch_refused",update(plain,second,first,programs[4],programs[5]),-EOPNOTSUPP);check("plain_detach",detach(plain),0);close(plain);
 int link=rt_entry_epoch_link(btf,targets,first,2);check("epoch_create",link>=0,1);
 uint32_t other=btf__find_by_name_kind(types,"v_epoch_unused",BTF_KIND_FUNC);
 check("module_owner",result(rt_entry_link_create(btf,&other,&programs[7],1)),-EBUSY);
 check("mode_flag",info(link).entry.epoch_flags,BPF_F_ENTRY_EPOCH);
 check("missing_inverse",update(link,second,first,programs[4],0),-EINVAL);
 check("ambiguous_direction_refused",update(link,second,first,programs[4],programs[4]),-EINVAL);
 check("bad_callback_ABI",update(link,second,first,programs[6],programs[5]),-EPROTOTYPE);
 check("signed_callback_refused",update(link,second,first,programs[8],programs[5]),-EPROTOTYPE);
 check("stale_expected",update(link,second,second,programs[4],programs[5]),-EPERM);
 check("partial_array",result(rt_entry_epoch_update(link,second,first,1,programs[4],programs[5])),-EINVAL);
 check("not_called",value("applies"),0);
 unsigned long before=value("bytes");put("fail_after","1");
 check("partial_data_failure",update(link,second,first,programs[4],programs[5]),-ECANCELED);
 snapshot("after-cancellation",current);check("all_rollback_bytes",memcmp(saved,current,sizeof(saved)),0);
 check("data_rollback",value("bytes"),before);check("layout_rollback",value("layout"),0);check("entry_rollback",value("observe"),2560);check("undo_called",value("undoes"),1);
 put("fail_after","0");put("hold","1");pid_t child=fork();if(!child){unsigned long observed=value("observe");_exit(observed==2560?0:9);}check("old_child",child>0,1);
 for(int i=0;i<1000&&value("ready")!=1;++i)usleep(1000);
 check("old_frame_ready",value("ready"),1);unsigned long called=value("applies");
 check("old_frame_refused",result(rt_entry_epoch_update(link,second,first,2,programs[4],programs[5])),-EADDRINUSE);
 check("frame_refusal_no_migration",value("applies"),called);check("frame_refusal_data",value("bytes"),before);
 put("hold","0");int status;check("old_wait",waitpid(child,&status,0),child);check("old_return",status,0);
 check("forward",update(link,second,first,programs[4],programs[5]),0);check("new_layout",value("layout"),1);check("new_sum",value("observe"),2560);snapshot("forward",current);
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);
 check("pin",result(bpf_obj_pin(link,"/sys/fs/bpf/owned-epoch")),0);close(link);link=bpf_obj_get("/sys/fs/bpf/owned-epoch");check("reopen",link>=0,1);
 struct bpf_link_info state=info(link);check("migration_id",state.entry.migration_prog_id,program_id(programs[4]));check("reverse_id",state.entry.reverse_prog_id,program_id(programs[5]));
 check("bpftool_links",system("/bpftool -j link show > /output/epoch-links.json 2>/output/link.err"),0);check("bpftool_programs",system("/bpftool -j prog show > /output/epoch-programs.json 2>/output/prog.err"),0);
 put("add","5");check("new_mutation",value("observe"),3840);
 fprintf(observations,"after_first,%lu\n",value("observe"));fflush(observations);snapshot("new-mutated",current);
 check("second_forward_refused",result(rt_entry_epoch_update(link,second,second,2,programs[4],programs[5])),-EBUSY);
 check("reverse_update",update(link,first,second,programs[5],programs[4]),0);check("reverse_layout",value("layout"),0);check("reverse_current_values",value("observe"),3840);check("inverse_cleared",info(link).entry.reverse_prog_id,0);snapshot("reverse-current",current);
 check("forward_again",update(link,second,first,programs[4],programs[5]),0);
 put("overflow","1");snapshot("before-range-refusal",saved);before=value("bytes");state=info(link);
 check("reverse_range_refused",detach(link),-EINVAL);snapshot("after-range-refusal",current);check("all_refusal_bytes",memcmp(saved,current,sizeof(saved)),0);check("reverse_refusal_data",value("bytes"),before);check("reverse_refusal_layout",value("layout"),1);check("reverse_refusal_revision",info(link).entry.revision,state.entry.revision);
 put("repair","1");check("detach_inverse",detach(link),0);check("detach_layout",value("layout"),0);check("detach_current_values",value("observe"),3840);snapshot("detach-current",current);check("detached",info(link).entry.detached,1);check("unpin",result(unlink("/sys/fs/bpf/owned-epoch")),0);close(link);
 link=rt_entry_epoch_link(btf,targets,first,2);check("last_close_create",link>=0,1);check("last_close_forward",update(link,second,first,programs[4],programs[5]),0);put("add","2");check("last_close_new_values",value("observe"),4352);
 fprintf(observations,"after_second,%lu\n",value("observe"));fclose(observations);
 uint32_t migration_id=program_id(programs[4]);close(link);
 for(int i=0;i<1000&&value("layout")!=0;++i)usleep(10000);
 check("last_close_layout",value("layout"),0);check("last_close_current_values",value("observe"),4352);snapshot("last-close-current",current);
 check("migration_apply_count",value("applies"),8);check("migration_undo_count",value("undoes"),2);
 FILE *stats=fopen("/output/epoch-stats.csv","w");if(!stats)return 5;
 fprintf(stats,"objects,stride,apply_calls,undo_calls,successful_joint_transitions,layout,final_sum\n256,16,%lu,%lu,6,%lu,%lu\n",value("applies"),value("undoes"),value("layout"),value("observe"));fclose(stats);
#ifdef V_EPOCH_BPF_CALLBACKS
 /* The two roots share one plain scalar counter map. The value distinguishes actual
  * JIT callback execution from selecting the native conversion entry by error. */
#ifdef V_EPOCH_BPF_CONVERSION
 for(unsigned int direction=0;direction<2;++direction){
#endif
 int counter_program=programs[4];
#ifdef V_EPOCH_BPF_CONVERSION
 counter_program=programs[4+direction];
#endif
 struct bpf_prog_info callback_info={};uint32_t info_bytes=sizeof(callback_info);
 check("callback_maps_info",bpf_prog_get_info_by_fd(counter_program,&callback_info,&info_bytes),0);
 check("callback_map_count",callback_info.nr_map_ids,1);
 uint32_t map_id=0;memset(&callback_info,0,sizeof(callback_info));callback_info.nr_map_ids=1;callback_info.map_ids=(uintptr_t)&map_id;info_bytes=sizeof(callback_info);
 check("callback_map_id",bpf_prog_get_info_by_fd(counter_program,&callback_info,&info_bytes),0);
 int map=bpf_map_get_fd_by_id(map_id);check("callback_map_fd",map>=0,1);
#ifdef V_EPOCH_BPF_CONVERSION
 struct bpf_map_info storage={};uint32_t storage_bytes=sizeof(storage);
 check("workspace_map_info",bpf_map_get_info_by_fd(map,&storage,&storage_bytes),0);
 void *contents=calloc(1,storage.value_size);check("workspace_buffer",contents!=NULL,1);
 uint32_t key=0;check("callback_counts",bpf_map_lookup_elem(map,&key,contents),0);
 check("verified_JIT_calls",*(uint64_t *)contents,5);free(contents);close(map);
 }
 check("no_native_conversion",value("native_conversions"),0);
 rt_component_version_close(reverse_callbacks);
#else
 uint32_t key=0;uint64_t calls=0;check("callback_counts",bpf_map_lookup_elem(map,&key,&calls),0);
 check("verified_JIT_calls",calls,505);close(map);
#endif
 rt_component_version_close(callbacks);
#endif
 for(int i=0;i<9;++i)close(programs[i]);
 close(btf);btf__free(types);btf__free(base);
 int gone=0;for(int i=0;i<1000;++i){int fd=bpf_prog_get_fd_by_id(migration_id);if(fd<0&&errno==ENOENT){gone=1;break;}if(fd>=0)close(fd);usleep(10000);}check("migration_program_retired",gone,1);
 fprintf(stderr,"owned-epoch-passed,%u\n",passed);fclose(checks);fclose(attempts);return 0;
}
