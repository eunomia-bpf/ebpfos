// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <cstdio>
#include <set>
#include <string>
#include <string_view>
// One instance belongs to one loader invocation: every retry uses the same
// ELF and field authority. Keep only explicit independent global successes;
// assumed-valid calls and the final program load result mean different things.
class VerifierSuccesses {
  std::set<std::string> lines;
public:
  void collect(std::string_view log) {
    constexpr std::string_view end="') is safe for any args that match its prototype";
    while(!log.empty()) {
      auto newline=log.find('\n');auto line=log.substr(0,newline);
      if(line.substr(0,5)=="Func#") {
        size_t n=5;while(n<line.size() && line[n]>='0' && line[n]<='9')++n;
        if(n>5 && line.substr(n,3)==" ('" && line.size()>n+3+end.size() &&
            line.substr(line.size()-end.size())==end)lines.emplace(line);
      }
      if(newline==std::string_view::npos)break;
      log.remove_prefix(newline+1);
    }
  }
  void writeJson(FILE *out) const {
    fputs("\"retained_global_successes\":[",out);bool comma=false;
    for(const auto &line:lines) {
      if(comma)fputc(',',out);comma=true;fputc('"',out);
      for(unsigned char c:line) {
        if(c=='"' || c=='\\') {fputc('\\',out);fputc(c,out);}
        else if(c<32)fprintf(out,"\\u%04x",unsigned(c));
        else fputc(c,out);
      }
      fputc('"',out);
    }
    fputc(']',out);
  }
};
