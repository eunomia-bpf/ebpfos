// SPDX-License-Identifier: GPL-2.0-only
#define RT_FORK_APPLICATION retained_fork_application
#include "../forked-file-views-20261020/application.c"
#undef RT_FORK_APPLICATION
#ifndef RT_EXEC_APPLICATION
#define RT_EXEC_APPLICATION __wrap_main
#endif
int RT_EXEC_APPLICATION(int argc,char **argv)
{
 if(argc<2)return 180;unsigned blocks=strtoul(argv[1],0,10),count=1+5*blocks;
 if(!blocks||count>170)return 181;
 int files[170];char text[2048];size_t at=0;
 for(unsigned i=0;i<count;i++){
  files[i]=syscall(SYS_memfd_create,"rt-shared-exec",0);
  if(files[i]<0||ftruncate(files[i],4096))return 182;
  int n=snprintf(text+at,sizeof(text)-at,"%s%d",i?",":"",files[i]);
  if(n<0||(size_t)n>=sizeof(text)-at)return 183;at+=n;
 }
 if(setenv("RT_EXEC_FDS",text,1))return 184;
#ifdef RT_EXEC_PREPARE
 int prepared=RT_EXEC_PREPARE(files,count);if(prepared)return prepared;
#endif
 int result=retained_fork_application(argc,argv);if(result)return result;
 FILE*details=fopen("/output/exec-files.csv","w");if(!details)return 185;
 fputs("sequence,device,inode,bytes,first0,first1,errors\n",details);unsigned errors=0;
 for(unsigned i=0;i<count;i++){
  struct stat st={0};uint64_t first[2]={0};
  int bad=fstat(files[i],&st)||pread(files[i],first,sizeof(first),0)!=sizeof(first);
  bad|=st.st_size!=4096;
  for(unsigned slot=0;slot<2;slot++){
   uint64_t value=UINT64_C(100000)*(i+1)+slot;
   bad|=first[slot]!=value+5000;
  }
  fprintf(details,"%u,%llu,%llu,%lld,%llu,%llu,%d\n",i,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,(long long)st.st_size,(unsigned long long)first[0],(unsigned long long)first[1],bad);
  errors+=bad;if(close(files[i]))errors++;
 }
 if(fclose(details))errors++;
 FILE*summary=fopen("/output/exec-file-audit.csv","w");if(!summary)return 186;
 fprintf(summary,"windows,bytes,errors\n%u,4096,%u\n",count,errors);
 if(fclose(summary))return 187;return errors?188:0;
}
