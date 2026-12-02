# Wine userland input, 2026-12-02

Question: run a Windows program that accesses memory below the machine's mmap_min_addr in a selected Wine process tree, with a peer retaining the machine setting in the same Native guest.

Setup: kernel c6426300d8; retained Native at /workspaces/store/trees/edit-loop-native/inputs/native.bzImage. Wine is a distribution userland dependency in a workload data volume produced by tools.kvm_guest.data_disk. No boot image or kernel is built. The comparison is Native and Native plus the existing cap_mmap_addr component. The planned cohort is seven boots per arm, once, after a real application preflight.

Preparation observations before job3419:

| Observed item | Value |
|---|---:|
| Ubuntu wine64 archive candidate | 9.0~repack-4build3 |
| Wine files in retained compilation root /usr/lib/wine | 0 |
| Host dry-run exit status | 0 |
| Host MemAvailable, GiB reported by free -g | 22 |
| Application preflight boots | 0 |
| Cohort boots | 0 |

The existing 2026-11-23 Wine registry records contain 16 workers, 16,384 matched registry values and zero import/query errors across both machine settings and scoped settings. The page-zero probe in that workload is a separate Linux ctypes mmap call. Those records remain unchanged.

Source observations: Wine 9.0's Wine64 preloader reserves its first DOS range at 0x10000. Its DOS allocator attempts page zero but can return a range starting at 4096 after that mapping fails. Wine 9.0 dispatches DOS executables to DOSBox. A custom PE64 allocator test is not an unchanged Wine test or a legacy application; no such test is used as the application's cohort input here. That preparation record preceded application selection.

Sources:

- https://github.com/wine-mirror/wine/blob/wine-9.0/loader/preloader.c
- https://github.com/wine-mirror/wine/blob/wine-9.0/dlls/ntdll/unix/virtual.c
- https://github.com/wine-mirror/wine/blob/wine-9.0/dlls/krnl386.exe16/dosmem.c
- https://github.com/wine-mirror/wine/blob/wine-9.0/programs/winevdm/winevdm.c

Preparation command is in config.json; host-dry-run.json retains the producer's preparation preview. Job3418 returned0 and produced a4294967296-byte workload volume,4689 installed files and424 source files. The application is the unchanged x64/7za.exe member of the publisher's7z1604-extra.7z. The machine minimum is explicitly8388608bytes for this application comparison, and the peer requests4194304bytes as its mapping address. This comparison does not measure page-zero, DOS/Win16 or the default4096-byte setting. Next: machine/scoped application preflight, then the single seven-boot-per-arm cohort. The program's exit/output check, peer mmap result during publication, publication/restoration entry counts and load tiers are recorded per boot.


## Application input and command

7-Zip16.04 x64 standalone console, published2016-10-04. Download: https://www.7-zip.org/a/7z1604-extra.7z ; source: https://www.7-zip.org/a/7z1604-src.7z ; member:x64/7za.exe. The preparation helper extracts the member with the prebuilt Linux7zz23.01 from https://www.7-zip.org/a/7z2301-linux-x64.tar.xz . No application is compiled or modified.

| PE observation | Value |
|---|---:|
| File bytes | 1075712 |
| Machine | 34404 |
| ImageBase | 4194304 |
| Characteristics | 35 |
| Base relocation directory RVA | 0 |
| Base relocation directory bytes | 0 |
| Configured machine mmap_min_addr | 8388608 |
| Peer requested mapping address | 4194304 |

Each boot initializes one Wine prefix at4096, records seed/wineserver wait exit statuses, then sets the machine minimum to8388608 before the application. The selected process launches Windows7za.exe to create a7z archive, test it, and extract its contents to stdout for byte comparison. The input is4096 repetitions of `case1-wine-7zip-16.04\n`. The first two operations check the program's `Everything is Ok` output; extraction checks every byte. A separately started unprivileged peer waits for the selected wrapper's signal and acknowledges its mapping observation before the wrapper exits and the scoped publication is restored. New Wine processes launch from that wrapper after the seed server wait has returned.

