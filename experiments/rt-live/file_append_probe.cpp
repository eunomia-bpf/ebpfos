// SPDX-License-Identifier: GPL-2.0-only
// Cold inverse diagnostic; this does not witness compiled entry execution.
#include "file_snapshot.h"
#include <sys/syscall.h>
#include <sys/wait.h>
#include <cstdio>
int main(){
 int errors=0;FILE *out=fopen("/output/append-probe.csv","w");if(!out)return 2;
 fprintf(out,"kind,result,expected,pass\n");
 auto check=[&](const char *kind,long result,long expected){bool ok=result==expected;fprintf(out,"%s,%ld,%ld,%d\n",kind,result,expected,ok);errors+=!ok;};
 int fd=syscall(SYS_memfd_create,"append-inverse",0);if(fd<0)return 3;
 std::vector<unsigned char> bytes(16384,65);if(pwrite(fd,bytes.data(),bytes.size(),0)!=16384)return 4;
 if(lseek(fd,64,SEEK_SET)!=64)return 5;
 rt_file_snapshot snapshot;check("capture",snapshot.capture(fd,16384),0);
 unsigned char changed=66;if(pwrite(fd,&changed,1,0)!=1)return 6;
 pid_t peer=fork();if(!peer){int flags=fcntl(fd,F_GETFL);_exit(flags<0||fcntl(fd,F_SETFL,flags|O_APPEND)?1:0);}
 int status=0;check("peer-reaped",peer>0&&waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status),1);
 check("shared-append",!!(fcntl(fd,F_GETFL)&O_APPEND),1);
 check("inverse-refuses-append",snapshot.restore(),-EOPNOTSUPP);
 check("no-completed-prefix",snapshot.restored(),0);
 struct stat st{};check("stat",fstat(fd,&st),0);check("no-appended-bytes",st.st_size,16384);
 unsigned char actual=0;check("read",pread(fd,&actual,1,0),1);check("refusal-keeps-input",actual,66);
 check("cursor-preserved",lseek(fd,0,SEEK_CUR),64);
 // A failed old inverse can claim completion after appending; retain its
 // counterexample without pretending that it supports successful recovery.
 if(!errors){int flags=fcntl(fd,F_GETFL);check("clear-append",fcntl(fd,F_SETFL,flags&~O_APPEND),0);
  check("retry",snapshot.restore(),0);check("complete-prefix",snapshot.restored(),16384);
  check("restored-byte-read",pread(fd,&actual,1,0),1);check("restored-byte",actual,65);
  check("final-stat",fstat(fd,&st),0);check("final-size",st.st_size,16384);check("final-cursor",lseek(fd,0,SEEK_CUR),64);
 }
 fclose(out);::close(fd);return errors?1:0;
}
