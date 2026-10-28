// SPDX-License-Identifier: GPL-2.0-only
#include "../link/component_version.h"
#include <stdio.h>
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
 const char *members[]={"rt_side_add","rt_side_read"};struct rt_component_version *version=NULL;
 checks=fopen("/output/checks.csv","w");if(!checks)return 1;fputs("check,passed\n",checks);
 check("open",!rt_component_version_open("/core.o",members,2,members,2,&version));
 check("load",!rt_component_version_load(version,"/output/core-logs","side_fields_fixture"));
 values("original",8,8);
 int link=rt_component_version_link(version,"side_fields_fixture");check("link",link>=0);
 values("core_relocated",11,68);values("common_progress",14,71);
 check("detach",!rt_component_link_detach(link));close(link);values("restored",17,17);
 rt_component_version_close(version);fclose(checks);return 0;
}
