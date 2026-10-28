// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/btf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/mount.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdint.h>
#include "../link/entry_bpf.h"
static FILE *table, *bytes_table;
static char original[40];
static unsigned int assertions;
static void check(const char *name,long actual,long expected)
{
 fprintf(table,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(table);
 if(actual!=expected){fprintf(stderr,"%s: expected %ld got %ld errno %d\n",name,expected,actual,errno);exit(1);}
 ++assertions;
}
static long result(int rc) { return rc<0?-errno:rc; }
static int module_btf(void)
{
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  struct bpf_btf_info info={};char name[128];uint32_t len=sizeof(info);int fd=bpf_btf_get_fd_by_id(id);
  if(fd<0)continue;info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&len)&&!strcmp(name,"call_site_fixture"))return fd;
  close(fd);
 }
 return -1;
}
static unsigned long parameter(const char *name)
{
 char path[128],text[64]={};snprintf(path,sizeof(path),"/sys/module/call_site_fixture/parameters/%s",name);
 int fd=open(path,O_RDONLY);if(fd<0)return -1;int count=read(fd,text,sizeof(text)-1);close(fd);return count>0?strtoul(text,NULL,10):-1;
}
static void entry_bytes(const char *phase)
{
 char text[40]={};int fd=open("/sys/module/call_site_fixture/parameters/bytes",O_RDONLY);
 check("entry_bytes_open",fd>=0,1);int count=read(fd,text,sizeof(text)-1);close(fd);
 check("entry_bytes_read",count,33);text[32]=0;
 if(!original[0])strcpy(original,text);
 check(phase,strcmp(text,original),0);fprintf(bytes_table,"%s,%s\n",phase,text);fflush(bytes_table);
}
static void put(const char *name,const char *value)
{
 char path[128];snprintf(path,sizeof(path),"/sys/module/call_site_fixture/parameters/%s",name);
 int fd=open(path,O_WRONLY);check("parameter_open",fd>=0,1);check("parameter_write",write(fd,value,strlen(value)),strlen(value));close(fd);
}
static void probe(long a,long b)
{
 char text[128]={};long x,y,z,w;int fd=open("/proc/call_site_probe",O_RDONLY);
 check("probe_open",fd>=0,1);check("probe_read",read(fd,text,sizeof(text))>0,1);close(fd);
 check("probe_parse",sscanf(text,"%ld,%ld,%ld,%ld",&x,&y,&z,&w),4);
 check("caller_one",x,a+10);check("caller_two",y,a+30);check("tail_caller",z,a+20);check("entry_b",w,b);
}
static int detach(int link) { union bpf_attr a={};a.link_detach.link_fd=link;return syscall(__NR_bpf,BPF_LINK_DETACH,&a,sizeof(a)); }
static pid_t held(const char *phase,long a,long b)
{
 put("hold","1");pid_t child=fork();if(child)check("fork",child>=0,1);
 if(!child){
  int fd=open("/proc/call_site_probe",O_RDONLY);char text[128]={};long x=0,y=0,z=0,w=0;
  int count=read(fd,text,sizeof(text)-1);close(fd);
  int okay=count>0&&sscanf(text,"%ld,%ld,%ld,%ld",&x,&y,&z,&w)==4&&x==a+10&&y==a+30&&z==a+20&&w==b;
  fd=open("/output/held-frames.csv",O_WRONLY|O_APPEND);if(fd>=0){dprintf(fd,"%s,%ld,%ld,%ld,%ld,%d\n",phase,x,y,z,w,okay);close(fd);}
  _exit(okay?0:2);
 }
 for(int i=0;i<200&&parameter("ready")!=1;++i)usleep(10000);
 check("caller_ready",parameter("ready"),1);return child;
}
static void release(pid_t child)
{
 int status;put("hold","0");check("waitpid",waitpid(child,&status,0),child);check("caller_return",status,0);
}
static struct bpf_link_info info(int link)
{
 struct bpf_link_info out={};uint32_t len=sizeof(out);check("link_info",result(bpf_link_get_info_by_fd(link,&out,&len)),0);return out;
}
int main(int argc,char **argv)
{
 table=fopen("/output/call-sites.csv","w");if(!table)return 2;fprintf(table,"check,expected,actual,passed\n");
 FILE *frames=fopen("/output/held-frames.csv","w");if(!frames)return 2;fprintf(frames,"phase,one,two,tail,b,passed\n");fclose(frames);
 bytes_table=fopen("/output/entry-bytes.csv","w");if(!bytes_table)return 2;fprintf(bytes_table,"phase,bytes\n");
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL),*types=btf__parse_split("/sys/kernel/btf/call_site_fixture",base);
 check("base_btf",libbpf_get_error(base),0);check("module_btf",libbpf_get_error(types),0);int btf=module_btf();check("module_fd",btf>=0,1);
 uint32_t targets[]={btf__find_by_name_kind(types,"site_target_a",BTF_KIND_FUNC),btf__find_by_name_kind(types,"site_target_b",BTF_KIND_FUNC)};
 const char *names[]={"site_version_a1","site_version_b1","site_version_a2","site_version_b2","site_bad","site_instrumented"};int programs[6];
 for(int i=0;i<6;++i){int type=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("version_btf",type>0,1);programs[i]=rt_native_program_load(btf,type,names[i]+5);check("native_load",programs[i]>=0,1);}
 int first[]={programs[0],programs[1]},second[]={programs[2],programs[3]},bad[]={programs[2],programs[4]},instrumented[]={programs[5],programs[1]};
 entry_bytes("initial");probe(8,11);
 if(argc==2&&!strcmp(argv[1],"--baseline")){
  check("baseline_no_site",result(rt_entry_link_create(btf,targets,first,2)),-ENOENT);probe(8,11);
  int original_link=rt_entry_link_create(btf,targets+1,first+1,1);
  check("baseline_reserved_create",original_link>=0,1);probe(8,211);
  check("baseline_reserved_detach",result(detach(original_link)),0);close(original_link);probe(8,11);
  for(int i=0;i<6;++i)close(programs[i]);close(btf);btf__free(types);btf__free(base);
  fprintf(stderr,"call-sites-baseline-passed,%u\n",assertions);fclose(bytes_table);fclose(table);return 0;
 }
 struct bpf_object *object=bpf_object__open_file("/versions.o",NULL);
 check("bpf_open",libbpf_get_error(object),0);
 struct bpf_program *bp=bpf_object__find_program_by_name(object,"load_a");
 check("bpf_program",bp!=NULL,1);
 bpf_program__set_type(bp,BPF_PROG_TYPE_TRACING);
 bpf_program__set_expected_attach_type(bp,BPF_TRACE_REPLACE);
 bpf_program__set_flags(bp,BPF_F_EBPFOS_COMPONENT);
 static char log[65536];bpf_program__set_log_buf(bp,log,sizeof(log));bpf_program__set_log_level(bp,2);
 check("bpf_target",bpf_program__set_attach_target(bp,0,"site_target_a"),0);
 int loaded=bpf_object__load(object);FILE *verifier=fopen("/output/verifier.log","w");
 if(verifier){fwrite(log,1,strnlen(log,sizeof(log)),verifier);fclose(verifier);}
 check("bpf_verify_and_jit",loaded,0);int bpf_fd=bpf_program__fd(bp);
 struct bpf_prog_info bpf_info={};uint32_t bpf_size=sizeof(bpf_info);
 check("bpf_info",result(bpf_prog_get_info_by_fd(bpf_fd,&bpf_info,&bpf_size)),0);
 check("bpf_verified",bpf_info.verified_insns>0,1);check("bpf_jited",bpf_info.jited_prog_len>0,1);
 int verified_link=rt_entry_link_create(btf,targets,&bpf_fd,1);
