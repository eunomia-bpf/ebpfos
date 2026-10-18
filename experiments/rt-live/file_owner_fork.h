/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FILE_OWNER_FORK_H
#define RT_FILE_OWNER_FORK_H
// Exercise private code-journal ownership with a real shared descriptor table.
// Diagnostic repair pins/dup3 restore a stolen fd only after recording the loss;
// the fixed owner rejects the foreign task before any select or close.
template<class Check> static void split_owner_fork(unsigned group,bool compiled,
 bpf_object *manager,rt_task_view_owner *owner,Check check){
 std::ofstream receipts("/output/owner-fork-g"+std::to_string(group)+".csv");
 receipts<<"group,kind,parent_tid,child_pid,child_tid,result,expected,parent_fd_open,parent_rollback,repair_used,status,pass\n";
 for(unsigned kind=0;kind<3;++kind){
  if(kind==1)check(0,"ownerfork-parent-begin",compiled?rt_task_view_trial_begin(owner,manager,owner->current):0,0);
  int protected_fd=compiled?(kind==1?owner->previous:owner->current):-1;
  int pinned=compiled?fcntl(protected_fd,F_DUPFD_CLOEXEC,0):-1;
  check(0,"ownerfork-parent-pin",compiled?pinned>=0:1,1);
  if(compiled&&pinned<0)return;
  int channel[2];int piped=pipe2(channel,O_CLOEXEC);check(0,"ownerfork-channel",piped,0);if(piped){if(pinned>=0)::close(pinned);return;}
  pid_t child=syscall(SYS_clone,CLONE_FILES|SIGCHLD,0,0,0,0);
  if(!child){
   long values[2]={0,syscall(SYS_gettid)};
   if(compiled){auto copy=*owner;
    if(kind==0)values[0]=rt_task_view_owner_close(&copy,manager);
    else if(kind==1)values[0]=rt_task_view_trial_finish(&copy,manager,1);
    else{rt_task_view_owner fresh=RT_TASK_VIEW_OWNER_INITIALIZER;
     int rc=rt_task_view_owner_init(&fresh,manager);
     if(!rc)rc=rt_task_view_owner_choose(&fresh,manager,owner->current);
     if(!rc)rc=rt_task_view_owner_close(&fresh,manager);values[0]=rc;}
   }else values[0]=kind<2?-EXDEV:0;
   _exit(write(channel[1],values,sizeof(values))==sizeof(values)?0:112);
  }
  int status=0;bool reaped=child>0&&waitpid(child,&status,0)==child;
  check(0,"ownerfork-child-reaped",reaped&&WIFEXITED(status)&&!WEXITSTATUS(status),1);
  long values[2]={-999,-1};check(0,"ownerfork-result-read",read(channel[0],values,sizeof(values)),sizeof(values));
  int expected=kind<2?-EXDEV:0;check(0,kind<2?"ownerfork-copied-owner-refused":"ownerfork-fresh-owner",values[0],expected);
  bool open=compiled?fcntl(protected_fd,F_GETFD)>=0:true;check(0,"ownerfork-parent-fd-kept",open,1);
  bool repaired=false;
  // Preserve the first actual failed rollback before repairing the diagnostic.
  int rollback=kind==1&&compiled?rt_task_view_trial_finish(owner,manager,0):0;
  check(0,"ownerfork-parent-rollback",rollback,0);
  if(!open){check(0,"ownerfork-diagnostic-repair",dup3(pinned,protected_fd,O_CLOEXEC)==protected_fd,1);repaired=true;}
  if(kind==1&&rollback)check(0,"ownerfork-parent-recovered",rt_task_view_trial_finish(owner,manager,0),0);
  bool ok=values[0]==expected&&open&&!rollback&&reaped&&WIFEXITED(status)&&!WEXITSTATUS(status);
  receipts<<group<<','<<(kind==0?"copied-close":kind==1?"copied-commit":"fresh-owner")<<','<<syscall(SYS_gettid)<<','<<child<<','<<values[1]<<','<<values[0]<<','<<expected<<','<<open<<','<<rollback<<','<<repaired<<','<<status<<','<<ok<<'\n';receipts.flush();
  for(int fd:channel)::close(fd);if(pinned>=0)::close(pinned);
 }
}
#endif