Host dry run: both generated shells parsed,21 staged files per arm,4vCPU,2048MiB,0 guest boots. Raw Windows stdout/stderr and per-operation statuses are retained per boot. Failure attribution is limited to the recorded stderr; the experiment does not assume which startup mapping produced an error.

```sh
python3 -m tools.eval.scopes.runner --tree /workspaces/store/trees/edit-loop-native --raw /workspaces/repository/results/case1-wine-20261202-preflight --image native --arms machine-off,process-on --boots 1 --wine-data-disk /workspaces/store/apps/wine-20261202/workload-data.ext4 --wine-config experiments/case1-per-process-config/wine-20261202/config.json wine
```

The cohort uses the same command with `--boots 7` and a new raw directory `results/case1-wine-20261202-cohort`. Each cohort arm runs once. Its boot rows contain application exit/output checks, peer address/result/errno, publication/restoration entries and the loader's tier counts.


## Preflight job3419

Code81c4515c18, trial1796212836883989560, worker returncode0. Both boot rows record `RuntimeError: run guest incomplete`. Their raw directories and exception text are retained in [preflight-3419/results.csv](preflight-3419/results.csv); the two serial transcripts are beside it. No boot is removed.

| Arm | Boots attempted | Console inactivity seconds | Recovered application JSON files | Recovered peer JSON files | Recovered publication JSON files |
|---|---:|---:|---:|---:|---:|
| machine-off | 1 | 600 | 0 | 0 | 0 |
| process-on | 1 | 600 | 0 | 0 | 0 |

Each serial transcript prints CASE_REALTIME_START followed by `guest console inactive for 600s`. Program exit/output, peer mmap and publication/restoration/tier fields are absent from the recovered files; no zeros are substituted for those fields.

Host readelf observation on the retained input's usr/bin/python3.12: ELF Type EXEC, first LOAD virtual address0x400000. The job3419 launch command sets8388608 before invoking setpriv followed by Python. The next preflight moves the uid change into the loaded Python controller: setgroups([]), setgid(65534), setuid(65534), before Wine execution or the peer mmap. Wine64 and wineserver64 are PIE executables. The application, input bytes, machine setting, component, peer request, kernel and boot image are unchanged. This is a new preflight directory; the two job3419 boot directories remain.


## Preflight job3420

Code4c0ef091f0, trial1796214498845835963, worker returncode0,2boots. Per-boot and per-operation numbers are in [preflight-3420/results.csv](preflight-3420/results.csv). Both boot records name the retained Native image,4vCPU and2048MiB. Machine readbacks before/after the application are8388608/8388608 in both boots; application and peer UIDs are65534. Both seed exit statuses and both seed wineserver wait statuses are0.

| Arm | Archive/test/extract exit statuses | Output checks | Extracted bytes | Extracted byte match | Peer mapped/errno | Published/restored entries | Actual verified/trusted programs |
|---|---|---|---:|---:|---|---|---|
| machine-off | 24/24/24 | 0/0/0 | 0 | 0 | 0/1 | 0/0 | 0/0 |
| process-on | 0/0/0 | 1/1/1 | 90112 | 1 | 0/1 | 1/1 | 0/1 |

Machine-arm stderr (71bytes for each of the3commands) is preserved as emitted:

```text
wine: failed to create main module for L"Z:\\7za.exe", status c0000018
```

Scoped archive and test stdout both contain `Everything is Ok`; the archive is250bytes, its input90112bytes. Extraction stdout is90112bytes and equals every byte of the source pattern. All3scoped stderr streams contain0bytes. The peer requests4194304 in both boots. Its start/finish timestamps lie between the selected wrapper's start/finish timestamps in both records; the peer acknowledgment precedes wrapper exit and restoration.

