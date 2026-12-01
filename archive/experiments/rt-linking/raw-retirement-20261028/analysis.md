# Retire published RT raw outputs during disk pressure

The maintainer's disk-emergency instruction asks workstreams to delete raw outputs
once their analysis and CSVs are pushed, and to create no new output larger
than 1 GB until the hourly check reports more than 30 GB free. This step
removes only RT's untracked result paths. It changes no compiler, library,
kernel or execution verdict and runs no guest or image build.

The inventory contains 611 RT result paths, totaling 15,396,725,655 logical
bytes. For each candidate, publication is checked against the fetched
`origin/main` commit recorded in `config.json`: its exact run name must occur
in a committed experiment `analysis.md`, with CSV files committed beside that
analysis. `results.csv` records each path, size, disposition and matching
analysis. Tracked paths and open files are excluded. Prior result claims and
CSV extracts remain committed; this retirement does not rerun their tests.

The completed cleanup removes 387 paths totaling 12,397,277,520 logical bytes.
It leaves 193 paths without that publication match and 31 symlinks to node-disk
outputs. A guard stopped at the first such symlink; the completed pass retains
all symlinks and records already completed deletions from the saved inventory.
Reusable catalogs from component runs are copied before deletion into
`/workspaces/rt-inputs/retained-component-catalogs-20261028/`. Their 659,113,830
bytes, original paths and hashes are recorded in `retained-inputs.csv`. Every
individual copied file is below 1 GB. Existing prepared inputs stay in
`/workspaces/rt-inputs`; other workstreams' outputs are untouched.

The initial `df -h /workspaces` observation reports 31G available; the final
observation reports 45G (47,581,003,776 available bytes at extraction). Other
workstreams are cleaning the same filesystem, so this change in shared free space
is not attributed solely to RT. Deleted logical bytes likewise are not a
measurement of physical blocks reclaimed. The hourly report has not been
observed here; the restriction on new outputs above 1 GB remains in force.
All new committed records are below 1 MB. Earlier experiment prose describing
raw files as retained records their state at publication; the per-path CSV
here records their subsequent removal.
