// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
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
#include <time.h>
#include "../link/entry_bpf.h"
static FILE *checks,*timings,*observations;static unsigned passed;
static void check(const char *name,long actual,long expected)
{
 fprintf(checks,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(checks);
 if(actual!=expected){fprintf(stderr,"%s expected %ld got %ld errno %d\n",name,expected,actual,errno);exit(1);}++passed;
}
static long result(int rc){return rc<0?-errno:rc;}
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int update(const char *name,int link,const struct rt_entry_objects *next,const struct rt_entry_objects *old)
{uint64_t start=now();int rc=result(rt_entry_objects_update(link,next,old));fprintf(timings,"%s,%d,%llu\n",name,rc,(unsigned long long)(now()-start));fflush(timings);return rc;}
static int module_fd(const char *wanted)
{
 uint32_t id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  struct bpf_btf_info info={};char name[128]={};uint32_t size=sizeof(info);info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&size)&&!strcmp(name,wanted))return fd;
  close(fd);
 }
 return -1;
}
static int load(int fd,struct btf *types,const char *name)
{int id=btf__find_by_name_kind(types,name,BTF_KIND_FUNC);check("native_function",id>0,1);int p=rt_native_program_load(fd,id,name);check("native_load",p>=0,1);return p;}
static void parameter(const char *name,const char *value)
{
 char path[256];snprintf(path,sizeof(path),"/sys/module/entry_link_fixture/parameters/%s",name);
 int fd=open(path,O_WRONLY);check("parameter_open",fd>=0,1);check("parameter_write",write(fd,value,strlen(value)),strlen(value));close(fd);
}
static int ready(void)
{int value=-1;FILE *f=fopen("/sys/module/entry_link_fixture/parameters/ready","r");if(f){if(fscanf(f,"%d",&value)!=1)value=-1;fclose(f);}return value;}
static int entry_values(long *a,long *b)
{FILE *f=fopen("/proc/entry_link_probe","r");if(!f)return -1;int rc=fscanf(f,"%ld,%ld",a,b);fclose(f);return rc;}
static void entries(long a,long b)
{long actual_a=-1,actual_b=-1;check("entry_read",entry_values(&actual_a,&actual_b),2);check("entry_a",actual_a,a);check("entry_b",actual_b,b);}
struct layout {uint32_t type,var,size,seek,ioctl;};
static struct layout file_layout(struct btf *types)
{
 struct layout l={};l.type=btf__find_by_name_kind(types,"file_operations",BTF_KIND_STRUCT);l.var=btf__find_by_name_kind(types,"v_ops_files",BTF_KIND_VAR);
 check("table_struct",(int)l.type>0,1);check("table_variable",(int)l.var>0,1);
 const struct btf_type *type=btf__type_by_id(types,l.type);l.size=type->size;const struct btf_member *m=btf_members(type);unsigned count=0;
 for(unsigned i=0;i<btf_vlen(type);++i){const char *n=btf__name_by_offset(types,m[i].name_off);if(!strcmp(n,"llseek")){l.seek=btf_member_bit_offset(type,i)/8;++count;}if(!strcmp(n,"unlocked_ioctl")){l.ioctl=btf_member_bit_offset(type,i)/8;++count;}}
 check("table_members",count,2);return l;
}
static int populate(int map,struct layout l,int seek,int ioctl)
{
 void *value=calloc(1,l.size);uint64_t a=seek,b=ioctl;uint32_t key=0;memcpy(value+l.seek,&a,8);memcpy(value+l.ioctl,&b,8);int rc=bpf_map_update_elem(map,&key,value,BPF_ANY);free(value);return rc;
}
static int opened(void){int fd=open("/dev/v-operations",O_RDWR);check("object_open",fd>=0,1);return fd;}
static void methods(int fd,long seek,long ioctl_tag)
{check("seek",lseek(fd,7,SEEK_SET),seek);check("ioctl",ioctl(fd,3,0),ioctl_tag);}
static void observe(const char *name,int fd,long a,long b,long seek,long ioctl_tag)
{
 entries(a,b);methods(fd,seek,ioctl_tag);fprintf(observations,"%s,%ld,%ld,%ld,%ld\n",name,a,b,seek,ioctl_tag);fflush(observations);
}
static void background(int stop,int ack)
{
 unsigned long count=0,bad=0;char c;
 for(;;){
  if(read(stop,&c,1)==1)break;
  int fd=open("/dev/v-operations",O_RDWR);long a=0,b=0,s=-1,i=-1;
  if(fd>=0){s=lseek(fd,7,SEEK_SET);i=ioctl(fd,3,0);close(fd);}
  int n=entry_values(&a,&b);
  if(!((s==117&&i==223)||(s==1117&&i==2223))||n!=2||(a!=108&&a!=1008)||(b!=211&&b!=2011))++bad;
  if(++count==1)write(ack,"1",1);
  usleep(1000);
 }
 FILE *out=fopen("/output/background.csv","w");if(out){fprintf(out,"iterations,errors\n%lu,%lu\n",count,bad);fclose(out);}_exit(bad||!count?8:0);
}
int main(void)
{
 checks=fopen("/output/mixed-entry.csv","w");timings=fopen("/output/updates.csv","w");observations=fopen("/output/observations.csv","w");if(!checks||!timings||!observations)return 2;
 fprintf(checks,"check,expected,actual,passed\n");fprintf(timings,"operation,rc,elapsed_ns\n");fprintf(observations,"phase,entry_a,entry_b,seek,ioctl\n");
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *et=btf__parse_split("/sys/kernel/btf/entry_link_fixture",base),*ot=btf__parse_split("/sys/kernel/btf/operations_entry_fixture",base);check("entry_btf",libbpf_get_error(et),0);check("operations_btf",libbpf_get_error(ot),0);
 int ef=module_fd("entry_link_fixture"),of=module_fd("operations_entry_fixture");check("entry_module_fd",ef>=0,1);check("operations_module_fd",of>=0,1);
 const char *enames[]={"entry_version_a1","entry_version_b1","entry_version_a2","entry_version_b2","entry_bad_version"};int ep[5];for(int i=0;i<5;++i)ep[i]=load(ef,et,enames[i]);
 const char *onames[]={"v_ops_seek_v1","v_ops_ioctl_v1","v_ops_seek_v2","v_ops_ioctl_v2"};int op[4];for(int i=0;i<4;++i)op[i]=load(of,ot,onames[i]);
 uint32_t target[]={btf__find_by_name_kind(et,"entry_target_a",BTF_KIND_FUNC),btf__find_by_name_kind(et,"entry_target_b",BTF_KIND_FUNC)};
 struct layout l=file_layout(ot);int maps[4];for(int i=0;i<4;++i){maps[i]=rt_operations_map_create(of,l.type,l.var,l.size,"mixed_table");check("map_create",maps[i]>=0,1);}
 check("map_first",result(populate(maps[0],l,op[0],op[1])),0);check("map_second",result(populate(maps[1],l,op[2],op[3])),0);
 if(access("/dev/v-operations",F_OK)){FILE *f=fopen("/sys/class/misc/v-operations/dev","r");unsigned a,b;check("device_metadata",f!=NULL,1);check("device_numbers",fscanf(f,"%u:%u",&a,&b),2);fclose(f);check("device_node",mknod("/dev/v-operations",S_IFCHR|0600,makedev(a,b)),0);}
 int original=opened();observe("original",original,8,11,17,23);
 int first[]={ep[0],ep[1]},second[]={ep[2],ep[3]},bad_programs[]={ep[2],ep[4]};
 struct rt_entry_objects v1={.target_fd=ef,.targets=target,.programs=first,.count=2,.operations=&maps[0],.operations_count=1},v2=v1,bad=v1;v2.programs=second;v2.operations=&maps[1];
 bad.operations=&maps[3];check("unready_create",result(rt_entry_objects_link(&bad)),-ENODATA);observe("unready_unchanged",original,8,11,17,23);
 int link=rt_entry_objects_link(&v1);check("mixed_create",link>=0,1);int old=opened();observe("first",old,108,211,117,223);methods(original,17,23);
 check("text_owner",result(rt_entry_link_create(ef,target,second,2)),-EBUSY);struct rt_entry_objects tables=v2;tables.count=0;tables.programs=NULL;tables.targets=NULL;tables.target_fd=0;check("table_owner",result(rt_entry_objects_link(&tables)),-EBUSY);
 bad=v2;bad.programs=bad_programs;check("bad_final_program",update("bad_final_program",link,&bad,&v1),-EPROTOTYPE);
 bad=v2;bad.operations=&maps[3];check("bad_final_table",update("bad_final_table",link,&bad,&v1),-ENODATA);
 bad=v2;bad.count=1;check("partial_program_array",update("partial_program_array",link,&bad,NULL),-EINVAL);
 bad=v2;bad.operations_count=0;check("partial_table_array",update("partial_table_array",link,&bad,NULL),-EINVAL);
 check("stale_programs",update("stale_programs",link,&v2,&v2),-EPERM);bad=v1;bad.operations=&maps[1];check("stale_tables",update("stale_tables",link,&v2,&bad),-EPERM);
 int unchanged=opened();observe("failed_updates_unchanged",unchanged,108,211,117,223);close(unchanged);
 parameter("hold","1");pid_t child=fork();if(!child){close_range(3,UINT_MAX,0);long a=-1,b=-1;int n=entry_values(&a,&b);FILE *f=fopen("/output/held-frame.csv","w");if(f){fprintf(f,"entry_a,entry_b\n%ld,%ld\n",a,b);fclose(f);}_exit(n==2&&a==108&&b==2011?0:7);}check("held_child",child>0,1);
 for(int i=0;i<1000&&ready()!=1;++i)usleep(1000);check("old_frame_ready",ready(),1);
 check("update_while_held",update("update_while_held",link,&v2,&v1),0);int next=opened();observe("second",next,1008,2011,1117,2223);methods(old,117,223);
 parameter("hold","0");int status;check("held_wait",waitpid(child,&status,0),child);check("old_frame_return",status,0);
 check("rollback",update("rollback",link,&v1,&v2),0);int restored=opened();observe("rollback",restored,108,211,117,223);methods(next,1117,2223);
 int stop[2],ack[2];check("stop_pipe",pipe2(stop,O_NONBLOCK),0);check("ack_pipe",pipe(ack),0);pid_t caller=fork();if(!caller){close(stop[1]);close(ack[0]);background(stop[0],ack[1]);}check("background_child",caller>0,1);close(stop[0]);close(ack[1]);char started;check("background_started",read(ack[0],&started,1),1);close(ack[0]);
 for(int i=0;i<10;++i){check("cycle_second",update("cycle_second",link,&v2,&v1),0);check("cycle_first",update("cycle_first",link,&v1,&v2),0);}
 check("stop_background",write(stop[1],"1",1),1);close(stop[1]);check("background_wait",waitpid(caller,&status,0),caller);check("background_return",status,0);
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);check("link_pin",result(bpf_obj_pin(link,"/sys/fs/bpf/mixed-link")),0);close(link);link=bpf_obj_get("/sys/fs/bpf/mixed-link");check("link_reopen",link>=0,1);
 check("map_pin",result(bpf_obj_pin(maps[0],"/sys/fs/bpf/mixed-map")),0);close(maps[0]);maps[0]=bpf_obj_get("/sys/fs/bpf/mixed-map");check("map_reopen",maps[0]>=0,1);
 static char logs[2][65536];struct bpf_object *object=bpf_object__open_file("/versions.o",NULL);check("bpf_open",libbpf_get_error(object),0);
 struct bpf_program *bp[]={bpf_object__find_program_by_name(object,"load_seek"),bpf_object__find_program_by_name(object,"load_ioctl")};const char *attach[]={"v_ops_seek","v_ops_ioctl"};
 for(int i=0;i<2;++i){check("bpf_program",bp[i]!=NULL,1);bpf_program__set_type(bp[i],BPF_PROG_TYPE_TRACING);bpf_program__set_expected_attach_type(bp[i],BPF_TRACE_REPLACE);bpf_program__set_flags(bp[i],BPF_F_EBPFOS_COMPONENT);bpf_program__set_log_buf(bp[i],logs[i],sizeof(logs[i]));bpf_program__set_log_level(bp[i],2);check("bpf_target",bpf_program__set_attach_target(bp[i],0,attach[i]),0);}
 int loaded=bpf_object__load(object);for(int i=0;i<2;++i){char path[64];snprintf(path,sizeof(path),"/output/verifier-%d.log",i);FILE *f=fopen(path,"w");if(f){fwrite(logs[i],1,strnlen(logs[i],sizeof(logs[i])),f);fclose(f);}}check("bpf_verify_and_jit",loaded,0);
 check("bpf_table",result(populate(maps[2],l,bpf_program__fd(bp[0]),bpf_program__fd(bp[1]))),0);struct rt_entry_objects vb=v2;vb.operations=&maps[2];check("native_entries_bpf_table",update("native_entries_bpf_table",link,&vb,&v1),0);int verified=opened();observe("bpf_methods",verified,1008,2011,3117,3223);methods(old,117,223);methods(next,1117,2223);
 check("bpftool_links",system("/bpftool -j link show > /output/mixed-links.json 2>/output/link.err"),0);check("bpftool_maps",system("/bpftool -j map show > /output/mixed-maps.json 2>/output/map.err"),0);check("bpftool_programs",system("/bpftool -j prog show > /output/mixed-programs.json 2>/output/prog.err"),0);
 check("detach",result(bpf_link_detach(link)),0);int detached=opened();observe("detached",detached,8,11,17,23);methods(verified,3117,3223);check("link_unpin",result(unlink("/sys/fs/bpf/mixed-link")),0);close(link);
 link=rt_entry_objects_link(&v1);check("last_close_create",link>=0,1);int held=opened();observe("last_close_selected",held,108,211,117,223);close(link);int final=opened();observe("last_close_restored",final,8,11,17,23);methods(held,117,223);
 close(original);close(old);close(next);close(restored);close(verified);close(detached);close(held);close(final);check("map_unpin",result(unlink("/sys/fs/bpf/mixed-map")),0);
 for(int i=0;i<4;++i)close(maps[i]);for(int i=0;i<5;++i)close(ep[i]);for(int i=0;i<4;++i)close(op[i]);bpf_object__close(object);close(ef);close(of);btf__free(et);btf__free(ot);btf__free(base);
 fprintf(stderr,"mixed-entry-passed,%u\n",passed);fclose(checks);fclose(timings);fclose(observations);return 0;
}
