// SPDX-License-Identifier: GPL-2.0-only
#define RT_SEAL_APPLICATION retained_seal_application
#include "../sealed-file-views-20261020/application.c"
#undef RT_SEAL_APPLICATION
#ifndef RT_RESIZE_APPLICATION
#define RT_RESIZE_APPLICATION __wrap_main
#endif
int RT_RESIZE_APPLICATION(int argc,char **argv)
{
 if(argc<2)return 220;unsigned blocks=strtoul(argv[1],0,10),count=1+5*blocks;
 if(!blocks||count>SEAL_WINDOWS)return 221;
 int files[SEAL_WINDOWS];char text[2048];size_t at=0;
 for(unsigned i=0;i<count;i++){
  files[i]=syscall(SYS_memfd_create,"rt-shared-resized",MFD_CLOEXEC);
  if(files[i]<0||fcntl(files[i],F_SETFD,0)||ftruncate(files[i],8192))return 222;
  int n=snprintf(text+at,sizeof(text)-at,"%s%d",i?",":"",files[i]);
  if(n<0||(size_t)n>=sizeof(text)-at)return 223;at+=n;
 }
 if(setenv("RT_RESIZE_FDS",text,1))return 224;
 int result=retained_seal_application(argc,argv);if(result)return result;
 FILE*details=fopen("/output/resize-files.csv","w");if(!details)return 225;
 fputs("sequence,device,inode,bytes,first0,first1,tail0,tail1,errors\n",details);unsigned errors=0;
 for(unsigned i=0;i<count;i++){
  struct stat st={0};uint64_t first[2]={0},tail[2]={0};
  int bad=fstat(files[i],&st)||pread(files[i],first,sizeof(first),0)!=sizeof(first)||pread(files[i],tail,sizeof(tail),4096)!=sizeof(tail);
  bad|=st.st_size!=8192;
  for(unsigned slot=0;slot<2;slot++)bad|=first[slot]!=UINT64_C(100000)*(i+1)+slot||tail[slot]!=UINT64_C(100000)*(i+1)+slot+2000;
  fprintf(details,"%u,%llu,%llu,%lld,%llu,%llu,%llu,%llu,%d\n",i,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino,(long long)st.st_size,(unsigned long long)first[0],(unsigned long long)first[1],(unsigned long long)tail[0],(unsigned long long)tail[1],bad);
  errors+=bad;if(close(files[i]))errors++;
 }
 if(fclose(details))errors++;
 FILE*summary=fopen("/output/resize-file-audit.csv","w");if(!summary)return 226;
 fprintf(summary,"windows,bytes,errors\n%u,8192,%u\n",count,errors);
 if(fclose(summary))return 227;return errors?228:0;
}
