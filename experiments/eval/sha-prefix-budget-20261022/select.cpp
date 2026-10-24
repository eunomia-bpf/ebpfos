// SPDX-License-Identifier: GPL-2.0-only
// Retrospective budget replay, not a component publication or future execution.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using u64=unsigned long long;
static std::vector<std::string> fields(const std::string &line) {
 std::vector<std::string> result;std::stringstream input(line);std::string field;
 while(std::getline(input,field,','))result.push_back(field);return result;
}
int main(int argc,char **argv)try {
 if(argc!=5)return 2;unsigned workers=std::stoul(argv[2]);u64 horizon=std::stoull(argv[3]),fee=std::stoull(argv[4]);
 if(!workers||!horizon)throw std::runtime_error("zero workers or horizon");
 std::ifstream input(argv[1]);std::string line;if(!std::getline(input,line))throw std::runtime_error("batch CSV absent");
 auto header=fields(line);std::map<std::string,unsigned> columns;
 for(unsigned i=0;i<header.size();++i)columns[header[i]]=i;
 std::map<std::pair<unsigned,unsigned>,u64> original,proposal,unchanged;
 while(std::getline(input,line)) {
  auto row=fields(line);if(row.size()!=header.size())throw std::runtime_error("incomplete batch row");
  auto value=[&](const char *name)->const std::string &{return row.at(columns.at(name));};
  if(value("stage")!="timed"||value("size")!="67108864"||std::stoul(value("workers"))!=workers)continue;
  auto key=std::make_pair(std::stoul(value("block")),std::stoul(value("replay")));
  auto *target=value("arm")=="original"?&original:value("arm")=="proposal"?&proposal:value("arm")=="unchanged"?&unchanged:nullptr;
  if(target&&!target->emplace(key,std::stoull(value("batch_ns"))/workers).second)throw std::runtime_error("duplicate paired batch");
 }
 if(original.empty()||original.size()!=proposal.size())throw std::runtime_error("unpaired batches");
 unsigned wins=0;std::vector<u64> reference,proposed;
 for(auto [key,value]:original) {
  auto found=proposal.find(key);if(found==proposal.end())throw std::runtime_error("missing paired proposal");
  reference.push_back(value);proposed.push_back(found->second);
  wins+=(__uint128_t)found->second*100<=(__uint128_t)value*95;
 }
 std::sort(reference.begin(),reference.end());std::sort(proposed.begin(),proposed.end());
 u64 baseline=reference[reference.size()/2],candidate=proposed[proposed.size()/2];if(!baseline)throw std::runtime_error("zero reference price");
 long long difference=(long long)baseline-(long long)candidate;
 __int128 signed_saving=(__int128)difference*horizon;u64 credit=difference>0?(u64)signed_saving:0;
 if(signed_saving>9223372036854775807LL||signed_saving<(-(__int128)9223372036854775807LL-1))throw std::runtime_error("scenario exceeds signed output range");
 unsigned minimum=(3*original.size()+3)/4;bool gain=(__uint128_t)candidate*100<=(__uint128_t)baseline*95;
 bool performance=gain&&wins>=minimum,covered=credit>=fee,control=unchanged.size()==original.size();
 bool replay_keep=performance&&covered&&control;
 std::cout<<"workers,horizon,windows,minimum_wins,fee_ns,original_upper_median_ns_per_job,proposal_upper_median_ns_per_job,signed_difference_ns_per_job,original_only_credit_ns,projected_net_ns,gain_percent,wins,performance,fee_covered,unchanged_control_present,replay_keep,projected_prefix_break_even_jobs,reason\n";
 std::cout<<workers<<','<<horizon<<','<<original.size()<<','<<minimum<<','<<fee<<','<<baseline<<','<<candidate<<','<<difference<<','<<credit<<','<<(long long)signed_saving-(long long)fee<<','<<std::setprecision(17)<<(double)(100.L*(1.L-(long double)candidate/baseline))<<','<<wins<<','<<performance<<','<<covered<<','<<control<<','<<replay_keep<<',';
 if(difference>0)std::cout<<(fee+(u64)difference-1)/(u64)difference;
 std::cout<<','<<(!covered?"observed-prefix-not-repaid":!control?"unchanged-control-unmeasured":!performance?"performance-rule-fails":"replay-only;no-publication")<<'\n';
 return 0;
}catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
