/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FILE_SNAPSHOT_FORK_H
#define RT_FILE_SNAPSHOT_FORK_H
// A copied inverse must neither write shared bytes nor release a parent's
// pinned descriptor. Each case has a private inode with two shared aliases.
template<class Check> static void split_snapshot_fork(unsigned group,Check check){
 std::ofstream receipts("/output/snapshot-fork-g"+std::to_string(group)+".csv");
 receipts<<"group,kind,child_pid,child_tid,result,expected,parent_fd_open,bytes_untouched,parent_restore,repair_used,aliases_restored,status,pass\n";
 for(unsigned kind=0;kind<3;++kind){
  int fd=memfd_create("snapshot-fork",MFD_CLOEXEC);check(0,"snapshotfork-file",fd>=0,1);if(fd<0)return;
  check(0,"snapshotfork-size",ftruncate(fd,4096),0);
  auto *a=(unsigned char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  auto *b=(unsigned char*)mmap(nullptr,4096,PROT_READ,MAP_SHARED,fd,0);
  check(0,"snapshotfork-aliases",a!=MAP_FAILED&&b!=MAP_FAILED,1);if(a==MAP_FAILED||b==MAP_FAILED)return;
  memset(a,0x5a,4096);
  int pin=fcntl(fd,F_DUPFD_CLOEXEC,0);check(0,"snapshotfork-repair-pin",pin>=0,1);if(pin<0)return;
  // Reserve/release the lowest free number immediately before capture. No FD
  // allocation intervenes; a duplicate of this same OFD can repair the old bug.
  int protected_fd=fcntl(fd,F_DUPFD_CLOEXEC,0);check(0,"snapshotfork-hole",protected_fd>=0,1);if(protected_fd<0)return;
  ::close(protected_fd);
  rt_file_snapshot snapshot;check(0,"snapshotfork-capture",snapshot.capture(fd,4096),0);
  memset(a,0x33,4096);int channel[2];if(pipe2(channel,O_CLOEXEC))return;
  pid_t child=syscall(SYS_clone,CLONE_FILES|SIGCHLD,0,0,0,0);
  if(!child){
   long result=0;
   if(kind==0)result=snapshot.restore();
   else if(kind==1)snapshot.~rt_file_snapshot();
   else{rt_file_snapshot fresh;result=fresh.capture(fd,4096);if(!result)result=fresh.restore();}
   long values[2]={result,syscall(SYS_gettid)};
   _exit(write(channel[1],values,sizeof(values))==sizeof(values)?0:113);
  }
  int status=0;bool reaped=child>0&&waitpid(child,&status,0)==child;
  check(0,"snapshotfork-child-reaped",reaped&&WIFEXITED(status)&&!WEXITSTATUS(status),1);
  long values[2]={-999,-1};check(0,"snapshotfork-result-read",read(channel[0],values,sizeof(values)),sizeof(values));
  int expected=kind==0?-EXDEV:0;check(0,"snapshotfork-child-result",values[0],expected);
  bool open=fcntl(protected_fd,F_GETFD)>=0;check(0,"snapshotfork-parent-fd-kept",open,1);
  unsigned char changed[4096];memset(changed,0x33,sizeof(changed));
  bool untouched=!memcmp(a,changed,4096)&&!memcmp(b,changed,4096);check(0,"snapshotfork-child-keeps-bytes",untouched,1);
  int restored=snapshot.restore();check(0,"snapshotfork-parent-restore",restored,0);
  bool repaired=false;if(!open){check(0,"snapshotfork-diagnostic-repair",dup3(pin,protected_fd,O_CLOEXEC)==protected_fd,1);repaired=true;check(0,"snapshotfork-parent-retry",snapshot.restore(),0);}
  unsigned char original[4096];memset(original,0x5a,sizeof(original));
  bool aliases=!memcmp(a,original,4096)&&!memcmp(b,original,4096);check(0,"snapshotfork-parent-restores-aliases",aliases,1);
  bool ok=values[0]==expected&&open&&untouched&&!restored&&aliases&&reaped&&WIFEXITED(status)&&!WEXITSTATUS(status);
  receipts<<group<<','<<(kind==0?"copied-restore":kind==1?"copied-destroy":"fresh-snapshot")<<','<<child<<','<<values[1]<<','<<values[0]<<','<<expected<<','<<open<<','<<untouched<<','<<restored<<','<<repaired<<','<<aliases<<','<<status<<','<<ok<<'\n';receipts.flush();
  for(int c:channel)::close(c);::close(pin);munmap(a,4096);munmap(b,4096);::close(fd);
 }
}
#endif
