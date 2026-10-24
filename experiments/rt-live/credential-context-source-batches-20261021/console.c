// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/fsuid.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { checks++; if (!(x)) { fprintf(stderr,"group case %u check %u errno %d\n",index,checks,errno);return 1; } } while (0)
static int member(unsigned index) {
 unsigned checks=0;gid_t base=1000+4*index,allowed=base+1,excluded=base+3;
 gid_t input[]={base+2,allowed,base,allowed},groups[4]={0},sentinel[3]={999,999,999};
 CHECK(setgroups(4,input)==0);CHECK(setgid(4000+index)==0);CHECK(setuid(5000+index)==0);
 CHECK(getgroups(0,NULL)==4);CHECK(getgroups(4,groups)==4);
 CHECK(groups[0]==base&&groups[1]==allowed&&groups[2]==allowed&&groups[3]==base+2);
 errno=0;CHECK(getgroups(3,sentinel)==-1&&errno==EINVAL);CHECK(sentinel[0]==999&&sentinel[1]==999&&sentinel[2]==999);
 int fd=open("/tmp/rt-group-work/allowed",O_RDONLY);CHECK(fd>=0);char byte=0;CHECK(read(fd,&byte,1)==1&&byte=='g');CHECK(close(fd)==0);
 errno=0;CHECK(open("/tmp/rt-group-work/excluded",O_RDONLY)==-1&&errno==EACCES);
 CHECK(access("/tmp/rt-group-work/allowed",R_OK)==0);errno=0;CHECK(access("/tmp/rt-group-work/excluded",R_OK)==-1&&errno==EACCES);
 fd=open("/tmp/rt-group-work/owned",O_CREAT|O_EXCL|O_RDWR,0600);CHECK(fd>=0);CHECK(fchown(fd,(uid_t)-1,allowed)==0);
 struct stat st;CHECK(fstat(fd,&st)==0&&st.st_uid==5000+index&&st.st_gid==allowed);
 errno=0;CHECK(fchown(fd,(uid_t)-1,excluded)==-1&&errno==EPERM);CHECK(fstat(fd,&st)==0&&st.st_gid==allowed);
 errno=0;CHECK(setgroups(0,NULL)==-1&&errno==EPERM);CHECK(getgroups(4,groups)==4&&groups[0]==base&&groups[3]==base+2);
 errno=0;CHECK(setgid(excluded)==-1&&errno==EPERM);gid_t real,effective,saved;CHECK(getresgid(&real,&effective,&saved)==0&&real==4000+index&&effective==real&&saved==real);
 CHECK(setfsuid((uid_t)-1)==(int)(5000+index));CHECK(setfsuid(0)==(int)(5000+index));CHECK(setfsuid((uid_t)-1)==(int)(5000+index));
 CHECK(setfsgid((gid_t)-1)==(int)(4000+index));CHECK(setfsgid(0)==(int)(4000+index));CHECK(setfsgid((gid_t)-1)==(int)(4000+index));
 CHECK(unlink("/tmp/rt-group-work/owned")==0);CHECK(close(fd)==0);
 printf("%u,%u,0,%u,%u,4,2,13,1,1\n",index,checks,5000+index,allowed);return fflush(stdout)?2:0;
}
int main(void) {
 if(mkdir("/tmp/rt-group-work",0777)||chmod("/tmp/rt-group-work",0777))return 2;
 puts("case,checks,errors,uid,allowed_gid,group_count,duplicate_count,denied_read_errno,denied_chown_errno,denied_setgroups_errno");if(fflush(stdout))return 3;
 for(unsigned index=0;index<64;index++) {
  gid_t base=1000+4*index;const char *names[]={"/tmp/rt-group-work/allowed","/tmp/rt-group-work/excluded"};
  for(unsigned i=0;i<2;i++) {int fd=open(names[i],O_CREAT|O_EXCL|O_WRONLY,0640);if(fd<0||write(fd,"g",1)!=1||fchown(fd,0,base+1+2*i)||fchmod(fd,0640)||close(fd))return 4;}
  pid_t child=fork();if(child<0)return 5;if(!child)_exit(member(index));
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))return 6;
  for(unsigned i=0;i<2;i++)if(unlink(names[i]))return 7;
 }
 return rmdir("/tmp/rt-group-work")?8:0;
}
