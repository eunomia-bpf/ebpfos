// SPDX-License-Identifier: GPL-2.0-only
/* Ordinary unprivileged BusyBox filesystem users sharing inherited groups. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
static int fixture(const char *path,gid_t group,const char *text)
{
 int fd=open(path,O_CREAT|O_TRUNC|O_WRONLY|O_CLOEXEC,0640);if(fd<0)return 1;
 int error=dprintf(fd,"%s\n",text)<0||fchown(fd,0,group)||fchmod(fd,0640);close(fd);return error;
}
int main(void)
{
 const char *directory="/tmp/rt-credential-permissions";
 if((mkdir(directory,0755)&&errno!=EEXIST)||chmod(directory,0755))return 2;
 if((mkdir("/tmp/rt-credential-permissions/work",01777)&&errno!=EEXIST)||chmod("/tmp/rt-credential-permissions/work",01777))return 2;
 if(fixture("/tmp/rt-credential-permissions/primary",1000,"primary")||fixture("/tmp/rt-credential-permissions/supplementary",2000,"supplementary")||fixture("/tmp/rt-credential-permissions/denied",3000,"denied"))return 3;
 gid_t groups[]={2000,4000,6000};if(setgroups(3,groups))return 4;
 FILE *out=fopen("/output/credential-permissions.csv","w");if(!out)return 5;
 fputs("round,users,checks,errors\n",out);fflush(out);
 unsigned round=0;
 do {
  pid_t children[2];unsigned errors=0;
  for(unsigned user=0;user<2;++user){
   children[user]=fork();if(children[user]<0)return 6;
   if(!children[user]){
    if(setgid(1000)||setuid(1000+user))_exit(7);
    execl("/bin/busybox","busybox","sh","-ec",
     "d=/tmp/rt-credential-permissions; test -r $d/primary; "
     "test -r $d/supplementary; test ! -r $d/denied; "
     "test \"$(cat $d/primary)\" = primary; "
     "test \"$(cat $d/supplementary)\" = supplementary; "
     "if cat $d/denied >/dev/null 2>&1; then exit 8; fi; "
     "cat /proc/sys/kernel/pid_max >/dev/null; "
     "p=$d/work/owned-$$; trap 'rm -f \"$p\"' EXIT; "
     "echo retained >$p; chgrp 2000 $p; "
     "if chgrp 3000 $p 2>/dev/null; then exit 9; fi; "
     "test \"$(cat $p)\" = retained",(char*)NULL);
    _exit(127);
   }
  }
  for(unsigned user=0;user<2;++user){int status=0;if(waitpid(children[user],&status,0)!=children[user]||status)++errors;}
  fprintf(out,"%u,2,20,%u\n",round++,errors);fflush(out);if(errors)return 10;
 }while(access("/tmp/rt-background-stop",F_OK));
 fclose(out);return 0;
}
