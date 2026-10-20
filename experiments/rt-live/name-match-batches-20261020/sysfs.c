// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <unistd.h>
int main(int argc,char**argv)
{
 if(argc!=2)return 1;unsigned phase=strtoul(argv[1],0,10);if(phase>1)return 2;
 if(mount("sysfs","/sys","sysfs",0,0)&&errno!=EBUSY)return 3;
 int directory=open("/sys/devices/system/cpu",O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(directory<0)return 4;
 puts("case,length,found,errno,regular");unsigned sequence=0;
 const char*known[]={"online","possible","present","kernel_max"};
 for(unsigned i=0;i<4;i++){
  struct stat st={0};if(fstatat(directory,known[i],&st,AT_SYMLINK_NOFOLLOW)||!S_ISREG(st.st_mode))return 5;
  printf("%u,%zu,1,0,1\n",sequence++,strlen(known[i]));
 }
 unsigned lengths[]={8,16,32,64,128,255,256,4095,4096};
 for(unsigned l=0;l<sizeof(lengths)/sizeof(lengths[0]);l++)for(unsigned i=0;i<64;i++){
  char name[4097];unsigned length=lengths[l];int prefix=snprintf(name,sizeof(name),"rt-%u-%02x-",phase,i);
  if(prefix!=8||length<8)return 6;
  for(unsigned j=prefix;j<length;j++)name[j]=i%4==0?'-':i%4==1?'_':i%4==2?'a'+j%26:0x80+(j%64);
  name[length]=0;struct stat st;errno=0;int result=fstatat(directory,name,&st,AT_SYMLINK_NOFOLLOW),error=errno;
  /* kernfs accepts a missing 256-byte component; the directory decides its own limits. */
  int expected=length==4096?ENAMETOOLONG:ENOENT;
  if(result!=-1||error!=expected){fprintf(stderr,"case %u length %u result %d errno %d expected %d\n",sequence,length,result,error,expected);return 7;}
  printf("%u,%u,0,%d,0\n",sequence++,length,error);
 }
 if(close(directory))return 8;return 0;
}
