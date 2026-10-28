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
 if (argc > 1 && !strcmp(argv[1], "--quiet")) {
  level = 1;
  for (int n = 1; n + 1 < argc; ++n) argv[n] = argv[n + 1];
  --argc;
 }
 VerifierSuccesses successes;
 bool retry = false;
 int result = load_once(argc, argv, MaxLogBytes, retry, successes, level);
 if (result || !retry) return result;
 for (size_t bytes = InitialLogBytes;; bytes *= 2) {
  result = load_once(argc, argv, bytes, retry, successes, 1);
  if (result || !retry || bytes >= MaxQuietLogBytes) return result;
 }
}
