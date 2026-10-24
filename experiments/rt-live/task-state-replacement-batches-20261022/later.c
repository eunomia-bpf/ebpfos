// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <unistd.h>
#define CHECK(x) do {checks++;if(!(x)){fprintf(stderr,"later state case %u check %u errno %d\n",index,checks,errno);return 1;}}while(0)
int main(void){
 alarm(30);unsigned index=0,checks=0;mode_t initial=umask(002);int original=personality(0xffffffffUL);CHECK(original>=0);
 puts("case,checks,errors,private_mask,private_personality,file_modes");
 for(index=0;index<64;index++){
  checks=0;char path[96];struct stat st;snprintf(path,sizeof(path),"/tmp/rt-later-state-%u",index);
  CHECK(umask(077)==002);int first=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0666);CHECK(first>=0);CHECK(fstat(first,&st)==0&&(st.st_mode&0777)==0600);CHECK(unlink(path)==0);
  CHECK(umask(002)==077);int second=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0666);CHECK(second>=0);CHECK(fstat(second,&st)==0&&(st.st_mode&0777)==0664);CHECK(unlink(path)==0);
  int assigned=original^UNAME26;CHECK(personality(assigned)==original);CHECK(personality(0xffffffffUL)==assigned);struct utsname identity={0};CHECK(uname(&identity)==0);CHECK((strncmp(identity.release,"2.6.",4)==0)==!!(assigned&UNAME26));CHECK(personality(original)==assigned);
  CHECK(close(first)==0);CHECK(close(second)==0);printf("%u,%u,0,1,1,1\n",index,checks);
 }
 CHECK(umask(initial)==002);CHECK(personality(0xffffffffUL)==original);return 0;
}
