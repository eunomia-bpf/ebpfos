#!/usr/bin/env bash
# SPDX-License-Identifier: MIT

set -Eeuo pipefail
umask 077

readonly WORKSPACE=/workspaces/repository
readonly PRODUCTION_STATE_DIR=/workspaces/.agent-state/ebpfos-supervisor
readonly STATE_BASENAME=state
readonly AUDIT_BASENAME=audit.log
readonly LOCK_BASENAME=supervisor.lock
readonly PROMPT_BASENAME=launch-prompt.txt
readonly STALE_AFTER_SECONDS=600
readonly RETRY_BACKOFF_SECONDS=600
readonly CODEX_BIN=/usr/local/bin/codex
readonly SETSID_BIN=/usr/bin/setsid
readonly BASH_BIN=/usr/bin/bash
readonly CODEX_MODEL=gpt-6-astra
readonly CODEX_REASONING=max
readonly OPENCODE_BIN=/usr/local/bin/opencode
readonly OPENCODE_MODEL=spark-gateway/qwen3.8-flash-next-nvfp4-220k

dry_run=0
state_dir_override=
test_now=
test_progress=
test_active=auto
ephemeral_state_dir=

usage() {
	cat <<'EOF'
usage: run.sh [--dry-run] [--state-dir DIR]
              [--test-now EPOCH] [--test-progress SHA256]
              [--test-active auto|yes|no]

Production mode has no overrides.  Dry-run mode exercises the real state
machine but can never execute the agent launch; its test overrides are
accepted only in that mode.  A temporary state directory is used when
--state-dir is omitted.
EOF
}

while (($#)); do
	case "$1" in
	--dry-run)
		dry_run=1
		shift
		;;
	--state-dir)
		(($# >= 2)) || { usage >&2; exit 2; }
		state_dir_override=$2
		shift 2
		;;
	--test-now)
		(($# >= 2)) || { usage >&2; exit 2; }
		test_now=$2
		shift 2
		;;
	--test-progress)
		(($# >= 2)) || { usage >&2; exit 2; }
		test_progress=${2,,}
		shift 2
		;;
	--test-active)
		(($# >= 2)) || { usage >&2; exit 2; }
		test_active=$2
		shift 2
		;;
	-h|--help)
		usage
		exit 0
		;;
	*)
		printf 'unknown argument: %s\n' "$1" >&2
		usage >&2
		exit 2
		;;
	esac
done

if ((dry_run == 0)) &&
	[[ -n "$state_dir_override" || -n "$test_now" ||
	   -n "$test_progress" || "$test_active" != auto ]]; then
	printf 'state and test overrides require --dry-run\n' >&2
	exit 2
fi

case "$test_active" in
auto|yes|no) ;;
*)
	printf 'invalid --test-active value: %s\n' "$test_active" >&2
	exit 2
	;;
esac

if [[ -n "$test_now" && ! "$test_now" =~ ^(0|[1-9][0-9]{0,9})$ ]]; then
	printf '%s\n' '--test-now must be a non-negative integer' >&2
	exit 2
fi
if [[ -n "$test_progress" && ! "$test_progress" =~ ^[0-9a-f]{64}$ ]]; then
	printf '%s\n' '--test-progress must be a 64-character SHA-256 value' >&2
	exit 2
fi

cleanup_ephemeral_state() {
	[[ -n "$ephemeral_state_dir" ]] || return 0
	case "$ephemeral_state_dir" in
	/tmp/ebpfos-supervisor-dry-run.*) ;;
	*) return 0 ;;
	esac
	rm -f -- \
		"$ephemeral_state_dir/$STATE_BASENAME" \
		"$ephemeral_state_dir/$AUDIT_BASENAME" \
		"$ephemeral_state_dir/$LOCK_BASENAME"
	rmdir -- "$ephemeral_state_dir/logs" 2>/dev/null || true
	rmdir -- "$ephemeral_state_dir" 2>/dev/null || true
}
trap cleanup_ephemeral_state EXIT

