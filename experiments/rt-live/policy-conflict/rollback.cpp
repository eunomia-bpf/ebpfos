// SPDX-License-Identifier: GPL-2.0-only
// Reuse the exact SQLite clients; add only cold task-local trial ownership.
#define RT_SQLITE_CLIENT_LIBRARY
#include "applications.cpp"
#include "../task_view_trial.h"
#include "../task_view_effects.h"
static constexpr unsigned phases=11,history_capacity=4096;
struct RollbackControl {
 std::atomic<unsigned> request{0},stop{0},history_size{0},overflow{0};
 Sample history[history_capacity],subject[phases],checkpoint[phases];
 unsigned long long action_begin[phases]{},action_end[phases]{};
 int version[phases]{},current[phases]{},previous[phases]{},active[phases]{};
 unsigned progress[phases]{};
};
static const char *phase_name(unsigned p){
 static const char *names[]={"baseline","closed-candidate","trial-eager","rollback-refused","rollback-retry","trial-native","rollback-from-native","second-eager-trial","commit-eager","restore-native","retained-state"};return names[p];
}
static int expected_version(unsigned p){return p==0||p==1||p==4||p==6?0:p==2||p==3||p==7||p==8?1:-1;}
static Loaded write_only_manager(){
 Loaded out;out.object=bpf_object__open_file("/task-manager.o",nullptr);out.rc=libbpf_get_error(out.object);if(out.rc)return out;
 auto *map=bpf_object__find_map_by_name(out.object,"task_requests");
 out.rc=bpf_map__set_map_flags(map,bpf_map__map_flags(map)|BPF_F_WRONLY);if(out.rc)return out;
 auto *program=bpf_object__find_program_by_name(out.object,"task_control");
 out.rc=bpf_program__set_flags(program,BPF_F_SLEEPABLE);if(out.rc)return out;
 std::vector<char> log(16<<20);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,1);
 out.rc=bpf_object__load(out.object);std::ofstream("/output/write-only-manager.log")<<log.data();
 std::ofstream("/output/write-only-manager.csv")<<"map_flags,load_rc\n"<<bpf_map__map_flags(map)<<','<<out.rc<<'\n';
 if(!out.rc)out.fd=bpf_program__fd(program);return out;
}
// Deliberate pre-journal control: a failed reply hides a successful selection.
// Borrow the old descriptor;do not close or retire its actual owner's lease.
static int late_journal_control(rt_task_view_owner &copy,bpf_object *manager,int candidate){
 int incoming=fcntl(candidate,F_DUPFD_CLOEXEC,0);if(incoming<0)return -errno;
 int rc=rt_task_view_select(manager,incoming);if(rc){::close(incoming);return rc;}
 copy.previous=copy.current;copy.current=incoming;copy.active=1;return 0;
}
// The preceding close implementation: no pending journal if the reply is lost.
static int unjournaled_close_control(rt_task_view_owner &copy,bpf_object *manager){
 int rc=rt_task_view_select(manager,-1);if(rc)return rc;
 if(copy.current>=0)::close(copy.current);
 copy.current=copy.previous=-1;copy.initialized=0;return 0;
}
// An inherited open-file description shares f_pos even when journals are copied.
struct CursorEffect {
 int fd,undo_calls=0;
 static int apply(void *argument){auto &c=*(CursorEffect*)argument;return lseek(c.fd,4096,SEEK_CUR)<0?-errno:0;}
 static int undo(void *argument){auto &c=*(CursorEffect*)argument;++c.undo_calls;return lseek(c.fd,-4096,SEEK_CUR)<0?-errno:0;}
};
// Real per-mm VMA effects on two aliases of the shared database inode.
// Their users remain quiescent until recovery;the peer has its own mappings.
struct AliasEffects {
 char *aliases[2];unsigned applied=0,cursor=0,undo_calls[2]{};
 bool fail_apply=false,fail_undo=false;std::ofstream log;
 AliasEffects(int backing):log("/output/alias-effects-"+std::to_string(getpid())+".csv"){
  log<<"operation,alias,result,error,applied,cursor\n";
  for(auto &a:aliases)a=(char*)mmap(nullptr,12288,PROT_READ,MAP_SHARED,backing,0);
 }
 int protect(const char *op,unsigned i,bool restore,bool misaligned=false){
  errno=0;int rc=mprotect(aliases[i]+4096+(misaligned?1:0),4096,restore?PROT_READ:PROT_NONE);int error=errno;
  log<<op<<','<<i<<','<<rc<<','<<error<<','<<applied<<','<<cursor<<'\n';log.flush();return rc?-error:0;
 }
 int permission(unsigned i){
  std::ifstream in("/proc/self/maps");std::string line;unsigned long a,b,target=(unsigned long)(aliases[i]+4096);char mode[5];
  while(std::getline(in,line))if(sscanf(line.c_str(),"%lx-%lx %4s",&a,&b,mode)==3&&a<=target&&target<b)return mode[0]=='r';return -1;
 }
 static int apply(void *argument){auto &c=*(AliasEffects*)argument;c.applied=c.cursor=0;c.undo_calls[0]=c.undo_calls[1]=0;
  for(unsigned i=0;i<2;++i){int rc=c.protect("apply",i,false,c.fail_apply&&i==1);if(rc)return rc;++c.applied;}return 0;
 }
 static int undo(void *argument){auto &c=*(AliasEffects*)argument;
  while(c.cursor<c.applied){unsigned i=c.cursor;++c.undo_calls[i];int rc=c.protect("undo",i,true,c.fail_undo&&i==1);if(rc)return rc;++c.cursor;}return 0;
 }
};
static int rollback_child(unsigned g,int backing,RollbackControl *s,Channel *channels,bool native,int *views,Loaded &parent,rt_task_component_views &component){
 for(unsigned i=0;i<2;++i){
  ::close(channels[i].command[1]);::close(channels[i].start[1]);::close(channels[i].report[0]);
  if(i!=g){::close(channels[i].command[0]);::close(channels[i].start[0]);::close(channels[i].report[1]);}
 }
 auto &channel=channels[g];setpgid(0,0);close(parent);
 // Inherited observer descriptors must not become hidden graph leases.
 for(unsigned v=0;v<2;++v)component.detach(v);
 Loaded manager{},blocked{},write_only{};
 if(!native){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g));if(manager.rc)return 20;
  if(g){blocked=load("/task-manager.o",nullptr,nullptr,"/output/blocked-manager");if(blocked.rc)return 21;write_only=write_only_manager();if(write_only.rc)return 33;}}
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(g+1,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 22;
 std::ofstream checks("/output/g"+std::to_string(g)+"-checks.csv");checks<<"group,phase,property,result,expected,pass\n";int errors=0;
 auto check=[&](unsigned phase,const char *property,long actual,long want){checks<<g<<','<<phase<<','<<property<<','<<actual<<','<<want<<','<<(actual==want)<<'\n';errors+=actual!=want;};
 char uri[128];snprintf(uri,sizeof(uri),"file:/proc/self/fd/%d?immutable=1",backing);
 auto *alias=(const char*)mmap(nullptr,8192,PROT_READ,MAP_SHARED,backing,0);if(alias==MAP_FAILED)return 23;
 sqlite3 *db=open_database(uri);if(!db)return 24;unsigned long long retained=0;
 check(99,"initial-retained-query",query(db,g,37,retained),0);
 struct stat a{},b{};int path=open("/shared.db",O_RDONLY);check(99,"backing-stat",fstat(backing,&a),0);check(99,"path-stat",fstat(path,&b),0);::close(path);
 check(99,"same-inode",a.st_ino==b.st_ino&&a.st_dev==b.st_dev,1);check(99,"readonly",fcntl(backing,F_GETFL)&O_ACCMODE,O_RDONLY);
 rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;int eager=-1,invalid=-1;
 rt_task_view_effect_trial effect=RT_TASK_VIEW_EFFECT_TRIAL_INITIALIZER;AliasEffects graph(backing);
 for(unsigned i=0;i<2;++i){check(99,"effect-alias-mapped",graph.aliases[i]!=MAP_FAILED,1);check(99,"effect-alias-header",!memcmp(graph.aliases[i],"SQLite format 3",15),1);}

 if(!native){
  check(99,"initialize-owner",rt_task_view_owner_init(&owner,manager.object),0);
  check(99,"double-init-refused",rt_task_view_owner_init(&owner,manager.object),-EBUSY);
  check(99,"inactive-finish-refused",rt_task_view_trial_finish(&owner,manager.object,0),-EINVAL);
  check(99,"choose-initial",rt_task_view_owner_choose(&owner,manager.object,views[g?0:1]),0);
  if(g){eager=fcntl(views[1],F_DUPFD_CLOEXEC,0);if(eager<0)return 25;invalid=dup(views[1]);if(invalid<0)return 26;::close(invalid);}
  else for(unsigned v=0;v<2;++v)::close(views[v]);
 }
 if(!send_token(channel.report[1],'R')||!expect_token(channel.start[0],'G'))return 27;
 if(!g){
  unsigned acknowledged=0;
  auto work=[&](){auto r=application(0,1,uri);unsigned n=s->history_size.load();if(n<history_capacity){s->history[n]=r;s->history_size.store(n+1);}else ++s->overflow;errors+=r.errors;return r;};
  while(!s->stop.load()){
   work();unsigned requested=s->request.load();
   if(requested!=acknowledged){
    auto r=work();unsigned p=requested-1;s->checkpoint[p]=r;s->progress[p]=s->history_size.load();
    check(p,"peer-retained-query",query(db,0,37,retained),0);check(p,"peer-retained-alias",!memcmp(alias,"SQLite format 3",15),1);
    acknowledged=requested;if(!send_token(channel.report[1],'P'))return 28;
   }
  }
 }else{
  for(unsigned p=0;p<phases;++p){
   if(!expect_token(channel.command[0],'C'))return 29;
   s->action_begin[p]=app_time();
   if(p==7)for(int keep=0;keep<2;++keep){
    int pipefd[2];if(pipe2(pipefd,O_CLOEXEC))return 34;
    int duplicate=fcntl(backing,F_DUPFD_CLOEXEC,0);if(duplicate<0)return 35;
    CursorEffect cursor{duplicate};
    check(p,"cursor-set-origin",lseek(backing,8192,SEEK_SET),8192);
    check(p,"cursor-begin",native?CursorEffect::apply(&cursor):rt_task_view_effect_begin(&effect,&owner,manager.object,eager,CursorEffect::apply,CursorEffect::undo,&cursor),0);
    check(p,"cursor-shared-alias-after-apply",lseek(backing,0,SEEK_CUR),12288);
    pid_t child=fork();if(child<0)return 36;
    if(!child){
     ::close(pipefd[0]);struct Packet{int result,active,undo_calls;}packet{};
     packet.result=native?0:rt_task_view_effect_finish(&effect,manager.object,keep);
     packet.active=effect.active;packet.undo_calls=cursor.undo_calls;
     ssize_t n=write(pipefd[1],&packet,sizeof(packet));_exit(n==sizeof(packet)?0:1);
    }
    ::close(pipefd[1]);int status=0;check(p,"cursor-child-reaped",waitpid(child,&status,0),child);check(p,"cursor-child-exit",WIFEXITED(status)?WEXITSTATUS(status):-1,0);
    struct Packet{int result,active,undo_calls;}packet{};check(p,"cursor-child-receipt",read(pipefd[0],&packet,sizeof(packet)),sizeof(packet));::close(pipefd[0]);
    if(!native){check(p,keep?"fork-commit-refused":"fork-undo-refused",packet.result,-EXDEV);check(p,"fork-journal-still-pending",packet.active,1);check(p,"fork-no-inverse",packet.undo_calls,0);check(p,"fork-parent-leases-live",fcntl(owner.current,F_GETFD)>=0&&fcntl(owner.previous,F_GETFD)>=0,1);}
    check(p,"cursor-shared-alias-after-child",lseek(backing,0,SEEK_CUR),12288);
    check(p,"cursor-parent-rollback",native?CursorEffect::undo(&cursor):rt_task_view_effect_finish(&effect,manager.object,0),0);
    check(p,"cursor-shared-alias-restored",lseek(backing,0,SEEK_CUR),8192);check(p,"cursor-parent-inverse-once",cursor.undo_calls,1);
    // Repair only the test cursor after recording any preceding-header failure.
    // Subsequent SQLite/alias checks must still run and retain their failures.
    check(p,"cursor-reset-after-observation",lseek(backing,8192,SEEK_SET),8192);::close(duplicate);
   }
   if(!native){
    switch(p){
    case 1:{int current=owner.current;check(p,"closed-candidate",rt_task_view_trial_begin(&owner,manager.object,invalid),-EBADF);check(p,"current-unchanged",owner.current,current);check(p,"no-pending-trial",owner.active,0);
     auto read_count=[&](unsigned slot){struct Key{unsigned pid,slot;}key{(unsigned)getpid(),slot};unsigned long long value=0;if(component.counts>=0&&bpf_map_lookup_elem(component.counts,&key,&value)&&errno!=ENOENT)++errors;return value;};
     auto probe=[&](const char *label){unsigned long long before[2]={read_count(0),read_count(RT_TASK_EXPORTS)};auto r=application(1,1,uri);check(p,label,r.errors,0);if(component.counts>=0){check(p,"lost-reply-old-root-calls",read_count(0)-before[0],0);check(p,"lost-reply-eager-root-calls",read_count(RT_TASK_EXPORTS)-before[1],1);}};
     auto late=owner;check(p,"late-journal-reply-failure",late_journal_control(late,write_only.object,eager),-EPERM);
     check(p,"late-journal-missing-pending",late.active,0);probe("late-journal-query");
     check(p,"control-restore-old",rt_task_view_select(manager.object,owner.current),0);
     check(p,"armed-journal-reply-failure",rt_task_view_effect_begin(&effect,&owner,write_only.object,eager,AliasEffects::apply,AliasEffects::undo,&graph),-EPERM);
     check(p,"lost-reply-no-effects",graph.applied,0);check(p,"lost-reply-effect-commit-refused",rt_task_view_effect_finish(&effect,manager.object,1),-EOWNERDEAD);
     check(p,"lost-reply-pending",owner.active,1);check(p,"lost-reply-backup",owner.previous,current);
     check(p,"unknown-selection-not-committable",rt_task_view_trial_finish(&owner,manager.object,1),-EOWNERDEAD);
     probe("armed-journal-query");check(p,"lost-reply-recover",rt_task_view_effect_finish(&effect,manager.object,0),0);check(p,"lost-reply-no-inverse",graph.undo_calls[0]+graph.undo_calls[1],0);
     check(p,"old-owner-restored",owner.current,current);break;}
    case 2:check(p,"begin-eager",rt_task_view_effect_begin(&effect,&owner,manager.object,eager,AliasEffects::apply,AliasEffects::undo,&graph),0);
     check(p,"effect-apply-prefix",graph.applied,2);for(unsigned i=0;i<2;++i)check(p,"effect-protected",graph.permission(i),0);
     for(unsigned v=0;v<2;++v)::close(views[v]);break;
    case 3:{
     int current=owner.current,previous=owner.previous;
     graph.fail_undo=true;
     check(p,"partial-effect-undo-refused",rt_task_view_effect_finish(&effect,manager.object,0),-EINVAL);
     check(p,"partial-effect-undo-prefix",graph.cursor,1);check(p,"first-effect-restored",graph.permission(0),1);check(p,"second-effect-pending",graph.permission(1),0);
     check(p,"effect-failure-blocks-commit",rt_task_view_effect_finish(&effect,manager.object,1),-EOWNERDEAD);
     check(p,"effect-failure-keeps-both-leases",fcntl(current,F_GETFD)>=0&&fcntl(previous,F_GETFD)>=0,1);
     graph.fail_undo=false;
     int map=bpf_object__find_map_fd_by_name(blocked.object,"task_requests");
     check(p,"freeze-private-request-map",bpf_map_freeze(map),0);
     check(p,"rollback-transport-refused",rt_task_view_effect_finish(&effect,blocked.object,0),-EPERM);
     check(p,"effect-undo-completed-before-selection",graph.cursor,2);
     check(p,"effect-undo-first-once",graph.undo_calls[0],1);check(p,"effect-undo-second-retried",graph.undo_calls[1],2);
     check(p,"effect-journal-pending",effect.active,1);check(p,"completed-inverse-retained",effect.undone,1);
     for(unsigned i=0;i<2;++i)check(p,"effect-restored-before-selection",graph.permission(i),1);
     check(p,"current-lease-retained",owner.current,current);check(p,"backup-lease-retained",owner.previous,previous);
     check(p,"backup-fd-live",fcntl(previous,F_GETFD)>=0,1);check(p,"current-fd-live",fcntl(current,F_GETFD)>=0,1);
     check(p,"recovery-pending",owner.active,1);
     check(p,"failed-rollback-not-committable",rt_task_view_trial_finish(&owner,manager.object,1),-EOWNERDEAD);
     check(p,"nested-trial-refused",rt_task_view_trial_begin(&owner,manager.object,-1),-EBUSY);
     check(p,"pending-close-refused",rt_task_view_owner_close(&owner,manager.object),-EBUSY);break;
    }
    case 4:check(p,"retry-rollback",rt_task_view_effect_finish(&effect,manager.object,0),0);
     check(p,"effect-journal-retired",effect.active,0);check(p,"effect-no-replayed-inverse-first",graph.undo_calls[0],1);check(p,"effect-no-replayed-inverse-second",graph.undo_calls[1],2);break;
    case 5:check(p,"begin-native",rt_task_view_trial_begin(&owner,manager.object,-1),0);break;
    case 6:check(p,"rollback-native",rt_task_view_trial_finish(&owner,manager.object,0),0);break;
    case 7:
     graph.fail_apply=true;
     check(p,"partial-effect-apply-refused",rt_task_view_effect_begin(&effect,&owner,manager.object,eager,AliasEffects::apply,AliasEffects::undo,&graph),-EINVAL);
     check(p,"partial-effect-apply-prefix",graph.applied,1);check(p,"partial-apply-blocks-commit",rt_task_view_effect_finish(&effect,manager.object,1),-EOWNERDEAD);
     check(p,"partial-apply-rollback",rt_task_view_effect_finish(&effect,manager.object,0),0);
     check(p,"partial-apply-inverse-once",graph.undo_calls[0],1);check(p,"unapplied-effect-not-undone",graph.undo_calls[1],0);
     for(unsigned i=0;i<2;++i)check(p,"partial-apply-restored",graph.permission(i),1);
     graph.fail_apply=false;check(p,"second-eager-trial",rt_task_view_effect_begin(&effect,&owner,manager.object,eager,AliasEffects::apply,AliasEffects::undo,&graph),0);break;
    case 8:{
     check(p,"commit-eager",rt_task_view_effect_finish(&effect,manager.object,1),0);
     check(p,"effect-commit-idle",effect.active,0);check(p,"effect-commit-no-inverse",graph.undo_calls[0]+graph.undo_calls[1],0);
     for(unsigned i=0;i<2;++i)check(p,"effect-commit-keeps-protection",graph.permission(i),0);
     check(p,"explicit-later-graph-restoration",AliasEffects::undo(&graph),0);
     auto read_count=[&](unsigned slot){struct Key{unsigned pid,slot;}key{(unsigned)getpid(),slot};unsigned long long value=0;if(component.counts>=0&&bpf_map_lookup_elem(component.counts,&key,&value)&&errno!=ENOENT)++errors;return value;};
     auto probe=[&](const char *label,int version){unsigned long long before[2]={read_count(0),read_count(RT_TASK_EXPORTS)};auto r=application(1,1,uri);check(p,label,r.errors,0);if(component.counts>=0){check(p,"close-probe-old-root-calls",read_count(0)-before[0],version==0);check(p,"close-probe-eager-root-calls",read_count(RT_TASK_EXPORTS)-before[1],version==1);}};
     auto late=owner;late.current=fcntl(owner.current,F_DUPFD_CLOEXEC,0);
     check(p,"legacy-close-private-lease",late.current>=0,1);
     check(p,"legacy-close-reply-failure",unjournaled_close_control(late,write_only.object),-EPERM);
     check(p,"legacy-close-reports-idle",late.active,0);
     check(p,"legacy-close-still-initialized",!!late.initialized,1);
     probe("legacy-close-native-query",-1);if(late.current>=0)::close(late.current);
     check(p,"restore-before-close-trial",rt_task_view_select(manager.object,owner.current),0);
     int previous=owner.current;
     check(p,"close-reply-failure",rt_task_view_owner_close(&owner,write_only.object),-EPERM);
     check(p,"close-recovery-pending",owner.active,1);
     check(p,"close-still-initialized",!!owner.initialized,1);
     check(p,"close-native-candidate",owner.current,-1);
     check(p,"close-backup-retained",owner.previous,previous);
     check(p,"close-backup-fd-live",fcntl(previous,F_GETFD)>=0,1);
     check(p,"close-unknown-not-committable",rt_task_view_trial_finish(&owner,manager.object,1),-EOWNERDEAD);
     check(p,"close-pending-retry-refused",rt_task_view_owner_close(&owner,manager.object),-EBUSY);
     probe("pending-close-native-query",-1);
     check(p,"close-recovery-refused",rt_task_view_trial_finish(&owner,blocked.object,0),-EPERM);
     check(p,"close-backup-after-refusal",owner.previous,previous);
     check(p,"close-pending-after-refusal",owner.active,1);
     probe("refused-recovery-native-query",-1);
     check(p,"close-recovery-retry",rt_task_view_trial_finish(&owner,manager.object,0),0);
     check(p,"close-recovered-owner",owner.current,previous);
     check(p,"close-recovered-idle",owner.active,0);
     probe("recovered-close-eager-query",1);break;
    }
    case 9:check(p,"close-to-native",rt_task_view_owner_close(&owner,manager.object),0);
     check(p,"closed-owner-uninitialized",owner.initialized,0);
     check(p,"reinitialize-after-close",rt_task_view_owner_init(&owner,manager.object),0);break;
    }
   }
   s->action_end[p]=app_time();s->version[p]=native?-1:expected_version(p);
   s->current[p]=owner.current;s->previous[p]=owner.previous;s->active[p]=owner.active;
   if(!send_token(channel.report[1],'S')||!expect_token(channel.start[0],'G'))return 30;
   s->subject[p]=application(1,16,uri);errors+=s->subject[p].errors;
   check(p,"retained-query",query(db,1,37,retained),0);check(p,"retained-alias",!memcmp(alias,"SQLite format 3",15),1);
   check(p,"split-alias",mprotect((void*)(alias+4096),4096,PROT_NONE),0);
   check(p,"restore-alias",mprotect((void*)(alias+4096),4096,PROT_READ),0);
   if(!send_token(channel.report[1],'D'))return 31;
  }
  if(!expect_token(channel.command[0],'F'))return 32;
 }
 for(unsigned i=0;i<2;++i){check(100,"effect-final-readable",graph.permission(i),1);check(100,"effect-final-unmap",munmap(graph.aliases[i],12288),0);}
 check(100,"retained-close",sqlite3_close(db),SQLITE_OK);check(100,"retained-unmap",munmap((void*)alias,8192),0);
 if(!native){check(100,"owner-close",rt_task_view_owner_close(&owner,manager.object),0);if(eager>=0)::close(eager);}
 close(write_only);close(blocked);close(manager);if(component.counts>=0)::close(component.counts);::close(backing);checks.flush();
 return errors;
}
int main(int argc,char **argv){
 if(argc!=3)return 2;bool native=!strcmp(argv[1],"native"),observed=!strcmp(argv[2],"observed");database_rows=16384;
 Loaded manager{};rt_task_component_views component;int views[2]={-1,-1};
 if(!native){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  int rc=component.open(manager,"/task-components.json",observed,false,0,LoadContext::syscall);if(rc)return 4;
  for(unsigned v=0;v<2;++v)views[v]=component.views[v];}
 int backing=open("/shared.db",O_RDONLY);if(backing<0)return 5;
 auto *storage=mmap(nullptr,sizeof(RollbackControl),3,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(storage==MAP_FAILED)return 6;
 auto *s=new(storage)RollbackControl{};Channel channels[2];for(auto &c:channels)if(pipe2(c.command,O_CLOEXEC)||pipe2(c.start,O_CLOEXEC)||pipe2(c.report,O_CLOEXEC))return 7;
 pid_t children[2];for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g])_exit(rollback_child(g,backing,s,channels,native,views,manager,component)?10:0);if(children[g]<0)return 8;}
 for(auto &c:channels){::close(c.command[0]);::close(c.start[0]);::close(c.report[1]);}
 for(auto &c:channels)if(!expect_token(c.report[0],'R'))return 9;
 int errors=0;std::ofstream groups("/output/groups.csv");groups<<"group,pid,pgid,pass\n";
 for(unsigned g=0;g<2;++g){int pgid=getpgid(children[g]);groups<<g<<','<<children[g]<<','<<pgid<<','<<(pgid==children[g])<<'\n';errors+=pgid!=children[g];}
 component.close_producers();::close(backing);
 std::ofstream cells("/output/phases.csv"),counts("/output/routing.csv"),leases("/output/leases.csv");
 cells<<"phase,name,version,begin_ns,end_ns,action_begin_ns,action_end_ns,subject_begin_ns,subject_end_ns,subject_checksum,subject_queries,subject_errors,subject_cpu_begin,subject_cpu_end,peer_begin_ns,peer_end_ns,peer_checksum,peer_errors,peer_cpu_begin,peer_cpu_end,peer_progress,current_fd,previous_fd,active\n";
 counts<<"phase,group,version,slot,calls\n";leases<<"phase,version,program_id,alive,expected,pass\n";
 auto read_count=[&](unsigned g,unsigned slot){struct Key{unsigned pid,slot;}key{(unsigned)children[g],slot};unsigned long long value=0;if(component.counts>=0&&bpf_map_lookup_elem(component.counts,&key,&value)&&errno!=ENOENT)++errors;return value;};
 auto lease_check=[&](unsigned phase){if(native||observed)return;for(auto &p:component.programs){int alive=component.alive(p);int want=p.version==0&&phase>=8?0:1;if(!want)for(unsigned i=0;alive>0&&i<5000;++i){usleep(1000);alive=component.alive(p);}leases<<phase<<','<<p.version<<','<<p.id<<','<<alive<<','<<want<<','<<(alive==want)<<'\n';errors+=alive!=want;}};
 for(auto &c:channels)if(!send_token(c.start[1],'G'))return 10;
 for(unsigned p=0;p<phases;++p){
  auto begin=app_time();if(!send_token(channels[1].command[1],'C')||!expect_token(channels[1].report[0],'S'))return 11;
  std::vector<unsigned long long> before;for(auto &program:component.programs)before.push_back(read_count(1,program.slot));
  s->request.store(p+1);if(!send_token(channels[1].start[1],'G')||!expect_token(channels[1].report[0],'D')||!expect_token(channels[0].report[0],'P'))return 12;
  auto end=app_time();auto &a=s->subject[p];auto &b=s->checkpoint[p];errors+=a.errors+b.errors;
  if(b.begin<begin||b.end>end||s->progress[p]==0)++errors;
  cells<<p<<','<<phase_name(p)<<','<<s->version[p]<<','<<begin<<','<<end<<','<<s->action_begin[p]<<','<<s->action_end[p]<<','<<a.begin<<','<<a.end<<','<<a.checksum<<','<<a.queries<<','<<a.errors<<','<<a.cpu_begin<<','<<a.cpu_end<<','<<b.begin<<','<<b.end<<','<<b.checksum<<','<<b.errors<<','<<b.cpu_begin<<','<<b.cpu_end<<','<<s->progress[p]<<','<<s->current[p]<<','<<s->previous[p]<<','<<s->active[p]<<'\n';cells.flush();
  if(observed&&!native){unsigned i=0;for(auto &program:component.programs){auto calls=read_count(1,program.slot)-before[i++];counts<<p<<",1,"<<program.version<<','<<program.slot<<','<<calls<<'\n';errors+=calls!=(s->version[p]==(int)program.version?16:0);}}
  lease_check(p);
 }
 if(!send_token(channels[1].command[1],'F'))return 13;int status=0;if(waitpid(children[1],&status,0)!=children[1]||!WIFEXITED(status)||WEXITSTATUS(status))++errors;
 lease_check(11);s->stop.store(1);if(waitpid(children[0],&status,0)!=children[0]||!WIFEXITED(status)||WEXITSTATUS(status))++errors;
 std::ofstream history("/output/peer-jobs.csv");history<<"index,begin_ns,end_ns,queries,checksum,errors,cpu_begin,cpu_end\n";
 unsigned n=s->history_size.load();for(unsigned i=0;i<n;++i){auto &r=s->history[i];history<<i<<','<<r.begin<<','<<r.end<<','<<r.queries<<','<<r.checksum<<','<<r.errors<<','<<r.cpu_begin<<','<<r.cpu_end<<'\n';errors+=r.errors;}
 std::ofstream overlap("/output/switch-overlap.csv");overlap<<"phase,peer_jobs_overlapping,required,pass\n";
 for(unsigned p=0;p<phases;++p){unsigned hits=0;for(unsigned i=0;i<n;++i)hits+=s->history[i].begin<s->action_end[p]&&s->history[i].end>s->action_begin[p];bool required=!native&&(p==2||p==4||p==5||p==6||p==7||p==8||p==9);overlap<<p<<','<<hits<<','<<required<<','<<(!required||hits>0)<<'\n';errors+=required&&!hits;}
 if(observed&&!native)for(auto &program:component.programs){auto value=read_count(0,program.slot);counts<<"99,0,"<<program.version<<','<<program.slot<<','<<value<<'\n';errors+=program.version==0?value!=0:value<n;}
 errors+=s->overflow.load()!=0;
 for(unsigned v=0;v<2;++v)component.detach(v);
 std::ofstream released("/output/released.csv");released<<"program_id,released\n";
 for(auto &p:component.programs){int alive=-1;for(unsigned i=0;i<5000;++i){alive=component.alive(p);if(!alive)break;usleep(1000);}released<<p.id<<','<<(alive==0)<<'\n';errors+=alive!=0;}
 close(manager);munmap(s,sizeof(*s));std::ofstream("/output/summary.csv")<<"errors,phases,peer_jobs,observed,native\n"<<errors<<','<<phases<<','<<n<<','<<observed<<','<<native<<'\n';return errors?1:0;
}
