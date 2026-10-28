// SPDX-License-Identifier: GPL-2.0-only
#include "../link/component_version.h"
#include <stdio.h>
#include <errno.h>
#include <stdlib.h>
#include <unistd.h>
static FILE *checks;
static void check(const char *name,int passed){fprintf(checks,"%s,%d\n",name,!!passed);fflush(checks);if(!passed){perror(name);exit(1);}}
static void values(const char *phase,unsigned long common,unsigned long sum)
{
 FILE *file=fopen("/proc/rt_side_probe","r");unsigned long a,b,c;
 check("open_probe",!!file);check("read_probe",fscanf(file,"%lu,%lu,%lu",&a,&b,&c)==3);fclose(file);
 fprintf(stdout,"%s,%lu,%lu,%lu\n",phase,a,b,c);check(phase,a==common&&b==sum&&c==sum);
}
int main(void)
{
 const char *members[]={"rt_side_add","rt_side_read"};struct rt_component_version *first=NULL,*next=NULL,*third=NULL,*refused=NULL,*bad=NULL,*fourth=NULL;
 checks=fopen("/output/checks.csv","w");if(!checks)return 1;fputs("check,passed\n",checks);
 check("open_without_authority",!rt_component_version_open("/refused.o",members,2,members,2,&refused));
 check("missing_source_authority",rt_component_version_load(refused,"/output/refused-logs","side_fields_fixture")==-EACCES);
 rt_component_version_close(refused);
 check("open_first",!rt_component_version_open("/first.o",members,2,members,2,&first));
 check("open_next",!rt_component_version_open("/next.o",members,2,members,2,&next));
 check("open_third",!rt_component_version_open("/third.o",members,2,members,2,&third));
 check("load_first",!rt_component_version_load(first,"/output/first-logs","side_fields_fixture"));
 check("share_added_fields",!rt_component_version_reuse_side_fields(next,first));
 check("wrong_module",rt_component_version_load(next,"/output/wrong-module","wrong_module")==-EXDEV);
 check("open_changed_width",!rt_component_version_open("/bad.o",members,2,members,2,&bad));
 check("changed_width_refused",rt_component_version_reuse_side_fields(bad,first)==-EXDEV);
 rt_component_version_close(bad);
 check("load_next",!rt_component_version_load(next,"/output/next-logs","side_fields_fixture"));
 values("original",8,8);
 int link=rt_component_version_link(first,"side_fields_fixture");check("link",link>=0);values("added_fields",11,24);
 check("update",!rt_component_version_update(next,link,first));values("shared_progress",14,36);
 rt_component_version_close(first);values("old_fd_closed",17,48);
 check("share_third",!rt_component_version_reuse_side_fields(third,next));
 check("load_third",!rt_component_version_load(third,"/output/third-logs","side_fields_fixture"));
 check("update_third",!rt_component_version_update(third,link,next));values("third_generation",20,63);
 rt_component_version_close(next);values("second_fd_closed",23,78);
 check("open_fourth",!rt_component_version_open("/first.o",members,2,members,2,&fourth));
 check("share_from_reused_map",!rt_component_version_reuse_side_fields(fourth,third));
 check("load_fourth",!rt_component_version_load(fourth,"/output/fourth-logs","side_fields_fixture"));
 check("update_fourth",!rt_component_version_update(fourth,link,third));values("fourth_generation",26,87);
 rt_component_version_close(third);values("third_fd_closed",29,96);
 check("detach",!rt_component_link_detach(link));close(link);values("native_restored",32,32);
 rt_component_version_close(fourth);fclose(checks);return 0;
}
