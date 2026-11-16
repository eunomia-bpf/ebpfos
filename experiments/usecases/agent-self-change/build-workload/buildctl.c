/* In-guest build task and its deterministic observable.
 *
 * A coding agent's build workload is one make invocation over a real project.
 * The observable is what the built program does, not the bytes it produced (an
 * object file from this tree is not byte-identical across two builds on this
 * host): each phase builds, then runs the program it built and checks its
 * answers.
 *
 * Everything a phase writes derives from its own name, because phases overlap:
 * the peer's build runs for the whole experiment beside the measured one. Time
 * is CLOCK_MONOTONIC over the make invocations only; the observable run is
 * outside the timed region. The project directory is whatever the source
 * archive unpacked, so nothing here names a version.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>

#define WORK "/work"
#define ARCHIVE "/source.tar.gz"
#define OUTPUT "/output"

/* Each buffer is sized for what it holds: a phase name (published-<function>,
 * 28 bytes at most, 40 allowed), a build directory under /work plus one
 * directory entry (NAME_MAX is 255), that directory plus "/src/redis-server",
 * and a command line joining two of those and two log paths. */
#define NAME 40
#define PATH 64
#define PROJECT (PATH + 1 + 256)
#define BINARY (PROJECT + 24)
#define LOG (PATH + 32)
#define COMMAND (2*PROJECT + 2*LOG + 160)
static char phase_name[NAME];
static char work[PATH];
static char project[PROJECT];
static char program[BINARY];
static char client[BINARY];
static char socket_path[PATH];
static char pid_path[PATH];
static char build_log[LOG];
static char server_log[LOG];
static char client_log[LOG];

static unsigned long long now(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (unsigned long long)t.tv_sec*1000000000ull + t.tv_nsec;
}

static int sh(const char *command)
{
	int status = system(command);
	return WIFEXITED(status) ? WEXITSTATUS(status) : 255;
}

/* Everything a phase names, from its own name: two phases never collide. */
static void derive(const char *phase)
{
	snprintf(phase_name, sizeof(phase_name), "%s", phase);
	snprintf(work, sizeof(work), WORK "/%s", phase);
	snprintf(socket_path, sizeof(socket_path), "/tmp/%s/r.sock", phase);
	snprintf(pid_path, sizeof(pid_path), "/tmp/%s/r.pid", phase);
	snprintf(build_log, sizeof(build_log), OUTPUT "/build-%s.log", phase);
	snprintf(server_log, sizeof(server_log), OUTPUT "/server-%s.log", phase);
	snprintf(client_log, sizeof(client_log), OUTPUT "/client-%s.log", phase);
}

/* The one directory the source archive unpacked, whatever it is called. */
static int find_project(void)
{
	DIR *directory = opendir(work);
	struct dirent *entry;
	int found = 0;

	if (!directory)
		return 1;
	while ((entry = readdir(directory))) {
		if (entry->d_name[0] == '.' || entry->d_name[0] == '\0')
			continue;
		if (found) {
			closedir(directory);
			return 2;
		}
		snprintf(project, sizeof(project), "%s/%s", work, entry->d_name);
		found = 1;
	}
	closedir(directory);
	if (!found)
		return 3;
	snprintf(program, sizeof(program), "%s/src/redis-server", project);
	snprintf(client, sizeof(client), "%s/src/redis-cli", project);
	return 0;
}

/* The build: the source tree unpacked afresh, then the project's own make. A
 * phase that only relinked would time make's bookkeeping instead of a build.
 * One target per make call: this project's top Makefile re-enters src for each
 * target through .DEFAULT, so two targets in one -j2 make race, and one of them
 * runs src's clean rule under the other. */
static int build(void)
{
	char command[COMMAND];

	snprintf(command, sizeof(command), "rm -rf %s && mkdir -p %s && cd %s "
		 "&& tar -xzf " ARCHIVE, work, work, work);
	if (sh(command))
		return 13;
	if (find_project())
		return 14;
	snprintf(command, sizeof(command), "cd %s && make MALLOC=libc CC=gcc-13 -j2 "
		 "redis-server > %s 2>&1 && cd %s && make MALLOC=libc CC=gcc-13 -j2 "
		 "redis-cli >> %s 2>&1", project, build_log, project, build_log);
	return sh(command);
}

/* The observable: the built server answers, and its answer survives a round
 * trip through the built client. Deterministic because nothing else answers on
 * this socket and the value is written by this phase. */
static int observable(void)
{
	char command[COMMAND];
	char directory[PATH];
	int attempt;

	/* The root ships no locale files and the server exits when
	 * setlocale(LC_COLLATE, "") fails; C is the locale it starts with. */
	setenv("LC_ALL", "C", 1);
	snprintf(directory, sizeof(directory), "/tmp/%s", phase_name);
	snprintf(command, sizeof(command), "rm -rf %s && mkdir -p %s", directory, directory);
	sh(command);
	/* A unix socket keeps the observable off the guest's networking, which a
	 * busybox guest may not have configured. The server runs in the background
	 * of one shell, so its pid is this phase's own, and the socket is waited
	 * for: a fixed sleep would sometimes beat the bind. */
	snprintf(command, sizeof(command), "%s --port 0 --unixsocket %s "
		 "--save '' --appendonly no --dir %s --logfile %s > /dev/null 2>&1 "
		 "& echo $! > %s", program, socket_path, directory, server_log, pid_path);
	if (sh(command))
		return 10;
	for (attempt = 0; attempt < 600; attempt++) {
		snprintf(command, sizeof(command), "[ -S %s ]", socket_path);
		if (!sh(command))
			break;
		sh("sleep 0.1");
	}
	if (attempt == 600)
		goto out_bad;
	snprintf(command, sizeof(command), "%s -s %s set k v-%s > %s 2>&1",
		 client, socket_path, phase_name, client_log);
	if (sh(command))
		goto out_bad;
	snprintf(command, sizeof(command), "[ \"$(" "%s -s %s get k)\" = v-%s ]",
		 client, socket_path, phase_name);
	if (sh(command))
		goto out_bad;
	snprintf(command, sizeof(command), "[ \"$(" "%s -s %s dbsize)\" = 1 ]",
		 client, socket_path);
	if (sh(command))
		goto out_bad;
	snprintf(command, sizeof(command), "kill $(cat %s 2>/dev/null) 2>/dev/null", pid_path);
	sh(command);
	return 0;
out_bad:
	snprintf(command, sizeof(command), "kill $(cat %s 2>/dev/null) 2>/dev/null", pid_path);
	sh(command);
	return 11;
}

int main(int argc, char **argv)
{
	unsigned long long begin, elapsed;
	int built, observed;

	derive(argc > 1 ? argv[1] : "plain");
	begin = now();
	built = build();
	elapsed = now() - begin;
	observed = built ? built : observable();
	printf("TASK\t%s\t%llu\t%d\t%d\n", phase_name, elapsed, built, observed);
	fflush(stdout);
	return built || observed ? 1 : 0;
}