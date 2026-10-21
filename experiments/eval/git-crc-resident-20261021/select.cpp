// SPDX-License-Identifier: GPL-2.0-only
#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
int main(int argc,char **argv){
 if(argc!=5)return 2;auto start=std::chrono::steady_clock::now();std::ifstream input(argv[1]);std::string line;getline(input,line);std::map<std::string,std::vector<unsigned long long>> costs;
 while(getline(input,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream row(line);std::string role,phase;unsigned block;unsigned long long ns;if(!(row>>role>>phase>>block>>ns))return 3;if(role=="calibration")costs[phase].push_back(ns);}
 for(auto phase:{"base","unchanged","proposal"})if(costs[phase].size()!=32)return 4;
 auto upper=[](auto v){std::sort(v.begin(),v.end());return v[v.size()/2];};auto a=upper(costs["base"]),b=upper(costs["unchanged"]),c=upper(costs["proposal"]);unsigned wins=0,controls=0;
 for(unsigned i=0;i<32;++i){wins+=costs["proposal"][i]*100<=costs["base"][i]*95;controls+=costs["proposal"][i]*100<=costs["unchanged"][i]*95;}
 auto selection=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();auto fee=std::stoull(argv[2])+selection,history=std::stoull(argv[3]),horizon=std::stoull(argv[4]);auto credit=(std::min(a,b)>c?std::min(a,b)-c:0)*horizon;bool performance=c*100<=a*95&&c*100<=b*95&&wins>=24&&controls>=24;
 std::cout<<"keep_reuse,keep_history,performance,original_wins,unchanged_wins,original_ns,unchanged_ns,proposal_ns,reuse_fee_used_ns,history_fee_used_ns,credit_ns,future_jobs,selection_ns\n"<<(performance&&credit>=fee)<<','<<(performance&&credit>=fee+history)<<','<<performance<<','<<wins<<','<<controls<<','<<a<<','<<b<<','<<c<<','<<fee<<','<<fee+history<<','<<credit<<','<<horizon<<','<<selection<<'\n';return 0;
}
