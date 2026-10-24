// SPDX-License-Identifier: GPL-2.0-only
#include <algorithm>
#include <chrono>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
using u64=unsigned long long;
int main(int argc,char **argv){
 if(argc!=6)return 2;auto begin=std::chrono::steady_clock::now();std::ifstream in(argv[1]);std::string line;getline(in,line);std::map<unsigned,std::map<unsigned,u64>> costs;
 while(getline(in,line)){std::replace(line.begin(),line.end(),',',' ');std::istringstream row(line);std::string stage;unsigned bytes,arm,block,ordinal,jobs;u64 elapsed,cpu,job;
  if(!(row>>stage>>bytes>>arm>>block>>ordinal>>elapsed>>jobs>>cpu>>job))return 3;
  if(stage=="calibration"&&(bytes!=1048576||jobs!=16||arm>2||!costs[arm].emplace(block,job).second))return 3;
 }
 for(unsigned arm=0;arm<3;++arm)if(costs[arm].size()!=32)return 3;
 auto upper=[](auto rows){std::vector<u64> values;for(auto row:rows)values.push_back(row.second);std::sort(values.begin(),values.end());return values[16];};
 u64 original=upper(costs[0]),unchanged=upper(costs[1]),proposal=upper(costs[2]);unsigned wins=0,controls=0;
 for(unsigned block=0;block<32;++block){wins+=(__uint128_t)costs[2].at(block)*100<=(__uint128_t)costs[0].at(block)*95;controls+=(__uint128_t)costs[2].at(block)*100<=(__uint128_t)costs[1].at(block)*95;}
 u64 selection=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count(),qualification=std::stoull(argv[2])+selection,history=std::stoull(argv[3]),horizon=std::stoull(argv[4]),allowance=std::stoull(argv[5]),fee=qualification+allowance;
 u64 reference=std::min(original,unchanged),credit=(reference>proposal?reference-proposal:0)*horizon;bool performance=(__uint128_t)proposal*100<=(__uint128_t)original*95&&(__uint128_t)proposal*100<=(__uint128_t)unchanged*95&&wins>=24&&controls>=24;
 std::cout<<"keep_local,keep_history,performance,original_wins,unchanged_wins,original_ns,unchanged_ns,proposal_ns,local_fee_ns,history_fee_ns,credit_ns,future_jobs,selection_ns,qualification_fee_ns,rollout_allowance_ns\n"<<(performance&&credit>=fee)<<','<<(performance&&credit>=fee+history)<<','<<performance<<','<<wins<<','<<controls<<','<<original<<','<<unchanged<<','<<proposal<<','<<fee<<','<<fee+history<<','<<credit<<','<<horizon<<','<<selection<<','<<qualification<<','<<allowance<<'\n';return 0;
}
