/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <cerrno>
#include <cstdint>

/* Cold retirement only. Every attempt repeats the complete kernel audit.
 * A live old frame (EADDRINUSE) and other failures remain immediate refusals. */
template<class Attempt, class Clock, class Pause>
int rt_retirement_wait(Attempt attempt, Clock clock, Pause pause,
                       uint64_t wait_ns, unsigned &attempts)
{
 const auto begin=clock();attempts=0;
 for(;;){
  const int error=attempt();++attempts;
  if(error!=-EBUSY || clock()-begin>=wait_ns)return error;
  pause();
 }
}
