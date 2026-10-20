// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <fcntl.h>
#include <linux/memfd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "state.h"
extern int __real_main(int,char **);
#ifndef RT_SEAL_APPLICATION
#define RT_SEAL_APPLICATION __wrap_main
#endif
int RT_SEAL_APPLICATION(int argc,char **argv)
{
 if(argc<2)return 180;
 unsigned blocks=strtoul(argv[1],0,10),count=1+5*blocks;
 if(!blocks||count>SEAL_WINDOWS)return 181;
 int files[SEAL_WINDOWS];char text[2048];size_t at=0;
 for(unsigned i=0;i<count;i++){
  files[i]=syscall(SYS_memfd_create,"rt-shared-sealed",MFD_ALLOW_SEALING);
  if(files[i]<0||ftruncate(files[i],4096)){perror("seal setup");return 182;}
  int n=snprintf(text+at,sizeof(text)-at,"%s%d",i?",":"",files[i]);
  if(n<0||(size_t)n>=sizeof(text)-at)return 183;at+=n;
 }
 if(setenv("RT_SEAL_FDS",text,1))return 184;
 int result=__real_main(argc,argv);if(result)return result;
 FILE*details=fopen("/output/seal-files.csv","w");if(!details)return 185;
 fputs("sequence,device,inode,seals,bytes,value0,value1,errors\n",details);unsigned errors=0;
 for(unsigned i=0;i<count;i++){
  struct stat st={0};uint64_t values[2]={0};int seals=fcntl(files[i],F_GET_SEALS);
  int bad=fstat(files[i],&st)||pread(files[i],values,sizeof(values),0)!=sizeof(values);
  bad|=seals!=FINAL_SEALS||st.st_size!=4096||values[0]!=UINT64_C(100000)*(i+1)+1000||values[1]!=UINT64_C(100000)*(i+1)+1001;
  fprintf(details,"%u,%llu,%llu,%d,%lld,%llu,%llu,%d\n",i,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,seals,(long long)st.st_size,(unsigned long long)values[0],(unsigned long long)values[1],bad);
  errors+=bad;if(close(files[i]))errors++;
 }
 if(fclose(details))errors++;
 FILE*summary=fopen("/output/seal-file-audit.csv","w");if(!summary)return 186;
 fprintf(summary,"windows,seals,bytes,errors\n%u,%d,4096,%u\n",count,FINAL_SEALS,errors);
 if(fclose(summary))return 187;return errors?188:0;
}
