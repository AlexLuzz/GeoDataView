## GeoDataView
A simple repo to loads and visualises geophysical and hydrogeological monitoring data in a practical way.

## Principles

- **`src/` is agnostic.** No site, station, user name or path in it. Instrument
  knowledge (file formats, sensor laws) is general and belongs here.
- **Specifics live outside `src/`:** in `scripts/`, in the paths JSON and in the
  metadata files. Paths, data and metadata are outside the repo.
- **Raw data are read-only.** Outputs are never written inside a data folder.
- **Plain data between steps:** pandas DataFrames in a standard format.
- **Functions first.** Classes only where state is shared (loaders); plotting
  functions take an `ax` and forward `**kwargs` to matplotlib.
- **Empty init files.** __init__.py files are empty to simplify development

## Architecture

```
geodataview/
├─ src/geodataview/
│  ├─ logs.py             setup_logging(run_dir): console + run.log
│  ├─ loading_tools.py      load_paths, load_json, load_yaml, resolve_files
│  └─ hydro/
│     ├─ hydro_loader.py    HydroLoader: read CR1000X files, name the columns, convert
│     ├─ calibration.py     sensor laws: CS616 and 5TM -> VWC, CS229 -> suction
│     └─ dashboard.py       Panel dashboard, takes {name: table}
├─ scripts/
│  └─ hydro/main.py       paths -> load -> assemble -> dashboard
├─ journal.md             development journal: goals, decisions, next steps
├─ environment.yml
└─ pyproject.toml
```

**General rule** A folder in `scripts/` that becomes too specific moves to its own repo. A helper used
by two scripts moves to `src/`.

## How it works

1. **Paths.** A JSON file outside the repo lists data folders, parameter files and
   the output folder. Placeholders (`{home}`, `{onedrive}`, custom roots) make the
   same file work on several computers. `load_paths` checks that inputs exist.
2. **Run.** Each `scripts/<topic>/main.py` loads the paths, sets the parameters of
   the run (stations, period, options) and calls the scripts in order:
   `python -m scripts.hydro_visu.main` from the repo root.
3. **Load.** A loader reads the raw files of one hardware format, merges and cleans
   them (cleaning is logged), and returns the standardardized format.
4. **Plot and report.** Scripts assemble pages from the basic plotting functions and
   write figures and reports to a dated folder under the project output folder,
   together with `run.log`.
5. RUN `pip install -e .` BEFORE RUNNING ANYTHING ELSE
