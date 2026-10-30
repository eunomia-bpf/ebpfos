// SPDX-License-Identifier: GPL-2.0-only
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "../link/component_version.h"
static FILE *checks;
static void check(const char *name,long actual,long expected)
{
 fprintf(checks,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(checks);
 if(actual!=expected){fprintf(stderr,"%s: %ld != %ld\n",name,actual,expected);exit(1);}
}
static void probe(unsigned long expected)
{
 unsigned long a=0,b=0;FILE *file=fopen("/proc/layout_callbacks","r");
 check("probe_open",file!=NULL,1);check("probe_read",fscanf(file,"%lu %lu",&a,&b),2);fclose(file);
 check("callback_a",a,expected);check("unrelated_callback_b",b,1);
}
int main(int argc,char **argv)
{
 (void)argv;checks=fopen("/output/checks.csv","w");if(!checks)return 2;
 fprintf(checks,"check,expected,actual,passed\n");probe(1);
 if(argc>1){probe(1);fclose(checks);return 0;}
 FILE *manifest=fopen("/targets.txt","r");check("manifest_open",manifest!=NULL,1);
 size_t count=0;char **names=NULL,line[256];
 while(fgets(line,sizeof(line),manifest)) {
  line[strcspn(line,"\r\n")]=0;names=realloc(names,(count+1)*sizeof(*names));
  if(!names)return 2;names[count++]=strdup(line);
 }
 fclose(manifest);check("manifest_nonempty",count>0,1);
 struct rt_component_version **versions=calloc(count,sizeof(*versions));if(!versions)return 2;
 for(size_t i=0;i<count;++i) {
  char path[300];snprintf(path,sizeof(path),"/%s.o",names[i]);const char *name=names[i];
  check("version_open",rt_component_version_open(path,&name,1,&name,1,&versions[i]),0);
  check("version_load",rt_component_version_load(versions[i],NULL,"layout_callback_fixture"),0);
 }
 int link=rt_component_versions_link_epoch(versions,count,"layout_callback_fixture");
 if(link<0)fprintf(stderr,"entry link create: %d (%s)\n",link,strerror(-link));
 check("source_publication",link>=0,1);probe(10);
 check("detach",rt_component_link_detach(link),0);probe(1);close(link);
 for(size_t i=0;i<count;++i){rt_component_version_close(versions[i]);free(names[i]);}
 free(names);free(versions);fclose(checks);return 0;
}
