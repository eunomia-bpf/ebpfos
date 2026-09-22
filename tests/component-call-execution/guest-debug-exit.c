// SPDX-License-Identifier: MIT
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/io.h>
#include <termios.h>
#include <sys/wait.h>
#include <unistd.h>

static int parse_status(const char *value)
{
	char *end = NULL;
	long status;

	errno = 0;
	status = strtol(value, &end, 10);
	if (errno || !end || *end || status < 0 || status > 127)
		return 127;
	return (int)status;
}

static int run_init(void)
{
	pid_t child = fork();
	int status;

	if (child < 0)
		return 127;
	if (!child) {
		execl("/init", "/init", NULL);
		_exit(127);
	}
	if (waitpid(child, &status, 0) != child)
		return 127;
	if (WIFEXITED(status))
		return WEXITSTATUS(status);
	return 128 + WTERMSIG(status);
}

int main(int argc, char **argv)
{
	int status = argc == 2 ? parse_status(argv[1]) : run_init();

	printf("EBPFOS_ISA_DEBUG_EXIT status=%d\n", status);
	fflush(stdout);
	sync();
	(void)tcdrain(STDOUT_FILENO);
	if (ioperm(0xf4, 1, 1)) {
		fprintf(stderr, "EBPFOS_ISA_DEBUG_EXIT_UNAVAILABLE errno=%d\n",
			errno);
		return 125;
	}
	outb((unsigned char)status, 0xf4);
	return 126;
}
