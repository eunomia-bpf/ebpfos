// SPDX-License-Identifier: GPL-2.0-only
// Agent-authored pure policy; measured task-local trial and priced decision.
#define RT_SQLITE_CLIENT_LIBRARY
#include "policy-conflict/applications.cpp"
#include "task_view_trial.h"
#include <algorithm>
struct AgentShared {
 std::atomic<unsigned> sequence{0};
 unsigned units[2]{},future_index=0;int version=-1;Sample samples[2];
 unsigned long long select_ns[2]{},restore_ns[2]{};int selection[2]{},restore[2]{};
};
static unsigned long long median(std::vector<unsigned long long> v){std::sort(v.begin(),v.end());return v[v.size()/2];}
static int agent_child(unsigned g,unsigned subject,bool compiled,int backing,AgentShared *s,Channel *channels,rt_task_component_views &component,Loaded &parent){
 for(unsigned i=0;i<2;++i){::close(channels[i].command[1]);::close(channels[i].start[1]);::close(channels[i].report[0]);if(i!=g){::close(channels[i].command[0]);::close(channels[i].start[0]);::close(channels[i].report[1]);}}
 auto &channel=channels[g];if(setpgid(0,0))return 20;
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(g+1,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 21;
 for(unsigned v=0;v<2;++v)component.detach(v);close(parent);
 Loaded manager{};rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;
 if(compiled&&g==0){manager=load("/task-manager.o",nullptr,nullptr,"/output/worker-manager");if(manager.rc)return 22;if(rt_task_view_owner_init(&owner,manager.object))return 23;}
 unsigned role=g?1-subject:subject;char uri[128];snprintf(uri,sizeof(uri),"file:/proc/self/fd/%d?immutable=1",backing);
 auto warm=application(role,1,uri);if(warm.errors)return 24;
 std::ofstream("/output/warmup-g"+std::to_string(g)+".csv")<<"group,pid,role,queries,checksum,errors\n"<<g<<','<<getpid()<<','<<role<<','<<warm.queries<<','<<warm.checksum<<','<<warm.errors<<'\n';
 if(!send_token(channel.report[1],'R'))return 25;int errors=0;
 for(;;){char command=0;if(!receive_token(channel.command[0],command))return 26;if(command=='F')break;if(command!='C'&&command!='H')return 27;
  int rc=0;auto b=app_time();
  if(compiled&&g==0){if(command=='C'&&s->version>=0)rc=rt_task_view_trial_begin(&owner,manager.object,component.views.at(s->version));if(command=='H'&&!s->future_index)rc=rt_task_view_owner_choose(&owner,manager.object,s->version<0?-1:component.views.at(s->version));}
  auto e=app_time();s->selection[g]=rc;s->select_ns[g]=e-b;errors+=rc!=0;
  if(!send_token(channel.report[1],'S')||!expect_token(channel.start[0],'G'))return 28;
  auto sample=application(role,s->units[g],uri);sample.selection=rc;sample.errors+=rc!=0;s->samples[g]=sample;errors+=sample.errors;
  b=app_time();rc=0;if(compiled&&g==0&&command=='C'&&s->version>=0)rc=rt_task_view_trial_finish(&owner,manager.object,0);e=app_time();s->restore[g]=rc;s->restore_ns[g]=e-b;errors+=rc!=0;
  if(!send_token(channel.report[1],'D'))return 29;
 }
 auto b=app_time();int rc=compiled&&g==0?rt_task_view_owner_close(&owner,manager.object):0;auto e=app_time();errors+=rc!=0;
 std::ofstream("/output/final-g"+std::to_string(g)+".csv")<<"group,result,restore_ns,errors\n"<<g<<','<<rc<<','<<e-b<<','<<errors<<'\n';
 for(int fd:component.views)if(fd>=0)::close(fd);component.views.clear();close(manager);::close(backing);return errors;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;bool compiled=strcmp(argv[1],"native")!=0,counted=!strcmp(argv[1],"counted"),reverse=!strcmp(argv[2],"reverse");unsigned subject=!strcmp(argv[3],"lookup");
 const unsigned blocks=counted?2:32,remaining=256,future=counted?2:remaining;database_rows=16384;auto round_begin=app_time();int errors=0;
 Loaded manager{};rt_task_component_views component;unsigned long long graph_ns=0;
 if(compiled){auto b=app_time();manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;int rc=component.open(manager,"/task-components.json",counted,false,0,LoadContext::syscall);graph_ns=app_time()-b;std::ofstream("/output/open.csv")<<"result,elapsed_ns\n"<<rc<<','<<graph_ns<<'\n';if(rc||component.views.size()!=2)return 4;}
 int backing=open("/shared.db",O_RDONLY);if(backing<0)return 5;
 auto *s=new(mmap(nullptr,sizeof(AgentShared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))AgentShared{};s->units[0]=subject?100:8;s->units[1]=subject?8:100;
 Channel channels[2];for(auto &c:channels)if(pipe2(c.command,O_CLOEXEC)||pipe2(c.start,O_CLOEXEC)||pipe2(c.report,O_CLOEXEC))return 6;
 pid_t children[2];for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g])_exit(agent_child(g,subject,compiled,backing,s,channels,component,manager)?10:0);if(children[g]<0)return 7;}
 for(auto &c:channels){::close(c.command[0]);::close(c.start[0]);::close(c.report[1]);if(!expect_token(c.report[0],'R'))return 8;}
 ::close(backing);component.close_producers();
 std::ofstream groups("/output/groups.csv");groups<<"group,pid,role,compiled_selection\n";for(unsigned g=0;g<2;++g)groups<<g<<','<<children[g]<<','<<(g?1-subject:subject)<<','<<(compiled&&g==0)<<'\n';
 std::ofstream jobs("/output/jobs.csv"),requests("/output/requests.csv"),counts("/output/routing.csv"),pairs("/output/pairs.csv");
 jobs<<"stage,block,phase,group,pid,role,version,units,queries,begin_ns,end_ns,elapsed_ns,minor_faults,major_faults,checksum,cpu_begin,cpu_end,errors\n";
 requests<<"stage,block,phase,version,trial,selection_ns,selection_rc,rollback_ns,rollback_rc\n";counts<<"stage,block,phase,group,pid,slot,version,calls,expected\n";pairs<<"stage,block,phase,parent_wall_ns,overlap_ns\n";
 std::map<std::pair<unsigned,unsigned>,unsigned long long> prior;
 auto observe=[&](const char *stage,unsigned block,unsigned phase,bool emit){if(!counted)return;for(unsigned g=0;g<2;++g)for(auto &p:component.programs){struct Key{unsigned pid,slot;}key{(unsigned)children[g],p.slot};unsigned long long value=0;if(bpf_map_lookup_elem(component.counts,&key,&value)&&errno!=ENOENT)++errors;auto identity=std::make_pair(key.pid,key.slot);auto delta=value-prior[identity];prior[identity]=value;unsigned expected=compiled&&g==0&&s->version==int(p.version)?s->units[g]:0;if(emit){counts<<stage<<','<<block<<','<<phase<<','<<g<<','<<key.pid<<','<<key.slot<<','<<p.version<<','<<delta<<','<<expected<<'\n';errors+=delta!=expected;}}counts.flush();};
 observe("warmup",0,0,false);
 auto work=[&](const char *stage,unsigned block,unsigned phase,int version,bool horizon){
  s->version=version;s->sequence.fetch_add(1);s->future_index=block;
  for(auto &c:channels)if(!send_token(c.command[1],horizon?'H':'C'))return false;
  for(auto &c:channels)if(!expect_token(c.report[0],'S'))return false;
  auto b=app_time();for(auto &c:channels)if(!send_token(c.start[1],'G'))return false;for(auto &c:channels)if(!expect_token(c.report[0],'D'))return false;auto e=app_time();
  for(unsigned g=0;g<2;++g){auto &r=s->samples[g];unsigned role=g?1-subject:subject;unsigned long long sum=role?0:(unsigned long long)database_rows*(database_rows-1)/2*17+(unsigned long long)database_rows*3;if(role)for(unsigned i=0;i<s->units[g];++i)sum+=((i*7919U+37U)%database_rows)*17ULL+3;else sum*=s->units[g];errors+=r.errors||r.queries!=s->units[g]||r.checksum!=sum||r.cpu_begin!=int(g+1)||r.cpu_end!=int(g+1)||s->restore[g];
   jobs<<stage<<','<<block<<','<<phase<<','<<g<<','<<children[g]<<','<<role<<','<<(compiled&&g==0?version:-1)<<','<<s->units[g]<<','<<r.queries<<','<<r.begin<<','<<r.end<<','<<r.end-r.begin<<','<<r.faults<<','<<r.major<<','<<r.checksum<<','<<r.cpu_begin<<','<<r.cpu_end<<','<<r.errors<<'\n';}
  auto overlap=(long long)std::min(s->samples[0].end,s->samples[1].end)-(long long)std::max(s->samples[0].begin,s->samples[1].begin);pairs<<stage<<','<<block<<','<<phase<<','<<e-b<<','<<overlap<<'\n';errors+=overlap<=0;
  requests<<stage<<','<<block<<','<<phase<<','<<(compiled?version:-1)<<','<<(compiled&&!horizon&&version>=0)<<','<<s->select_ns[0]<<','<<s->selection[0]<<','<<s->restore_ns[0]<<','<<s->restore[0]<<'\n';jobs.flush();pairs.flush();requests.flush();observe(stage,block,phase,true);return true;
 };
 std::ofstream contrasts("/output/trial-contrasts.csv");contrasts<<"block,native_before_ns,native_after_ns,unchanged_ns,proposal_ns,reference_ns,saving_ns,ratio\n";std::vector<unsigned long long> candidate,reference,savings;unsigned wins=0;
 for(unsigned block=0;block<blocks;++block){unsigned long long elapsed[5]{};int revised_phase=((block+reverse)%2)?1:3;
  for(unsigned phase=0;phase<5;++phase){int version=phase%2?(int(phase)==revised_phase?1:0):-1;if(!work("trial",block,phase,version,false))return 9;elapsed[phase]=s->samples[0].end-s->samples[0].begin;}
  auto a=elapsed[revised_phase],before=elapsed[revised_phase-1],after=elapsed[revised_phase+1],original=elapsed[4-revised_phase],r=std::min({before,after,original});auto save=r>a?r-a:0;candidate.push_back(a);reference.push_back(r);savings.push_back(save);wins+=a*100<r*95;
  contrasts<<block<<','<<before<<','<<after<<','<<original<<','<<a<<','<<r<<','<<save<<','<<double(a)/r<<'\n';
 }
 auto qualification=app_time()-round_begin;auto saving=median(savings);bool faster=median(candidate)*100<median(reference)*95&&wins*4>=blocks*3;bool fits=(__uint128_t)saving*remaining>qualification;bool keep=compiled&&!counted&&!errors&&faster&&fits;
 std::ofstream("/output/decision.csv")<<"subject,compiled,counted,blocks,wins,median_proposal_ns,median_reference_ns,median_saving_ns,remaining_batches,guest_qualification_ns,faster,projected_cost_fits,keep,graph_setup_ns\n"<<subject<<','<<compiled<<','<<counted<<','<<blocks<<','<<wins<<','<<median(candidate)<<','<<median(reference)<<','<<saving<<','<<remaining<<','<<qualification<<','<<faster<<','<<fits<<','<<keep<<','<<graph_ns<<'\n';
 // Execute the complete predeclared remaining workload after the decision.
 for(unsigned n=0;n<future;++n)if(!work("future",n,0,keep?1:-1,true))return 10;
 for(auto &c:channels)if(!send_token(c.command[1],'F'))return 11;for(pid_t child:children){int status=0;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
#ifdef WK_SQLITE_POLICY_INPUTS
 std::ofstream inputs("/output/policy-inputs.csv");inputs<<"version,pid,slot,calls,read_errors,readonly_shared_maps\n";
 for(auto &p:component.programs)if(p.observer){int map=bpf_object__find_map_fd_by_name(p.observer,"inputs");if(map<0)return 12;struct Key{unsigned pid,slot;}key{},next{};struct Observations{unsigned long long calls,read_errors,readonly_shared_maps;}value{};bool first=true;while(!bpf_map_get_next_key(map,first?nullptr:&key,&next)){key=next;first=false;if(!bpf_map_lookup_elem(map,&key,&value))inputs<<p.version<<','<<key.pid<<','<<key.slot<<','<<value.calls<<','<<value.read_errors<<','<<value.readonly_shared_maps<<'\n';}}
#endif
 for(unsigned v=0;v<2;++v)component.detach(v);component.close_producers();std::ofstream released("/output/released.csv");released<<"version,function,program_id,live\n";for(auto &p:component.programs){int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(!live)break;usleep(1000);}released<<p.version<<','<<p.function<<','<<p.id<<','<<live<<'\n';errors+=live!=0;}
 close(manager);std::ofstream("/output/summary.csv")<<"errors,compiled,counted,subject,blocks,future_batches,graphs,round_ns\n"<<errors<<','<<compiled<<','<<counted<<','<<subject<<','<<blocks<<','<<future<<','<<component.programs.size()<<','<<app_time()-round_begin<<'\n';return errors?1:0;
}
