// SPDX-License-Identifier: GPL-2.0-only
/* Real file-backed faults/COW and shared pages, with process-selected policy. */
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include "file_mapping.h"
int pp_file_process_main(int,char **);

static unsigned char initial(unsigned i){return (unsigned char)(i*17+3);}
static int backing_file(const char *path,bool create,bool shared)
{
 unsigned char bytes[12288];
 int descriptor=open(path,create?(O_RDWR|O_CREAT|O_TRUNC):O_RDONLY,0600);
 if(descriptor<0)return -1;
 if(create){
  for(unsigned i=0;i<sizeof(bytes);i++)bytes[i]=initial(i);
  if(write(descriptor,bytes,sizeof(bytes))!=sizeof(bytes)){close(descriptor);return -1;}
 }else{
  if(read(descriptor,bytes,sizeof(bytes))!=sizeof(bytes)){close(descriptor);return -1;}
  for(unsigned i=0;i<sizeof(bytes);i++)if(bytes[i]!=(shared&&(i==0||i==8)?0x44:initial(i))){close(descriptor);return -1;}
 }
 return close(descriptor);
}

int pp_file_controls(int device)
{
 auto expect=[&](const char *name,void *pages,unsigned long length,int expected){
  pp_file_bind bind{(unsigned long)pages,length};errno=0;
  int result=ioctl(device,PP_FILE_BIND,&bind),error=result<0?-errno:result;
  printf("file-refusal,%s,%d,%d\n",name,error,error==expected);fflush(stdout);
  return error==expected;
 };
 int descriptor=open("/file-store/policy-pages",O_RDWR);if(descriptor<0)return 1;
 void *pages=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE,descriptor,0);close(descriptor);
 if(pages==MAP_FAILED)return 2;
 int saved=dup(PP_PROCESS_VIEW_FD);if(saved<0)return 3;close(PP_PROCESS_VIEW_FD);
 if(!expect("missing-view",pages,12288,-EBADF))return 4;
 if(dup2(device,PP_PROCESS_VIEW_FD)<0||!expect("unrelated-view",pages,12288,-EINVAL))return 5;
 if(dup2(saved,PP_PROCESS_VIEW_FD)<0)return 6;close(saved);
 if(!expect("partial-vma",(char *)pages+4096,4096,-EINVAL))return 7;
 pp_file_bind bind{(unsigned long)pages,12288};if(ioctl(device,PP_FILE_BIND,&bind))return 8;
 if(!expect("already-bound",pages,12288,-EOPNOTSUPP)||munmap(pages,12288))return 9;
 void *anonymous=mmap(nullptr,20480,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(anonymous==MAP_FAILED||mprotect((char *)anonymous+4096,12288,PROT_READ|PROT_WRITE))return 10;
 if(!expect("anonymous-vma",(char *)anonymous+4096,12288,-EOPNOTSUPP)||munmap(anonymous,20480))return 11;
 descriptor=syscall(SYS_memfd_create,"unmodified-shmem",0);
 if(descriptor<0||ftruncate(descriptor,12288))return 12;
 pages=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,descriptor,0);close(descriptor);
 if(pages==MAP_FAILED||!expect("shmem-vma",pages,12288,-EOPNOTSUPP)||munmap(pages,12288))return 13;
 return 0;
}

int pp_file_control_main(int argc,char **argv)
{
 const char *paths[]={"/file-store/policy-pages","/file-store/shared-pages"};
 for(auto *path:paths)if(backing_file(path,true,false))return 30;
 int result=pp_file_process_main(argc,argv);if(result)return result;
 for(unsigned i=0;i<2;i++)if(backing_file(paths[i],false,i))return 31;
 printf("file-backing,private,12288,1\nfile-backing,shared,12288,1\n");fflush(stdout);
 return 0;
}
