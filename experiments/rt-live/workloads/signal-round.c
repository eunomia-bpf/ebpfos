// SPDX-License-Identifier: GPL-2.0-only
// Ordinary process signals and pipe acknowledgements during live switches.
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static int byte_read(int fd)
{
 char value;
 ssize_t result;
 do result = read(fd, &value, 1); while (result < 0 && errno == EINTR);
 return result == 1 && value == 'a' ? 0 : -1;
}
static int byte_write(int fd)
{
 ssize_t result;
 do result = write(fd, "a", 1); while (result < 0 && errno == EINTR);
 return result == 1 ? 0 : -1;
}
int main(void)
{
 enum { rounds = 64 };
 sigset_t set;
 int pipefd[2], status;
 pid_t parent = getpid(), child;
 sigemptyset(&set);
 sigaddset(&set, SIGUSR1);
 if (sigprocmask(SIG_BLOCK, &set, NULL) || pipe(pipefd)) return 1;
 alarm(10);
 child = fork();
 if (child < 0) return 2;
 if (!child) {
  alarm(10);
  close(pipefd[0]);
  if (byte_write(pipefd[1])) _exit(3);
  for (unsigned i = 0; i < rounds; i++) {
   siginfo_t info;
   int result;
   do result = sigwaitinfo(&set, &info); while (result < 0 && errno == EINTR);
   if (result != SIGUSR1 || info.si_pid != parent || byte_write(pipefd[1])) _exit(4);
  }
  close(pipefd[1]);
  _exit(0);
 }
 close(pipefd[1]);
 if (byte_read(pipefd[0])) return 5;
 for (unsigned i = 0; i < rounds; i++)
  if (kill(child, SIGUSR1) || byte_read(pipefd[0])) return 6;
 close(pipefd[0]);
 while (waitpid(child, &status, 0) < 0) if (errno != EINTR) return 7;
 if (!WIFEXITED(status) || WEXITSTATUS(status)) return 8;
 alarm(0);
 puts("signals:64:ok");
 return 0;
}