if ((dry_run)); then
	if [[ -n "$state_dir_override" ]]; then
		[[ "$state_dir_override" = /* ]] || {
			printf '%s\n' '--state-dir must be absolute' >&2
			exit 2
		}
		STATE_DIR=${state_dir_override%/}
	else
		STATE_DIR=$(mktemp -d /tmp/ebpfos-supervisor-dry-run.XXXXXX)
		ephemeral_state_dir=$STATE_DIR
	fi
else
	STATE_DIR=$PRODUCTION_STATE_DIR
fi
readonly STATE_DIR

state_dir_requested=$(readlink -m -- "$STATE_DIR")
if ((dry_run)); then
	case "$state_dir_requested" in
	"$WORKSPACE"|"$WORKSPACE"/*|\
	"$PRODUCTION_STATE_DIR"|"$PRODUCTION_STATE_DIR"/*)
		printf 'unsafe dry-run state directory\n' >&2
		exit 2
		;;
	esac
fi
mkdir -p -- "$STATE_DIR"
state_dir_physical=$(readlink -f -- "$STATE_DIR")
if ((dry_run)); then
	case "$state_dir_physical" in
	"$WORKSPACE"|"$WORKSPACE"/*|\
	"$PRODUCTION_STATE_DIR"|"$PRODUCTION_STATE_DIR"/*)
		printf 'unsafe dry-run state directory\n' >&2
		exit 2
		;;
	esac
elif [[ "$state_dir_physical" != "$PRODUCTION_STATE_DIR" ]]; then
	printf 'production state directory identity mismatch\n' >&2
	exit 1
fi
chmod 700 -- "$STATE_DIR"

readonly STATE_FILE="$STATE_DIR/$STATE_BASENAME"
readonly AUDIT_FILE="$STATE_DIR/$AUDIT_BASENAME"
readonly LOCK_FILE="$STATE_DIR/$LOCK_BASENAME"
readonly LOG_DIR="$STATE_DIR/logs"
readonly PROMPT_FILE="$STATE_DIR/$PROMPT_BASENAME"

for protected_file in "$STATE_FILE" "$AUDIT_FILE" "$LOCK_FILE" \
	"$PROMPT_FILE"; do
	if [[ -L "$protected_file" || ( -e "$protected_file" &&
		! -f "$protected_file" ) ]]; then
		printf 'unsafe supervisor state entry\n' >&2
		exit 1
	fi
done

exec 9>"$LOCK_FILE"
if ! flock --nonblock 9; then
	printf 'ebpfos-supervisor: lock busy; launch=0\n'
	exit 0
fi

if [[ -L "$LOG_DIR" || ( -e "$LOG_DIR" && ! -d "$LOG_DIR" ) ]]; then
	printf 'unsafe supervisor log directory\n' >&2
	exit 1
fi
mkdir -p -- "$LOG_DIR"
chmod 700 -- "$LOG_DIR"

if [[ -n "$test_now" ]]; then
	NOW=$test_now
else
	NOW=$(date +%s)
fi
readonly NOW
if ((dry_run)); then
	RUN_MODE=dry-run
else
	RUN_MODE=production
fi
readonly RUN_MODE

audit() {
	local event=$1
	shift
	printf 'epoch=%s mode=%s event=%s' "$NOW" "$RUN_MODE" "$event" \
		>>"$AUDIT_FILE"
	if (($#)); then
		printf ' %s' "$*" >>"$AUDIT_FILE"
	fi
	printf '\n' >>"$AUDIT_FILE"
}

reject() {
	local reason=$1
	audit rejected "reason=$reason launch=0"
	printf 'ebpfos-supervisor: rejected: %s\n' "$reason" >&2
	exit 1
}

command -v git >/dev/null 2>&1 || reject missing-git
command -v sha256sum >/dev/null 2>&1 || reject missing-sha256sum
command -v find >/dev/null 2>&1 || reject missing-find
command -v sort >/dev/null 2>&1 || reject missing-sort

[[ -d "$WORKSPACE" ]] || reject workspace-missing
workspace_physical=$(readlink -f -- "$WORKSPACE") || reject workspace-unresolvable
[[ "$workspace_physical" == "$WORKSPACE" ]] || reject workspace-path-mismatch

repo_top=$(git -C "$WORKSPACE" rev-parse --show-toplevel 2>/dev/null) ||
	reject repository-missing
repo_top=$(readlink -f -- "$repo_top") || reject repository-unresolvable
[[ "$repo_top" == "$WORKSPACE" ]] || reject repository-root-mismatch

git_dir=$(git -C "$WORKSPACE" rev-parse --absolute-git-dir 2>/dev/null) ||
	reject git-directory-missing
git_dir=$(readlink -f -- "$git_dir") || reject git-directory-unresolvable
[[ "$git_dir" == "$WORKSPACE/.git" ]] || reject non-authoritative-worktree

branch=$(git -C "$WORKSPACE" symbolic-ref --quiet --short HEAD 2>/dev/null) ||
	reject detached-head
[[ "$branch" == main ]] || reject branch-not-main
upstream=$(git -C "$WORKSPACE" rev-parse --abbrev-ref \
	--symbolic-full-name '@{upstream}' 2>/dev/null) || reject upstream-missing
[[ "$upstream" == origin/main ]] || reject upstream-not-origin-main
git -C "$WORKSPACE" show-ref --verify --quiet refs/remotes/origin/main ||
	reject upstream-ref-missing

valid_origin_url() {
	case "$1" in
	https://github.com/eunomia-bpf/ebpfos|\
	https://github.com/eunomia-bpf/ebpfos.git|\
	git@github.com:eunomia-bpf/ebpfos.git|\
	ssh://git@github.com/eunomia-bpf/ebpfos.git)
		return 0
		;;
	*) return 1 ;;
	esac
}

origin_fetch=$(git -C "$WORKSPACE" remote get-url origin 2>/dev/null) ||
	reject origin-fetch-url-missing
origin_push=$(git -C "$WORKSPACE" remote get-url --push origin 2>/dev/null) ||
	reject origin-push-url-missing
valid_origin_url "$origin_fetch" || reject repository-fetch-identity-mismatch
valid_origin_url "$origin_push" || reject repository-push-identity-mismatch

cd -- "$WORKSPACE"

digest_file() {
	local path=$1
	local digest
	digest=$(sha256sum <"$path") || return 1
	printf '%s' "${digest%% *}"
}

newest_file() {
	local root=$1
	local line
	[[ -d "$root" ]] || return 0
	line=$(find "$root" -xdev -type f -printf '%T@\t%p\n' |
		LC_ALL=C sort -t $'\t' -k1,1nr -k2,2r |
		sed -n '1p') || return 1
	[[ -n "$line" ]] || return 0
	printf '%s' "${line#*$'\t'}"
}

newest_real_kvm_command() {
	local line path
	[[ -d "$WORKSPACE/results" ]] || return 0
	while IFS= read -r line; do
		[[ -n "$line" ]] || continue
		path=${line#*$'\t'}
		if grep -Eq -- '(^|[[:space:]])(-enable-kvm|-accel[[:space:]]+kvm)([[:space:]]|$)' \
			"$path" &&
			grep -Eq -- '(^|[[:space:]])-smp[[:space:]]+(4|cpus=4)([[:space:]]|$)' \
			"$path"; then
			printf '%s' "$path"
			return 0
		fi
	done < <(find "$WORKSPACE/results" -xdev -type f -name command.txt \
		-printf '%T@\t%p\n' | LC_ALL=C sort -t $'\t' -k1,1nr -k2,2r)
	return 0
}

file_identity() {
	local path=$1
	local relative size digest
	[[ -f "$path" && ! -L "$path" ]] || return 1
	relative=${path#"$WORKSPACE"/}
	size=$(stat -c %s -- "$path") || return 1
	digest=$(digest_file "$path") || return 1
	printf '%s|%s|%s' "$relative" "$size" "$digest"
}

untracked_digest() {
	git ls-files --others --exclude-standard -z -- |
	(
		local_path=
		local_digest=
		local_target=
		while IFS= read -r -d '' local_path; do
			if [[ -L "$local_path" ]]; then
				local_target=$(readlink -- "$local_path") || exit 1
				printf 'symlink\0%s\0%s\0' "$local_path" "$local_target"
			elif [[ -f "$local_path" ]]; then
				local_digest=$(digest_file "$local_path") || exit 1
				printf 'file\0%s\0%s\0' "$local_path" "$local_digest"
			else
				exit 1
			fi
		done
	) | sha256sum | awk '{print $1}'
}

compute_progress() {
	local head head_after tracked untracked
	local build_path build_identity kvm_path kvm_identity
	local result_path result_identity

	if [[ -n "$test_progress" ]]; then
		PROGRESS_ID=$test_progress
		return 0
	fi

	head=$(git rev-parse --verify HEAD) || return 1
	tracked=$(git diff --binary --no-ext-diff --no-textconv \
		--submodule=diff HEAD -- | sha256sum | awk '{print $1}') || return 1
	untracked=$(untracked_digest) || return 1

	build_path=$(newest_file "$WORKSPACE/.build") || return 1
	build_identity=none
	if [[ -n "$build_path" ]]; then
		build_identity=$(file_identity "$build_path") || return 1
	fi

	kvm_path=$(newest_real_kvm_command) || return 1
	kvm_identity=none
	if [[ -n "$kvm_path" ]]; then
		kvm_identity=$(file_identity "$kvm_path") || return 1
	fi

	result_path=$(newest_file "$WORKSPACE/results") || return 1
	result_identity=none
	if [[ -n "$result_path" ]]; then
		result_identity=$(file_identity "$result_path") || return 1
	fi

	head_after=$(git rev-parse --verify HEAD) || return 1
	[[ "$head_after" == "$head" ]] || return 1

	PROGRESS_ID=$(
		printf 'ebpfos-supervisor-progress-v1\0head\0%s\0tracked\0%s\0untracked\0%s\0build\0%s\0kvm\0%s\0result\0%s\0' \
			"$head" "$tracked" "$untracked" "$build_identity" \
			"$kvm_identity" "$result_identity" |
			sha256sum | awk '{print $1}'
	) || return 1
}

compute_progress || reject progress-snapshot-failed
readonly PROGRESS_ID

state_progress=
state_since=0
state_observed=0
state_launch_progress=-
state_launch_at=0
state_launch_pid=0

read_state() {
	local line key value
	local version_seen=0 progress_seen=0 since_seen=0 observed_seen=0
	local launch_progress_seen=0 launch_at_seen=0 launch_pid_seen=0

	[[ -f "$STATE_FILE" && ! -L "$STATE_FILE" ]] || return 1
	while IFS= read -r line || [[ -n "$line" ]]; do
		[[ "$line" == *=* ]] || return 1
		key=${line%%=*}
		value=${line#*=}
		case "$key" in
		version)
			((version_seen == 0)) || return 1
			[[ "$value" == 1 ]] || return 1
			version_seen=1
			;;
		progress_id)
			((progress_seen == 0)) || return 1
			[[ "$value" =~ ^[0-9a-f]{64}$ ]] || return 1
			state_progress=$value
			progress_seen=1
			;;
		progress_since)
			((since_seen == 0)) || return 1
			[[ "$value" =~ ^(0|[1-9][0-9]{0,9})$ ]] || return 1
			state_since=$value
			since_seen=1
			;;
		observed_at)
			((observed_seen == 0)) || return 1
			[[ "$value" =~ ^(0|[1-9][0-9]{0,9})$ ]] || return 1
			state_observed=$value
			observed_seen=1
			;;
		launch_progress)
			((launch_progress_seen == 0)) || return 1
			[[ "$value" == - || "$value" =~ ^[0-9a-f]{64}$ ]] || return 1
			state_launch_progress=$value
			launch_progress_seen=1
			;;
		launch_at)
			((launch_at_seen == 0)) || return 1
			[[ "$value" =~ ^(0|[1-9][0-9]{0,9})$ ]] || return 1
			state_launch_at=$value
			launch_at_seen=1
			;;
		launch_pid)
			((launch_pid_seen == 0)) || return 1
			[[ "$value" =~ ^(0|[1-9][0-9]{0,9})$ ]] || return 1
			state_launch_pid=$value
			launch_pid_seen=1
			;;
		*) return 1 ;;
		esac
	done <"$STATE_FILE"

	((version_seen && progress_seen && since_seen && observed_seen &&
		launch_progress_seen && launch_at_seen && launch_pid_seen)) || return 1
	if [[ "$state_launch_progress" == - ]]; then
		((state_launch_at == 0 && state_launch_pid == 0)) || return 1
	else
		((state_launch_at > 0)) || return 1
	fi
}

write_state() {
	local temporary
	temporary=$(mktemp "$STATE_DIR/.state.XXXXXX") || return 1
	if ! {
		printf 'version=1\n'
		printf 'progress_id=%s\n' "$state_progress"
		printf 'progress_since=%s\n' "$state_since"
		printf 'observed_at=%s\n' "$state_observed"
		printf 'launch_progress=%s\n' "$state_launch_progress"
		printf 'launch_at=%s\n' "$state_launch_at"
		printf 'launch_pid=%s\n' "$state_launch_pid"
	} >"$temporary"; then
		rm -f -- "$temporary"
		return 1
	fi
	chmod 600 -- "$temporary" || {
		rm -f -- "$temporary"
		return 1
	}
	mv -f -- "$temporary" "$STATE_FILE"
}

decision() {
	local event=$1 age=$2 active=$3 launch=$4
	local detail
	shift 4
	detail="progress=$PROGRESS_ID age=$age active=$active launch=$launch"
	if (($#)); then
		detail+=" $*"
	fi
	audit "$event" "$detail"
	printf 'ebpfos-supervisor: event=%s progress=%s age=%s active=%s launch=%s' \
		"$event" "$PROGRESS_ID" "$age" "$active" "$launch"
	if (($#)); then
		printf ' %s' "$*"
	fi
	printf '\n'
}

if [[ ! -e "$STATE_FILE" ]]; then
	state_progress=$PROGRESS_ID
	state_since=$NOW
	state_observed=$NOW
	write_state || reject state-write-failed
	decision first-observation 0 none 0
	exit 0
fi

read_state || reject state-invalid

if [[ "$state_progress" != "$PROGRESS_ID" ]]; then
	state_progress=$PROGRESS_ID
	state_since=$NOW
	state_observed=$NOW
	state_launch_progress=-
	state_launch_at=0
	state_launch_pid=0
	write_state || reject state-write-failed
	decision progress-changed 0 none 0
	exit 0
fi

if ((NOW < state_since || NOW < state_observed ||
	(state_launch_at > 0 && NOW < state_launch_at))); then
	state_since=$NOW
	state_observed=$NOW
	state_launch_progress=-
	state_launch_at=0
	state_launch_pid=0
	write_state || reject state-write-failed
	decision clock-regressed 0 none 0
	exit 0
fi

age=$((NOW - state_since))
state_observed=$NOW
# Equality at the threshold is already ten full idle minutes, and the Flux
# trigger period equals the threshold, so an idle, process-free workspace must
# be evaluated for launch at exactly STALE_AFTER_SECONDS rather than waiting a
# whole extra period.
if ((age < STALE_AFTER_SECONDS)); then
	write_state || reject state-write-failed
	decision recent "$age" none 0
	exit 0
fi

active_work() {
	local proc pid comm exe_base cwd relevant arg script_base
	local -a argv

	for proc in /proc/[0-9]*; do
		pid=${proc##*/}
		[[ "$pid" != "$$" ]] || continue
		grep -Eq '^State:[[:space:]]*Z' "$proc/status" 2>/dev/null && continue
		IFS= read -r comm <"$proc/comm" 2>/dev/null || continue
		argv=()
		mapfile -d '' -t argv <"$proc/cmdline" 2>/dev/null || continue
		((${#argv[@]})) || continue
		exe_base=${argv[0]##*/}
		if [[ "$exe_base" == node || "$exe_base" == nodejs ]]; then
			for arg in "${argv[@]:1:3}"; do
				case "${arg##*/}" in
				codex|codex.js)
					printf 'codex:%s' "$pid"
					return 0
					;;
				esac
			done
		fi

		case "$comm:$exe_base" in
		codex:*|*:codex|codex-*:*|*:codex-*)
			printf 'codex:%s' "$pid"
			return 0
			;;
		opencode:*|*:opencode|dsh:*|*:dsh)
			printf 'agent:%s' "$pid"
			return 0
			;;
		qemu-system-*:*|*:qemu-system-*|qemu-kvm:*|*:qemu-kvm|kvm:*|*:kvm)
			printf 'qemu-kvm:%s' "$pid"
			return 0
			;;
		*:make|*:gmake|*:ninja|*:ninja-build|make:*|gmake:*|ninja:*)
			printf 'build:%s' "$pid"
			return 0
			;;
		esac

		relevant=0
		cwd=$(readlink -f -- "$proc/cwd" 2>/dev/null || true)
		case "$cwd" in
		"$WORKSPACE"|"$WORKSPACE"/*) relevant=1 ;;
		esac
		if ((relevant == 0)); then
			for arg in "${argv[@]}"; do
				case "$arg" in
				"$WORKSPACE"|"$WORKSPACE"/*) relevant=1; break ;;
				esac
			done
		fi
		((relevant)) || continue

		case "$exe_base" in
		cc|cc1|gcc|g++|clang|clang++|ld|ld.lld|lld|cmake|meson)
			printf 'build:%s' "$pid"
			return 0
			;;
		pytest|py.test)
			printf 'test:%s' "$pid"
			return 0
			;;
		esac

		for arg in "${argv[@]:1}"; do
			script_base=${arg##*/}
			case "$arg:$script_base" in
			*/scripts/build-*:build-*|*/scripts/run-*qemu*:run-*qemu*)
				printf 'build:%s' "$pid"
				return 0
				;;
			*/tools/component-gen/*.py:*|tools/component-gen/*.py:*)
				printf 'build:%s' "$pid"
				return 0
				;;
			*/tests/*:test_*|tests/*:test_*|*:pytest|*:unittest)
				printf 'test:%s' "$pid"
				return 0
				;;
			esac
		done
	done
	return 1
}

active_reason=
case "$test_active" in
yes) active_reason=test-override ;;
no) active_reason= ;;
auto) active_reason=$(active_work || true) ;;
esac

if [[ -n "$active_reason" ]]; then
	write_state || reject state-write-failed
	decision active "$age" "$active_reason" 0
	exit 0
fi

# The retry interval is measured against the previous launch attempt, not
# against the moment its exit happens to be noticed.  Re-arming the hold on
# every exit observation would postpone continuation by another whole Job.
# Only a fully exited chain can consume this delay:  a nonzero cloud assistant exit
# execs the local OpenCode immediately inside the tracked wrapper, and any live
# cloud, local, build, test or KVM process was already reported active above.
retry_age=$((NOW - state_launch_at))
retry_in=$((RETRY_BACKOFF_SECONDS - retry_age))
((retry_in > 0)) || retry_in=0
retry_after_exit=0

if [[ "$state_launch_progress" == "$PROGRESS_ID" ]]; then
	if ((state_launch_pid > 0)); then
		# Nothing remains active, so this is the first observation that the
		# reserved launch exited without changing the progress identity.
		# Keep the original attempt time so the next eligible check retries
		# now instead of starting a fresh hold.
		state_launch_pid=0
		retry_after_exit=1
		write_state || reject state-write-failed
		audit launch-exit-observed \
			"progress=$PROGRESS_ID age=$age active=none launch=0" \
			"retry_age=$retry_age" "retry_in=$retry_in"
	fi

	if ((retry_in > 0)); then
		write_state || reject state-write-failed
		decision deduplicated "$age" none 0 "retry_in=$retry_in"
		exit 0
	fi
fi

prior_note=
if ((retry_after_exit)); then
	prior_note=prior_exit=observed
fi

if ((dry_run)); then
	state_launch_progress=$PROGRESS_ID
	state_launch_at=$NOW
	state_launch_pid=0
	write_state || reject state-write-failed
	decision would-launch "$age" none 0 ${prior_note:+"$prior_note"}
	exit 0
fi

# A missing or non-executable assistant binary is a cloud launch failure, not a
# supervisor rejection:  the wrapper falls through to the local OpenCode
# fallback.  The local fallback and wrapper prerequisites must still exist.
[[ -x "$OPENCODE_BIN" ]] || reject opencode-unavailable
[[ -x "$SETSID_BIN" ]] || reject setsid-unavailable
[[ -x "$BASH_BIN" ]] || reject bash-unavailable

prompt_temporary=$(mktemp "$STATE_DIR/.prompt.XXXXXX") ||
	reject prompt-create-failed
if ! cat >"$prompt_temporary" <<'EOF'
Work only in /workspaces/repository, the dedicated eunomia-bpf/ebpfos workspace.
Read AGENTS.md, .agents/skills/ebpfos-milestone-delivery/SKILL.md and the ONE
current TODO in docs/implementation.md completely before acting, then advance
the highest open outcome from actual raw KVM/test/commit evidence rather than
from plans. Stay on main in the authoritative worktree and preserve every
existing dirty change.
Codex does high-level prioritization, coordination and review only. Actual code
development and integration tests are entrusted to the existing configured
OpenCode models; combine different local models as useful (200k context each)
instead of a single one. If cloud Codex is unavailable or exits nonzero, the
local OpenCode fallback carries the same work through implementation,
integration and real KVM validation and commits and pushes it itself instead of
waiting for a coordinator. No agent is advisory-only or permission-restricted:
every agent may use full tools and commit and push coherent validated work;
there is no sole-writer or per-file ownership rule and no fixed multi-agent
quota. Do not prescribe granular repairs.
Prioritize the fastest load-bearing path to a real 4-vCPU KVM run where
successor-launched /bin/busybox echo EBPFOS succeeds. Minimize the Linux delta;
keep ordinary expansion source/LLVM-first and canonical eBPF post-handoff with
no native business-logic fallback. Use the pinned upstream Linux verifier and
x86_64 JIT, and do not create a project-specific verifier, JIT, interpreter, or
runtime code cache. Use focused incremental validation, do not substitute
diagnostics for real KVM behavior, do not treat scheduler-only or doc changes as
business progress, and commit and push each verified load-bearing step on main
immediately while preserving unrelated dirty work.

“你在给里面的 codex 的提示里面要明确要求用 opencode 里面的本地模型做实际的代码开发, 可用结合不同的模型, 不要只用一个, 上下文是 200k, 所以要注意; qwen 27b 和 qwen next 和 glm next 都可以用, codex 只负责回复别人, 统筹和高层次调度.”
“代码开发和集成测试也都交给本地模型。”
“10min 没活动也没进程在干活就应该继续啊?”
EOF
then
	rm -f -- "$prompt_temporary"
	reject prompt-write-failed
fi
chmod 600 -- "$prompt_temporary" || {
	rm -f -- "$prompt_temporary"
	reject prompt-permission-failed
}
mv -f -- "$prompt_temporary" "$PROMPT_FILE" || reject prompt-publish-failed

run_log="$LOG_DIR/codex-$NOW-$PROGRESS_ID.log"
if ! (set -o noclobber; : >"$run_log") 2>/dev/null; then
	reject run-log-exists
fi

# Reserve this progress identity before forking.  A supervisor crash can then
# suppress a retry until the attempt is one interval old, while the active-work
# scan above keeps a still-running chain from ever being launched twice.
state_launch_progress=$PROGRESS_ID
state_launch_at=$NOW
state_launch_pid=0
write_state || reject launch-reservation-failed
audit launch-reserved \
	"progress=$PROGRESS_ID age=$age active=none launch=1 log=${run_log##*/}" \
	${prior_note:+"$prior_note"}

