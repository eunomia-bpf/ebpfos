// SPDX-License-Identifier: GPL-2.0-only
#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

// The report is ordinary CSV; cost rows are read by column name. Quoted
// descriptive fields elsewhere in the report do not shift numeric columns.
static std::vector<std::string> fields(const std::string &line) {
 std::vector<std::string> out;std::string cell;bool quoted=false;
 for(size_t i=0;i<line.size();++i){char c=line[i];
  if(c=='"'){
   if(quoted&&i+1<line.size()&&line[i+1]=='"'){cell+='"';++i;}
   else quoted=!quoted;
  }else if(c==','&&!quoted){out.push_back(cell);cell.clear();}
  else cell+=c;
 }
 out.push_back(cell);return out;
}
int main(int argc,char **argv){
 if(argc!=6)return 2;auto start=std::chrono::steady_clock::now();
 std::ifstream prior(argv[5]);std::string line;getline(prior,line);auto header=fields(line);
 auto column=[&](const char *name){auto it=std::find(header.begin(),header.end(),name);return size_t(it-header.begin());};
 size_t kind=column("kind"),overhead=column("future_overhead_ns"),jobs=column("future_selected_jobs");
 if(kind==header.size()||overhead==header.size()||jobs==header.size())return 3;
 unsigned long long allowance=0;unsigned prior_episodes=0;
 while(getline(prior,line)){auto row=fields(line);if(row.size()!=header.size())return 3;
  if(row[kind]!="qualification_decision"||std::stoull(row[jobs])==0)continue;
  allowance=std::max(allowance,std::stoull(row[overhead]));++prior_episodes;
 }
 if(!prior_episodes){std::cerr<<"no observed prior rollout cost\n";return 3;}
 std::ifstream input(argv[1]);getline(input,line);std::map<std::string,std::vector<unsigned long long>> costs;
 while(getline(input,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream row(line);std::string role,phase;unsigned block;unsigned long long ns;
  if(!(row>>role>>phase>>block>>ns))return 4;if(role=="calibration")costs[phase].push_back(ns);
 }
 for(auto phase:{"base","unchanged","proposal"})if(costs[phase].size()!=16)return 4;
 auto upper=[](auto v){std::sort(v.begin(),v.end());return v[v.size()/2];};
 auto a=upper(costs["base"]),b=upper(costs["unchanged"]),c=upper(costs["proposal"]);unsigned wins=0,controls=0;
 for(unsigned i=0;i<16;++i){wins+=costs["proposal"][i]*100<=costs["base"][i]*95;controls+=costs["proposal"][i]*100<=costs["unchanged"][i]*95;}
 auto selection=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
 auto qualification=std::stoull(argv[2])+selection,fee=qualification+allowance,history=std::stoull(argv[3]),horizon=std::stoull(argv[4]);
 auto credit=(std::min(a,b)>c?std::min(a,b)-c:0)*horizon;
 bool performance=c*100<=a*95&&c*100<=b*95&&wins>=12&&controls>=12;
 std::cout<<"keep_reuse,keep_history,performance,original_wins,unchanged_wins,original_ns,unchanged_ns,proposal_ns,reuse_fee_used_ns,history_fee_used_ns,credit_ns,future_jobs,selection_ns,qualification_fee_used_ns,rollout_allowance_ns,keep_without_rollout_allowance,prior_rollout_episodes\n"
 <<(performance&&credit>=fee)<<','<<(performance&&credit>=fee+history)<<','<<performance<<','<<wins<<','<<controls<<','<<a<<','<<b<<','<<c<<','<<fee<<','<<fee+history<<','<<credit<<','<<horizon<<','<<selection<<','<<qualification<<','<<allowance<<','<<(performance&&credit>=qualification)<<','<<prior_episodes<<'\n';return 0;
}
