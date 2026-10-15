// SPDX-License-Identifier: GPL-2.0-only
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
int main(int argc,char **argv){if(argc!=2)return 2;std::ifstream f(argv[1]);std::string id,name;std::vector<std::pair<std::string,std::string>> rows;while(f>>id>>name)rows.push_back({id,name});for(auto &[id,n]:rows)std::cout<<"extern U64 native_"<<id<<"(U64,U64,U64,U64);\n";std::cout<<"static const struct {unsigned id;U64 (*call)(U64,U64,U64,U64);} native_table[]={\n";for(auto &[id,n]:rows)std::cout<<"{"<<id<<",native_"<<id<<"},\n";std::cout<<"};\n";}