The scoped publication receipt records returncode0, publication_error0, restoration_error0, linked_entries1 and restored_entries1. Its loaded_programs is verified0/trusted1, and the loaded copy records execution_tier=trusted. The receipt also retains the separate function label tier=verified and function_counts.verified=1. The table reports the actual execution/load tier; the verifier log includes `trusted kernel tier: safety proof skipped` and processed0instructions. These observations do not establish a normal-verifier proof.

The original program stdout/stderr, QEMU arguments and full publication receipt are retained alongside each arm's wine-results.json in preflight-3420. The2job3419 boot records remain beside these2new boot records. The cohort command keeps the same application, input, machine setting, component and image, with7boots per arm and a new raw directory.


## Cohort job3421

Job3421, trial1796215000685235966, submitted commit00bed7f9d64f852774cebcdbc4d435d593326f90, worker returncode0. The single cohort contains14boots:7machine-off and7process-on. [cohort-3421/results.csv](cohort-3421/results.csv) records every boot with job/trial/run_commit, command statuses, output checks, mapping result/errno, publication/restoration counts, actual tiers and raw paths. [cohort-3421/job.json](cohort-3421/job.json) retains the submitted command. Each arm/boot directory retains its original Windows stdout/stderr, wine-results.json and QEMU arguments; the scoped directories also retain publication.json.gz.

All14QEMU argument records select the retained Native image, enable KVM, use4vCPU and2048MiB. The14machine readbacks before/after remain8388608/8388608. The14selected and14peer UIDs are65534. All14seed exits,14seed server-wait exits and14selected server-wait exits are0. The Windows input is90112bytes per boot. The peer requests4194304 in all14boots.

| Arm | Boot | Archive/test/extract exits | Output checks | Extracted bytes | Peer mapped/errno | Published/restored entries | Actual verified/trusted |
|---|---|---|---|---:|---|---|---|
| machine-off | boot-00 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-01 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-02 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-03 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-04 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-05 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| machine-off | boot-06 | 24/24/24 | 0/0/0 | 0 | 0/1 | 0/0 | —/— |
| process-on | boot-00 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-01 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-02 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-03 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-04 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-05 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |
| process-on | boot-06 | 0/0/0 | 1/1/1 | 90112 | 0/1 | 1/1 | 0/1 |

The machine arm does not invoke publication; its0/0entry counts are the unbound control, and its tier fields remain empty in the CSV. The21machine-arm commands return24 and their output checks are0. The21scoped commands return0 and their output checks are1. Each of the7scoped extraction streams contains90112bytes equal to the complete input pattern, totaling630784extracted bytes. All42command statuses agree between the boot CSV and guest JSON; the raw output checks are retained for all42commands.

Machine-arm stderr is retained without rewriting. The first boot/first command emits:

```text
wine: failed to create main module for L"Z:\\7za.exe", status c0000018
```

All14peer mappings return mapped0/errno1. The14peer start/finish intervals lie within their selected wrappers' intervals. Each scoped peer acknowledgment occurs before wrapper exit; the loader restores after wrapper exit. Each of7scoped receipts records publication_returncode0, publication_error0, restoration_error0, linked_entries1, restored_entries1 and loaded_programs verified0/trusted1. Across the7scoped boots:7entry publications,7entry restorations,0verified and7trusted program loads. Each loaded copy records execution_tier=trusted; the receipt's separate function label remains tier=verified. The verifier log records safety proof skipped and processed0instructions. These are trusted execution counts, not normal-verifier proof counts.

The job3419 and3420records remain. This is one14boot cohort with no rerun. The recorded machine setting is8388608 and the Windows ImageBase4194304; these observations do not cover the default4096setting, page zero or DOS/Win16. No throughput or performance ratio is reported.

The14selected_boot_image observations are identical: Native path /workspaces/store/trees/edit-loop-native/inputs/native.bzImage,5006336bytes,mtime_ns1795538530625405583. [Result reconciliation](cohort-3421/result-review.md) records14/14boot rows,42/42command statuses compared,0omitted boots and0artifact byte differences. The recorded CSV also retains the boot image size and mtime per boot.