# One detached wrapper process:  run the cloud assistant first, and if and only
# if assistant exits nonzero, immediately exec the local OpenCode fallback with
# the generated prompt passed as the final positional task message.  The
# exec keeps the tracked PID and this script's log, reservation, and lock
# semantics intact.
nohup "$SETSID_BIN" "$BASH_BIN" -c '
	"$1" exec \
		--model "$2" \
		--config "model_reasoning_effort=$3" \
		--dangerously-bypass-approvals-and-sandbox \
		--cd "$4" \
		- <"$5" && exit 0
	if ! prompt_content=$(cat "$5" && printf x); then
		exit 1
	fi
	exec "$6" run \
		--model "$7" \
		--auto \
		--dir "$8" \
		"${prompt_content%x}"
' agent-fallback \
	"$CODEX_BIN" "$CODEX_MODEL" "$CODEX_REASONING" "$WORKSPACE" \
	"$PROMPT_FILE" "$OPENCODE_BIN" "$OPENCODE_MODEL" "$WORKSPACE" \
	>>"$run_log" 2>&1 9>&- &
launch_pid=$!

state_launch_pid=$launch_pid
write_state || reject launched-state-write-failed
audit launched \
	"progress=$PROGRESS_ID age=$age active=none launch=1 pid=$launch_pid log=${run_log##*/}" \
	${prior_note:+"$prior_note"}
printf 'ebpfos-supervisor: event=launched progress=%s age=%s active=none launch=1 pid=%s log=%s%s\n' \
	"$PROGRESS_ID" "$age" "$launch_pid" "$run_log" "${prior_note:+ $prior_note}"
