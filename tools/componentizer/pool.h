// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
// How many workers a parallel stage may use.
//
// Two bounds, whichever is smaller:
//   the caller's JOBS value (COMPONENT_JOBS), or the machine's cores;
//   the memory left for this process, divided by what one worker costs.
//
// The second bound is what keeps a pool from OOM-killing the container. A
// worker in these stages copies per-unit bookkeeping but never the image or
// its DWARF: those are read-only and shared, so the per-worker figure is
// measured, not the image size. COMPONENT_WORKER_MIB overrides it when a
// caller has measured a different figure.
#include <algorithm>
#include <cstdlib>
#include <cstdio>
#include <fstream>
#include <string>
#include <thread>

namespace ebpfos::parallel {

// Measured on the full image: one worker of the per-holder and per-module
// stages retains on the order of this many MiB of its own state.
static constexpr size_t kDefaultWorkerMiB = 192;

// Free memory in MiB, read from the kernel's own report. Zero means unknown,
// and the caller then sizes by cores alone.
static inline size_t availableMiB() {
 std::ifstream status("/proc/meminfo");
 std::string key;
 size_t value = 0, available = 0;
 std::string unit;
 while (status >> key >> value >> unit) {
  if (key == "MemAvailable:") { available = value / 1024; break; }
 }
 return available;
}

static inline size_t workerMiB() {
 if (const char *mib = std::getenv("COMPONENT_WORKER_MIB")) {
  size_t value = std::strtoul(mib, nullptr, 10);
  if (value) return value;
 }
 return kDefaultWorkerMiB;
}

// The worker count for one stage, given how many units it has.
static inline size_t jobs(size_t units = 1) {
 size_t byCores = 0;
 if (const char *requested = std::getenv("COMPONENT_JOBS"))
  byCores = std::strtoul(requested, nullptr, 10);
 if (!byCores) byCores = std::max<size_t>(1, std::thread::hardware_concurrency());
 size_t byMemory = byCores;
 size_t free = availableMiB();
 if (free) byMemory = std::max<size_t>(1, free / workerMiB());
 size_t chosen = std::min({byCores, byMemory, std::max<size_t>(1, units)});
 return std::max<size_t>(1, chosen);
}

// One line on stderr with the pool's own numbers, so every timing run says
// how many workers it used and what bound it hit.
static inline void report(const char *stageName, size_t chosen, size_t units) {
 std::fprintf(stderr, "COMPONENT_POOL %s jobs=%zu units=%zu available_mib=%zu worker_mib=%zu\n",
              stageName, chosen, units, availableMiB(), workerMiB());
}

}  // namespace ebpfos::parallel