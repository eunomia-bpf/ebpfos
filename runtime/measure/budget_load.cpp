// SPDX-License-Identifier: GPL-2.0-only
// Focused budget measurements start with the existing maximum verbose buffer.
// Reuse the census loader's contracts, verdicts and retained-success reader.
// This saves repeated verification after smaller diagnostic buffers fill.
#define main census_loader_main
#include "../../tools/componentizer/whole_kernel/batch_load.cpp"
#undef main

int main(int argc, char **argv)
{
 VerifierSuccesses successes;
 bool retry = false;
 int result = load_once(argc, argv, MaxLogBytes, retry, successes);
 if (result || !retry) return result;
 for (size_t bytes = InitialLogBytes;; bytes *= 2) {
  result = load_once(argc, argv, bytes, retry, successes, 1);
  if (result || !retry || bytes >= MaxQuietLogBytes) return result;
 }
}
