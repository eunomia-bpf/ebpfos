// SPDX-License-Identifier: GPL-2.0-only
// Focused budget measurements start with the existing maximum verbose buffer.
// Reuse the census loader's contracts, verdicts and retained-success reader.
// This saves repeated verification after smaller diagnostic buffers fill.
#define main census_loader_main
#include "../../tools/componentizer/whole_kernel/batch_load.cpp"
#undef main

int main(int argc, char **argv)
{
 unsigned level = 2;
 if (argc > 1 && (!strcmp(argv[1], "--quiet") || !strcmp(argv[1], "--fixed") ||
                  !strcmp(argv[1], "--stats"))) {
  // Stock BPF_LOG_FIXED keeps the early global proofs instead of rotating.
  level = !strcmp(argv[1], "--quiet") ? 1 :
          !strcmp(argv[1], "--stats") ? 4 : 2 | 8;
  for (int n = 1; n + 1 < argc; ++n) argv[n] = argv[n + 1];
  --argc;
 }
 VerifierSuccesses successes;
 bool retry = false;
 size_t bytes = level == 1 ? 512 * 1024 * 1024 : MaxLogBytes;
 int result = load_once(argc, argv, bytes, retry, successes, level);
 // Quiet mode already tried its largest buffer; never restart at a smaller one.
 if (result || !retry || level == 1 || level == 4) return result;
 if (level & 8) {
  // The shared loader names a maximum-sized non-default attempt as final.
  // Retain it before the quiet retry writes that final name again.
  for (const char *suffix : {".json", ".verifier"}) {
   std::string prefix = argv[2];
   if (rename((prefix + suffix).c_str(),
              (prefix + ".fixed-log-" + std::to_string(bytes) + suffix).c_str()))
    return 3;
  }
 }
 for (size_t bytes = InitialLogBytes;; bytes *= 2) {
  result = load_once(argc, argv, bytes, retry, successes, 1);
  if (result || !retry || bytes >= MaxQuietLogBytes) return result;
 }
}
