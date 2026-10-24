// SPDX-License-Identifier: GPL-2.0-only
#include "verifier_successes.h"
#include <cassert>
#include <fstream>
#include <iterator>
static std::string json(const VerifierSuccesses &successes) {
  FILE *file=tmpfile();assert(file);successes.writeJson(file);fflush(file);
  long bytes=ftell(file);rewind(file);std::string result(bytes,'\0');
  assert(fread(result.data(),1,bytes,file)==size_t(bytes));fclose(file);return result;
}
int main(int argc,char **argv) {
  VerifierSuccesses successes;
  if(argc>1) {
    for(int i=1;i<argc;++i) {
      std::ifstream file(argv[i],std::ios::binary);assert(file);
      std::string text((std::istreambuf_iterator<char>(file)),{});successes.collect(text);
    }
    printf("{%s}\n",json(successes).c_str());return 0;
  }
  successes.collect("Func#1 ('owner') is global and assumed valid.\n");
  successes.collect("Func#x ('owner') is safe for any args that match its prototype\n");
  successes.collect("prefix Func#1 ('owner') is safe for any args that match its prototype\n");
  successes.collect("Func#1 ('owner') is safe for any args that match its prototype truncated\n");
  assert(json(successes)=="\"retained_global_successes\":[]");
  successes.collect("fragment\nFunc#1 ('owner') is safe for any args that match its prototype\n");
  successes.collect("processed 42 insns\n");
  successes.collect("Func#1 ('owner') is safe for any args that match its prototype\n");
  assert(json(successes)=="\"retained_global_successes\":[\"Func#1 ('owner') is safe for any args that match its prototype\"]");
  VerifierSuccesses next;assert(json(next)=="\"retained_global_successes\":[]");
  puts("VERIFIER_SUCCESSES_PASS exact=1 assumed=0 malformed=3 deduplicated=1 reset=1");
}
