// SPDX-License-Identifier: GPL-2.0-only
#define RT_RESIZE_APPLICATION retained_resize_application
#include "../resized-file-views-20261020/application.c"
#undef RT_RESIZE_APPLICATION
#ifndef RT_PUNCH_APPLICATION
#define RT_PUNCH_APPLICATION __wrap_main
#endif
int RT_PUNCH_APPLICATION(int argc,char **argv)
{
 if(argc<2)return 180;unsigned blocks=strtoul(argv[1],0,10),count=1+5*blocks;
 if(!blocks||count>170)return 181;
 int files[170];char text[2048];size_t at=0;
 for(unsigned i=0;i<count;i++){
  files[i]=syscall(SYS_memfd_create,"rt-shared-punched",0);
  if(files[i]<0||ftruncate(files[i],12288))return 182;
  int n=snprintf(text+at,sizeof(text)-at,"%s%d",i?",":"",files[i]);
  if(n<0||(size_t)n>=sizeof(text)-at)return 183;at+=n;
 }
 if(setenv("RT_PUNCH_FDS",text,1))return 184;
 int result=retained_resize_application(argc,argv);if(result)return result;
 FILE*details=fopen("/output/punch-files.csv","w");if(!details)return 185;
 fputs("sequence,device,inode,bytes,first0,first1,middle0,middle1,last0,last1,errors\n",details);unsigned errors=0;
 for(unsigned i=0;i<count;i++){
  struct stat st={0};uint64_t first[2]={0},middle[2]={0},last[2]={0};
  int bad=fstat(files[i],&st)||pread(files[i],first,sizeof(first),0)!=sizeof(first)||pread(files[i],middle,sizeof(middle),4096)!=sizeof(middle)||pread(files[i],last,sizeof(last),8192)!=sizeof(last);
  bad|=st.st_size!=12288;
  for(unsigned slot=0;slot<2;slot++){
   uint64_t value=UINT64_C(100000)*(i+1)+slot;
   bad|=first[slot]!=value||middle[slot]!=value+5000||last[slot]!=value+3000;
  }
  fprintf(details,"%u,%llu,%llu,%lld,%llu,%llu,%llu,%llu,%llu,%llu,%d\n",i,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,(long long)st.st_size,(unsigned long long)first[0],(unsigned long long)first[1],(unsigned long long)middle[0],(unsigned long long)middle[1],(unsigned long long)last[0],(unsigned long long)last[1],bad);
  errors+=bad;if(close(files[i]))errors++;
 }
 if(fclose(details))errors++;
 FILE*summary=fopen("/output/punch-file-audit.csv","w");if(!summary)return 186;
 fprintf(summary,"windows,bytes,errors\n%u,12288,%u\n",count,errors);
 if(fclose(summary))return 187;return errors?188:0;
}
