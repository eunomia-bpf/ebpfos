#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { GROUPS = 4097, FILES = 4096, DEPTH = 16, CALLS = 8192 };
static char path_suffix[256];
static void fail(const char *what) { perror(what); exit(100); }
static void mkdir_owned(const char *path, gid_t group) {
  if (mkdir(path,0750) && errno!=EEXIST) fail(path);
  if (chown(path,0,group) || chmod(path,0750)) fail("directory ownership");
}
static void setup(void) {
  if (mkdir("/fixtures",0755) && errno!=EEXIST) fail("fixtures");
  path_suffix[0]=0;
  for (int i=0;i<DEPTH;i++) { char part[16];snprintf(part,sizeof(part),"d%02d/",i);strcat(path_suffix,part); }
  for (int which=0;which<3;which++) {
    const char *name=which==0?"hot":which==1?"last":"denied";
    gid_t gid=which==0?0:which==1?4096:5000;
    char path[512];snprintf(path,sizeof(path),"/fixtures/%s",name);mkdir_owned(path,gid);
    for (int i=0;i<DEPTH;i++) {
      char part[16];snprintf(part,sizeof(part),"/d%02d",i);strcat(path,part);mkdir_owned(path,gid);
    }
    for (int i=0;i<FILES;i++) {
      char file[600];snprintf(file,sizeof(file),"%s/f%04d",path,i);
      int fd=open(file,O_CREAT|O_TRUNC|O_WRONLY,0640);if(fd<0)fail(file);
      uint64_t value=0x5123aeed90000000ULL+(unsigned)i;
      if(write(fd,&value,sizeof(value))!=sizeof(value)||fchown(fd,0,gid)||fchmod(fd,0640)||close(fd))fail("fixture file");
    }
  }
  FILE *list=fopen("/paths.txt","w");if(!list)fail("paths");
  for(int i=0;i<FILES;i++)fprintf(list,"%sf%04d\n",path_suffix,i);
  if(fclose(list))fail("paths close");
}
static uint64_t now(void) {
  struct timespec ts;clockid_t id=CLOCK_MONOTONIC_RAW;
  const char *clock=getenv("RT_MEASURE_CLOCK");if(clock&&!strcmp(clock,"CLOCK_MONOTONIC"))id=CLOCK_MONOTONIC;
  if(clock_gettime(id,&ts))fail("clock");return (uint64_t)ts.tv_sec*1000000000+ts.tv_nsec;
}
static void child(const char *kind) {
  gid_t ids[GROUPS];int n=getgroups(GROUPS,ids);
  if(getuid()!=1000||geteuid()!=1000||getgid()!=1000||n!=GROUPS)exit(101);
  for(int i=0;i<GROUPS;i++)if(ids[i]!=(gid_t)i)exit(102);
  char denied[512];snprintf(denied,sizeof(denied),"/fixtures/denied/%sf0000",path_suffix);
  errno=0;if(!access(denied,R_OK)||errno!=EACCES)exit(103);
  if(!strcmp(kind,"cost")) {
    char file[512];snprintf(file,sizeof(file),"/fixtures/hot/%sf0000",path_suffix);
    uint64_t start=now();for(int i=0;i<CALLS;i++)if(access(file,R_OK))exit(104);
    printf("COST %d %llu\n",CALLS,(unsigned long long)(now()-start));exit(0);
  }
  const char *base=!strcmp(kind,"hot")?"/fixtures/hot":"/fixtures/last";
  execl("/ld.so","/ld.so","--library-path","/","/tar","--numeric-owner","--format=ustar","--mtime=@1","-cf","-","-C",base,
        "--no-recursion","-T","/paths.txt",(char *)0);fail("tar exec");
}
int main(int argc,char **argv) {
  if(argc==7) {setup();argv[0]="/function-measure-real";execv(argv[0],argv);fail("measure exec");}
  for(int i=0;i<DEPTH;i++){char part[16];snprintf(part,sizeof(part),"d%02d/",i);strcat(path_suffix,part);}
  if(argc==3&&!strcmp(argv[1],"child")){child(argv[2]);return 105;}
  if(argc!=2 || (strcmp(argv[1],"hot")&&strcmp(argv[1],"last")&&strcmp(argv[1],"cost")))return 2;
  char groups[32768];size_t used=0;
  for(int i=0;i<GROUPS;i++)used+=snprintf(groups+used,sizeof(groups)-used,"%s%d",i?",":"",i);
  int pipefd[2];if(pipe(pipefd))fail("pipe");pid_t pid=fork();if(pid<0)fail("fork");
  if(!pid){close(pipefd[0]);if(dup2(pipefd[1],1)<0)fail("stdout");close(pipefd[1]);
    execl("/ld.so","/ld.so","--library-path","/","/setpriv","--reuid=1000","--regid=1000","--groups",groups,"--",
          "/group-flow","child",argv[1],(char *)0);fail("setpriv exec");}
  close(pipefd[1]);uint64_t hash=1469598103934665603ULL,bytes=0;unsigned char buffer[32768];ssize_t n;
  while((n=read(pipefd[0],buffer,sizeof(buffer)))>0){
    bytes+=(uint64_t)n;
    if(!strcmp(argv[1],"cost")){if(write(1,buffer,n)!=n)fail("cost output");}
    else for(ssize_t i=0;i<n;i++)hash=(hash^buffer[i])*1099511628211ULL;
  }
  if(n<0||close(pipefd[0]))fail("archive read");int status;
  if(waitpid(pid,&status,0)!=pid||status)return 106;
  if(strcmp(argv[1],"cost"))printf("TAR %s %llu %016llx\n",argv[1],(unsigned long long)bytes,(unsigned long long)hash);
  return 0;
}
