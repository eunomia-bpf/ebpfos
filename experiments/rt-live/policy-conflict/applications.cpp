// SPDX-License-Identifier: GPL-2.0-only
// Two unmodified SQLite clients of one immutable database. All selection,
// synchronization and measurement live outside the ordinary kernel call path.
#define main rt_ondemand_unused_main
#include "../ondemand_switch.cpp"
#undef main
#include "../task_components.h"
#include <sqlite3.h>
#include <atomic>
#include <sched.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>

static unsigned database_rows=131072;
struct Sample {
 unsigned long long begin=0,end=0,checksum=0,queries=0;
 long faults=0,major=0;int errors=0,cpu_begin=-1,cpu_end=-1,selection=0;
};
struct Control {
 std::atomic<unsigned> command{0},selected[2]{{0},{0}},done[2]{{0},{0}};
 int version[2]{-1,-1};unsigned units[2]{1,16};Sample result[2];
};
struct Channel {int command[2],start[2],report[2];};
static bool send_token(int fd,char token){
 ssize_t n;do{n=write(fd,&token,1);}while(n<0&&errno==EINTR);return n==1;
}
static bool receive_token(int fd,char &token){
 ssize_t n;do{n=read(fd,&token,1);}while(n<0&&errno==EINTR);return n==1;
}
static bool expect_token(int fd,char expected){char token=0;return receive_token(fd,token)&&token==expected;}
static unsigned long long app_time(){
 timespec t{};if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(70);
 return (unsigned long long)t.tv_sec*1000000000ULL+t.tv_nsec;
}
static int execute(sqlite3 *db,const char *sql){
 char *error=nullptr;int rc=sqlite3_exec(db,sql,nullptr,nullptr,&error);
 if(rc!=SQLITE_OK)fprintf(stderr,"sqlite rc=%d sql=%s error=%s\n",rc,sql,error?error:sqlite3_errmsg(db));
 sqlite3_free(error);return rc==SQLITE_OK?0:1;
}
static sqlite3 *open_database(const char *uri){
 sqlite3 *db=nullptr;
 if(sqlite3_open_v2(uri,&db,SQLITE_OPEN_READONLY|SQLITE_OPEN_URI,"unix-none")!=SQLITE_OK)return nullptr;
 if(execute(db,"PRAGMA cache_size=-64; PRAGMA mmap_size=1073741824;")){sqlite3_close(db);return nullptr;}
 return db;
}
static int query(sqlite3 *db,unsigned group,unsigned key,unsigned long long &checksum){
 sqlite3_stmt *q=nullptr;int errors=0;
 const char *sql=group?"SELECT v FROM data WHERE id=?1":"SELECT sum(v),count(*) FROM data";
 if(sqlite3_prepare_v2(db,sql,-1,&q,nullptr)!=SQLITE_OK)return 1;
 if(group&&sqlite3_bind_int(q,1,key)!=SQLITE_OK)++errors;
 if(sqlite3_step(q)!=SQLITE_ROW)++errors;
 else {
  auto value=sqlite3_column_int64(q,0);
  auto expected=group?(unsigned long long)key*17+3:
   (unsigned long long)database_rows*(database_rows-1)/2*17+(unsigned long long)database_rows*3;
  if(value!=(sqlite3_int64)expected)++errors;
  if(!group&&sqlite3_column_int64(q,1)!=database_rows)++errors;
  checksum+=value;
 }
 if(sqlite3_step(q)!=SQLITE_DONE)++errors;
 if(sqlite3_finalize(q)!=SQLITE_OK)++errors;
 return errors;
}
static Sample application(unsigned group,unsigned units,const char *uri){
 Sample result{};rusage before{},after{};getrusage(RUSAGE_SELF,&before);
 result.cpu_begin=sched_getcpu();result.begin=app_time();
 // Each unit is a complete connection/query/close request. The scan processes
 // every record; the lookup is a one-shot indexed request, not a persistent DB
 // server. Both applications use the same unmodified system SQLite library.
 for(unsigned i=0;i<units;++i){
  sqlite3 *db=open_database(uri);if(!db){++result.errors;break;}
  result.errors+=query(db,group,(i*7919U+37U)%database_rows,result.checksum);
  if(sqlite3_close(db)!=SQLITE_OK)++result.errors;
  ++result.queries;
 }
 result.end=app_time();result.cpu_end=sched_getcpu();getrusage(RUSAGE_SELF,&after);
 result.faults=after.ru_minflt-before.ru_minflt;result.major=after.ru_majflt-before.ru_majflt;
 return result;
}
static int compatibility(unsigned g,int backing,const char *uri,bool native,Loaded &manager,int *views){
 std::ofstream out("/output/g"+std::to_string(g)+"-compatibility.csv");
 out<<"group,property,result,expected,pass\n";int errors=0;
 auto check=[&](const char *name,long value,long expected){bool pass=value==expected;
  out<<g<<','<<name<<','<<value<<','<<expected<<','<<pass<<'\n';errors+=!pass;};
 int fd=open("/shared.db",O_RDONLY);struct stat a{},b{};
 check("shared-file-stat",fstat(backing,&a),0);check("path-stat",fstat(fd,&b),0);
 check("same-inode",a.st_ino==b.st_ino&&a.st_dev==b.st_dev,1);
 check("readonly-file",fcntl(backing,F_GETFL)&O_ACCMODE,O_RDONLY);::close(fd);
 if(!native)check("select-initial",rt_task_view_select(manager.object,views[g?0:1]),0);
 auto *alias=(const char*)mmap(nullptr,8192,PROT_READ,MAP_SHARED,backing,0);
 check("alias-mapped",alias!=MAP_FAILED,1);
 sqlite3 *db=open_database(uri);check("sqlite-open",db!=nullptr,1);unsigned long long sum=0;
 if(db)check("initial-query",query(db,g,37,sum),0);
 if(!native){
  check("refuse-invalid-selector",rt_task_view_select(manager.object,999999),-EBADF);
  // No successful selection masks the failed request before this fresh open.
  sqlite3 *probe=open_database(uri);check("after-refusal-open",probe!=nullptr,1);
  if(probe){check("after-refusal-query",query(probe,g,37,sum),0);check("after-refusal-close",sqlite3_close(probe),SQLITE_OK);}
  check("switch-with-live-mapping",rt_task_view_select(manager.object,views[g?1:0]),0);
 }
 if(alias!=MAP_FAILED){
  check("retained-file-bytes",!memcmp(alias,"SQLite format 3",15),1);
  check("split-protection",mprotect((void*)(alias+4096),4096,PROT_NONE),0);
  check("restore-protection",mprotect((void*)(alias+4096),4096,PROT_READ),0);
  check("retained-alias-after-switch",!memcmp(alias,"SQLite format 3",15),1);
  check("unmap-after-switch",munmap((void*)alias,8192),0);
 }
 if(db){check("retained-sqlite-query",query(db,g,37,sum),0);check("retained-close",sqlite3_close(db),SQLITE_OK);}
 if(!native)check("restore-native",rt_task_view_select(manager.object,-1),0);
 return errors;
}
static int run_child(unsigned g,int backing,Control *s,Channel *channels,bool native,bool functional,bool warm,int *views,Loaded &parent){
 for(unsigned i=0;i<2;++i){
  ::close(channels[i].command[1]);::close(channels[i].start[1]);::close(channels[i].report[0]);
  if(i!=g){::close(channels[i].command[0]);::close(channels[i].start[0]);::close(channels[i].report[1]);}
 }
 auto &channel=channels[g];
 setpgid(0,0);close(parent);Loaded manager{};
 if(!native){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g));if(manager.rc)return 21;}
 char uri[128];snprintf(uri,sizeof(uri),"file:/proc/self/fd/%d?immutable=1",backing);
 int errors=functional?compatibility(g,backing,uri,native,manager,views):0;
 if(warm){
  // Initialize the library identically under native Linux before comparing
  // policies. Otherwise only the first cell pays SQLite's global startup.
  auto sample=application(g,1,uri);errors+=sample.errors;
  std::ofstream out("/output/g"+std::to_string(g)+"-warmup.csv");
  out<<"group,native,queries,checksum,errors\n"<<g<<",1,"<<sample.queries<<','<<sample.checksum<<','<<sample.errors<<'\n';
 }
 if(!send_token(channel.report[1],'R'))return 22;
 for(;;){
  char command=0;if(!receive_token(channel.command[0],command))return 23;
  if(command=='F')break;
  if(command!='C')return 24;
  unsigned sequence=s->command.load();int v=s->version[g];
  int rc=native?0:rt_task_view_select(manager.object,v<0?-1:views[v]);
  unsigned block=(sequence-1)/(native?1:5);
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1+((g+block)%2),&cpus);
  errors+=sched_setaffinity(0,sizeof(cpus),&cpus)!=0;
  s->selected[g].store(sequence);
  if(!send_token(channel.report[1],'S')||!expect_token(channel.start[0],'G'))return 25;
  Sample result=application(g,s->units[g],uri);result.selection=rc;result.errors+=rc!=0;
  s->result[g]=result;s->done[g].store(sequence);
  if(!send_token(channel.report[1],'D'))return 26;
 }
 if(!native){errors+=rt_task_view_select(manager.object,-1)!=0;for(unsigned v=0;v<2;++v)::close(views[v]);}
 close(manager);::close(backing);
 ::close(channel.command[0]);::close(channel.start[0]);::close(channel.report[1]);return errors;
}
#ifndef RT_SQLITE_CLIENT_LIBRARY
int main(int argc,char **argv){
 if(argc!=5&&argc!=6)return 2;
 if(argc==6)database_rows=strtoul(argv[5],nullptr,10);
 if(!database_rows||database_rows>(1U<<24))return 2;
 bool native=!strcmp(argv[1],"native"),calibrate=!strcmp(argv[2],"calibrate"),functional=!strcmp(argv[2],"functional");
 unsigned scan_units=calibrate?1:8,point_units=calibrate?16:strtoul(argv[3],nullptr,10),blocks=calibrate?1:strtoul(argv[4],nullptr,10);
 if(!point_units||point_units>4096||!blocks||blocks>32)return 3;
 int errors=0;Loaded manager{};rt_task_component_views component;int views[2]={-1,-1};
 if(!native){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 4;
  int rc=component.open(manager,"/task-components.json",functional,false,0,LoadContext::syscall);
  if(rc){std::ofstream("/output/load-error")<<rc;return 5;}if(component.views.size()!=2)return 6;
  for(unsigned i=0;i<2;++i)views[i]=component.views[i];
 }
 std::ofstream("/output/sqlite-version.txt")<<sqlite3_libversion()<<'\n'<<sqlite3_sourceid()<<'\n';
 int backing=open("/shared.db",O_RDONLY);if(backing<0)return 7;
 auto *s=new(mmap(nullptr,sizeof(Control),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))Control{};
 Channel channels[2];for(auto &c:channels)if(pipe2(c.command,O_CLOEXEC)||pipe2(c.start,O_CLOEXEC)||pipe2(c.report,O_CLOEXEC))return 8;
 pid_t children[2];for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g])_exit(run_child(g,backing,s,channels,native,functional,!calibrate&&!functional,views,manager)?10:0);if(children[g]<0)return 8;}
 for(auto &c:channels){::close(c.command[0]);::close(c.start[0]);::close(c.report[1]);}
 for(auto &c:channels)if(!expect_token(c.report[0],'R'))return 9;
 std::ofstream groups("/output/groups.csv");groups<<"group,pid,pgid,pass\n";
 for(unsigned g=0;g<2;++g){int pgid=getpgid(children[g]);bool pass=pgid==children[g];
  groups<<g<<','<<children[g]<<','<<pgid<<','<<pass<<'\n';errors+=!pass;
 }
 component.close_producers();::close(backing);
 std::map<std::pair<unsigned,unsigned>,unsigned long long> prior_counts;
 std::ofstream cell_counts("/output/observed-cells.csv");
 cell_counts<<"block,cell,sequence,group,pid,version,slot,calls\n";
 auto observed=[&](unsigned block,const char *cell,unsigned sequence,bool emit){
  if(!functional||component.counts<0)return;
  struct Key{unsigned pid,slot;} key{};
  for(unsigned g=0;g<2;++g)for(auto &p:component.programs){
   key={static_cast<unsigned>(children[g]),p.slot};unsigned long long value=0;
   if(bpf_map_lookup_elem(component.counts,&key,&value)&&errno!=ENOENT){++errors;continue;}
   auto identity=std::make_pair(key.pid,key.slot);auto delta=value-prior_counts[identity];prior_counts[identity]=value;
   if(emit)cell_counts<<block<<','<<cell<<','<<sequence<<','<<g<<','<<key.pid<<','<<p.version<<','<<p.slot<<','<<delta<<'\n';
  }
  cell_counts.flush();
 };
 observed(0,"before-jobs",0,false);
 struct Cell{const char *name;int v[2];};Cell cells[]={{"native",{-1,-1}},{"unchanged",{0,0}},{"eager",{1,1}},{"per-process",{1,0}},{"reverse",{0,1}}};
 std::ofstream samples("/output/applications.csv");samples<<"block,cell,sequence,group,pid,version,units,queries,begin_ns,end_ns,elapsed_ns,minor_faults,major_faults,checksum,cpu_begin,cpu_end,selection,errors\n";
 std::ofstream pairs("/output/pairs.csv");pairs<<"block,cell,sequence,parent_begin_ns,parent_end_ns,makespan_ns,overlap_ns,errors\n";
 unsigned seq=0;
 for(unsigned block=0;block<blocks;++block){unsigned count=native?1:5;
  for(unsigned order=0;order<count;++order){auto &cell=cells[native?0:(order+block)%5];++seq;
   for(unsigned g=0;g<2;++g){s->version[g]=cell.v[g];s->units[g]=g?point_units:scan_units;}
   s->command.store(seq);
   for(auto &c:channels)if(!send_token(c.command[1],'C'))return 11;
   for(unsigned g=0;g<2;++g)if(!expect_token(channels[g].report[0],'S')||s->selected[g].load()!=seq)return 11;
   auto begin=app_time();
   for(auto &c:channels)if(!send_token(c.start[1],'G'))return 12;
   for(unsigned g=0;g<2;++g)if(!expect_token(channels[g].report[0],'D')||s->done[g].load()!=seq)return 12;
   auto end=app_time();
   int row_errors=0;for(unsigned g=0;g<2;++g){auto &r=s->result[g];row_errors+=r.errors;
    samples<<block<<','<<cell.name<<','<<seq<<','<<g<<','<<children[g]<<','<<cell.v[g]<<','<<s->units[g]<<','<<r.queries<<','<<r.begin<<','<<r.end<<','<<r.end-r.begin<<','<<r.faults<<','<<r.major<<','<<r.checksum<<','<<r.cpu_begin<<','<<r.cpu_end<<','<<r.selection<<','<<r.errors<<'\n';
   }
   auto overlap=(long long)std::min(s->result[0].end,s->result[1].end)-(long long)std::max(s->result[0].begin,s->result[1].begin);
   pairs<<block<<','<<cell.name<<','<<seq<<','<<begin<<','<<end<<','<<end-begin<<','<<overlap<<','<<row_errors<<'\n';errors+=row_errors;
   observed(block,cell.name,seq,true);
   samples.flush();pairs.flush();
  }
 }
 for(auto &c:channels)if(!send_token(c.command[1],'F'))++errors;
 for(auto pid:children){int status=0;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 for(auto &c:channels){::close(c.command[1]);::close(c.start[1]);::close(c.report[0]);}
 for(unsigned v=0;v<2;++v)component.detach(v);
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";
 if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(component.counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';}}
 close(manager);std::ofstream released("/output/released.csv");released<<"program_id,released\n";
 for(auto &p:component.programs){int alive=-1;for(unsigned n=0;n<5000;++n){alive=component.alive(p);if(!alive)break;usleep(1000);}released<<p.id<<','<<(alive==0)<<'\n';errors+=alive!=0;}
 munmap(s,sizeof(*s));std::ofstream("/output/summary.csv")<<"errors,groups,exports,versions,blocks,point_units,scan_units,observed\n"<<errors<<",2,1,"<<(native?0:2)<<','<<blocks<<','<<point_units<<','<<scan_units<<','<<functional<<'\n';return errors?1:0;
}
#endif
