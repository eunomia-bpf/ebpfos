// SPDX-License-Identifier: GPL-2.0-only
#include "../link/component_version.h"
#include <stdio.h>
#include <errno.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/mount.h>
#include <sys/stat.h>
#ifdef SIDE_POINTER_READ
#include <bpf/bpf.h>
#endif
static FILE *checks;
#ifdef SIDE_POINTER_READ
static unsigned int pointer_present=1;
static void set_pointer(unsigned int present)
{
 FILE *file=fopen("/sys/module/side_fields_fixture/parameters/guard_null","w");
 if(!file||fprintf(file,"%u",!present)<0||fclose(file))exit(2);
 pointer_present=present;
}
#endif
static void check(const char *name,int passed){fprintf(checks,"%s,%d\n",name,!!passed);fflush(checks);if(!passed){perror(name);exit(1);}}
static void values(const char *phase,unsigned long common,unsigned long sum)
{
 FILE *file=fopen("/proc/rt_side_probe","r");unsigned long a,b,c;
 check("open_probe",!!file);check("read_probe",fscanf(file,"%lu,%lu,%lu",&a,&b,&c)==3);fclose(file);
#ifdef SIDE_POINTER_READ
 sum+=pointer_present;
#endif
 fprintf(stdout,"%s,%lu,%lu,%lu\n",phase,a,b,c);check(phase,a==common&&b==sum&&c==sum);
}
static struct rt_component_version *operations_version(struct rt_component_version *previous)
{
 const char *members[]={"rt_side_read"},*fields[]={"read"};struct rt_component_version *v=NULL;
 check("open_operations",!rt_component_version_open("/operations.o",members,1,members,1,&v));
 check("operations_field",rt_component_version_add_table_fields(v,"rt_side_operations",fields,members,1)==0);
 if(previous)check("share_operations_state",!rt_component_version_reuse_side_fields(v,previous));
 check("load_operations",!rt_component_version_load(v,"/output/operations-logs","side_fields_fixture"));
 return v;
}
int main(void)
{
 const char *members[]={"rt_side_add","rt_side_read"};struct rt_component_version *first=NULL,*next=NULL,*third=NULL,*refused=NULL,*bad=NULL,*fourth=NULL,*fresh=NULL;
 checks=fopen("/output/checks.csv","w");if(!checks)return 1;fputs("check,passed\n",checks);
 check("bpffs_directory",!mkdir("/sys/fs/bpf",0755)||errno==EEXIST);
 check("bpffs",!mount("bpf","/sys/fs/bpf","bpf",0,NULL));
 check("open_without_authority",!rt_component_version_open("/refused.o",members,2,members,2,&refused));
 check("missing_source_authority",rt_component_version_load(refused,"/output/refused-logs","side_fields_fixture")==-EACCES);
 rt_component_version_close(refused);
 check("open_first",!rt_component_version_open("/first.o",members,2,members,2,&first));
 check("open_next",!rt_component_version_open("/next.o",members,2,members,2,&next));
 check("open_third",!rt_component_version_open("/third.o",members,2,members,2,&third));
 check("load_first",!rt_component_version_load(first,"/output/first-logs","side_fields_fixture"));
#ifdef SIDE_POINTER_READ
 for(unsigned int i=0;i<2;++i){
  struct bpf_prog_info info={};unsigned int bytes=sizeof(info);
  check("program_info",!bpf_prog_get_info_by_fd(rt_component_version_program(first,i),&info,&bytes));
  check("verified_type",info.type==BPF_PROG_TYPE_TRACING);check("verified_tier",info.tier==BPF_PROG_TIER_VERIFIED);
 }
#endif
 check("share_added_fields",!rt_component_version_reuse_side_fields(next,first));
 check("wrong_module",rt_component_version_load(next,"/output/wrong-module","wrong_module")==-EXDEV);
 check("open_changed_width",!rt_component_version_open("/bad.o",members,2,members,2,&bad));
 check("changed_width_refused",rt_component_version_reuse_side_fields(bad,first)==-EXDEV);
 rt_component_version_close(bad);
 check("load_next",!rt_component_version_load(next,"/output/next-logs","side_fields_fixture"));
 values("original",8,8);
 int link=rt_component_version_link(first,"side_fields_fixture");check("link",link>=0);values("added_fields",11,24);
 check("open_fresh_state",!rt_component_version_open("/first.o",members,2,members,2,&fresh));
 check("load_fresh_state",!rt_component_version_load(fresh,"/output/fresh-logs","side_fields_fixture"));
 int fresh_result=rt_component_version_update(fresh,link,first);
 fprintf(stdout,"fresh_update_rc,%d\n",fresh_result);
 check("fresh_state_refused",fresh_result==-EXDEV);
 rt_component_version_close(fresh);
 struct rt_component_version *ops=operations_version(first),*ops_next=operations_version(first),*ops_fresh=operations_version(NULL);
 int incompatible=rt_component_version_bind_objects(ops_fresh,NULL);
 fprintf(stdout,"independent_fresh_link_rc,%d\n",incompatible);
 check("independent_fresh_state_refused",incompatible==-EXDEV);
 int objects=rt_component_version_bind_objects(ops,NULL);check("link_operations",objects>=0);
 int operations_result=rt_component_version_update(ops_fresh,objects,ops);
 fprintf(stdout,"operations_update_rc,%d\n",operations_result);
 check("operations_fresh_state_refused",operations_result==-EXDEV);
 check("operations_shared_update",!rt_component_version_update(ops_next,objects,ops));
 check("detach_entry_with_operations",!rt_component_link_detach(link));close(link);
 check("open_independent_fresh",!rt_component_version_open("/first.o",members,2,members,2,&fresh));
 check("load_independent_fresh",!rt_component_version_load(fresh,"/output/independent-logs","side_fields_fixture"));
 int fresh_entry=rt_component_version_link(fresh,"side_fields_fixture");
 fprintf(stdout,"independent_fresh_entry_rc,%d\n",fresh_entry);
 check("operations_protect_entry_state",fresh_entry==-EXDEV);rt_component_version_close(fresh);
 link=rt_component_version_link(first,"side_fields_fixture");check("relink_shared_entry",link>=0);
 check("detach_operations",!rt_component_link_detach(objects));close(objects);
 rt_component_version_close(ops);rt_component_version_close(ops_next);rt_component_version_close(ops_fresh);
 check("update",!rt_component_version_update(next,link,first));values("shared_progress",14,36);
 rt_component_version_close(first);values("old_fd_closed",17,48);
 check("share_third",!rt_component_version_reuse_side_fields(third,next));
 check("load_third",!rt_component_version_load(third,"/output/third-logs","side_fields_fixture"));
 check("update_third",!rt_component_version_update(third,link,next));values("third_generation",20,63);
 rt_component_version_close(next);values("second_fd_closed",23,78);
 check("pin_side_version",!rt_component_version_pin(third,"/sys/fs/bpf/side-version"));
 rt_component_version_close(third);third=NULL;
 check("reopen_side_version",!rt_component_version_reopen("/sys/fs/bpf/side-version",members,2,members,2,&third));
 check("open_fourth",!rt_component_version_open("/first.o",members,2,members,2,&fourth));
 check("share_from_reused_map",!rt_component_version_reuse_side_fields(fourth,third));
 check("load_fourth",!rt_component_version_load(fourth,"/output/fourth-logs","side_fields_fixture"));
 check("update_fourth",!rt_component_version_update(fourth,link,third));values("fourth_generation",26,87);
 check("unpin_side_version",!rt_component_version_unpin(third,"/sys/fs/bpf/side-version"));
 rt_component_version_close(third);values("third_fd_closed",29,96);
#ifdef SIDE_POINTER_READ
 set_pointer(0);values("shared_null_pointer",32,105);
 set_pointer(1);values("shared_nonnull_pointer",35,114);
#endif
 check("detach",!rt_component_link_detach(link));close(link);
#ifdef SIDE_POINTER_READ
 values("native_restored",38,38);
#else
 values("native_restored",32,32);
#endif
 rt_component_version_close(fourth);fclose(checks);return 0;
}