#ifdef V_CALL_SITE_NOTRACE
 check("bpf_caller_create",verified_link>=0,1);probe(3008,11);
 check("bpf_to_native",result(rt_entry_link_update(verified_link,first,&bpf_fd,1)),0);probe(108,11);
 check("native_to_bpf",result(rt_entry_link_update(verified_link,&bpf_fd,first,1)),0);probe(3008,11);
 check("bpf_caller_detach",result(detach(verified_link)),0);close(verified_link);probe(8,11);
#else
 check("bpf_noinstr_refused",result(verified_link),-EOPNOTSUPP);probe(8,11);
#endif
 bpf_object__close(object);
 uint32_t exported=btf__find_by_name_kind(types,"site_exported",BTF_KIND_FUNC);
 check("exported_target_refused",result(rt_entry_link_create(btf,&exported,first,1)),-EOPNOTSUPP);
 uint32_t short_target=btf__find_by_name_kind(types,"site_short_target",BTF_KIND_FUNC);
 uint32_t prefixed_target=btf__find_by_name_kind(types,"site_prefixed_target",BTF_KIND_FUNC);
 check("short_branch_refused",result(rt_entry_link_create(btf,&short_target,first,1)),-EOPNOTSUPP);
 check("prefixed_branch_refused",result(rt_entry_link_create(btf,&prefixed_target,first,1)),-EOPNOTSUPP);
