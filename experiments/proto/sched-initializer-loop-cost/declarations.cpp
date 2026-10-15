// SPDX-License-Identifier: GPL-2.0-only
// Retain prepared declarations and add actual final writes of inlined parents.
#include <fstream>
#include <iostream>
#include <set>
#include <string>
int main(int argc,char **argv){if(argc!=5)return 2;std::ifstream old(argv[1]),actual(argv[2]),names(argv[3]);if(!old||!actual||!names)return 3;std::set<std::string> parents,rows;std::string line;while(names>>line)parents.insert(line);if(parents.empty())return 4;std::string a,b;std::getline(old,a);std::getline(actual,b);if(a!="function\tbtf_id\toffset\tsize"||a!=b)return 5;while(std::getline(old,line))if(!line.empty())rows.insert(line);unsigned count=0;while(std::getline(actual,line)){auto end=line.find('\t');if(end==std::string::npos)return 6;if(parents.count(line.substr(0,end))&&rows.insert(line).second){std::cout<<line<<'\n';count++;}}std::ofstream out(argv[4]);if(!out)return 7;out<<a<<'\n';for(auto &row:rows)out<<row<<'\n';return count?0:8;}