#ifdef V_CALL_SITE_NOTRACE
 int normal=rt_entry_link_create(btf,targets,instrumented,2);
 check("ordinary_native_create",normal>=0,1);probe(1006,211);
 check("ordinary_native_detach",result(detach(normal)),0);close(normal);probe(8,11);
#else
 check("instrumented_noinstr_refused",result(rt_entry_link_create(btf,targets,instrumented,2)),-EOPNOTSUPP);
#endif
 check("bad_final_create",result(rt_entry_link_create(btf,targets,bad,2)),-EPROTOTYPE);probe(8,11);
 pid_t child=held("create",8,11);check("held_create_refused",result(rt_entry_link_create(btf,targets,first,2)),-EADDRINUSE);release(child);probe(8,11);
 int link=rt_entry_link_create(btf,targets,first,2);check("mixed_create",link>=0,1);probe(108,211);entry_bytes("entry_bytes_create");
 check("member_count",info(link).entry.count,2);
 check("bad_final_update",result(rt_entry_link_update(link,bad,first,2)),-EPROTOTYPE);probe(108,211);
 check("partial_update",result(rt_entry_link_update(link,second,first,1)),-EINVAL);
 check("stale_update",result(rt_entry_link_update(link,second,second,2)),-EPERM);
 child=held("update",108,211);check("held_update_refused",result(rt_entry_link_update(link,second,first,2)),-EADDRINUSE);release(child);probe(108,211);
 check("update",result(rt_entry_link_update(link,second,first,2)),0);probe(1008,2011);entry_bytes("entry_bytes_update");
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);
 check("pin",result(bpf_obj_pin(link,"/sys/fs/bpf/call-sites")),0);close(link);link=bpf_obj_get("/sys/fs/bpf/call-sites");check("reopen",link>=0,1);
 check("bpftool_links",system("/bpftool -j link show > /output/links.json"),0);check("bpftool_programs",system("/bpftool -j prog show > /output/programs.json"),0);
 for(int i=0;i<5;++i){check("rollback",result(rt_entry_link_update(link,first,second,2)),0);probe(108,211);check("repeat_update",result(rt_entry_link_update(link,second,first,2)),0);probe(1008,2011);}
 child=held("detach",1008,2011);check("held_detach_refused",result(detach(link)),-EADDRINUSE);release(child);probe(1008,2011);
 check("detach",result(detach(link)),0);probe(8,11);entry_bytes("entry_bytes_detach");check("detached",info(link).entry.detached,1);
 check("unpin",result(unlink("/sys/fs/bpf/call-sites")),0);close(link);
 link=rt_entry_link_create(btf,targets,first,2);check("last_close_create",link>=0,1);probe(108,211);
 child=held("last-close",108,211);close(link);usleep(300000);check("retained_while_held",parameter("ready"),1);release(child);
 for(int i=0;i<100;++i){char text[128]={};int fd=open("/proc/call_site_probe",O_RDONLY);read(fd,text,sizeof(text));close(fd);if(!strcmp(text,"18,38,28,11\n"))break;usleep(100000);}
 probe(8,11);entry_bytes("entry_bytes_last_close");
 for(int i=0;i<6;++i)close(programs[i]);close(btf);btf__free(types);btf__free(base);
 fprintf(stderr,"call-sites-passed,%u\n",assertions);fclose(bytes_table);fclose(table);return 0;
}
