## GeoDataView
A simple repo to loads and visualises geophysical and hydrogeological monitoring data in a practical way.

## Principles

- **`src/` is agnostic.** No site, station, user name or path in it. Instrument knowledge
  (file formats, sensor laws) is general and belongs here.
- **Specifics live outside `src/`:** in `scripts/<topic>/main.py`, in `paths.json` and in the
  metadata and calibration files, all kept outside the repo.
- **Raw data are read-only.** Nothing is written in a data folder.
- **pandas DataFrames between steps**, in one standard format per data type (below).
- **Empty init files.** __init__.py files are empty to simplify development

## Architecture

One folder per data type in `src/geodataview/`, each with its loader, its laws and its plots.

```
GeoDataView/
├─ src/geodataview/
│  ├─ loading_tools.py      load_paths, load_json, load_yaml, resolve_files
│  ├─ logs.py               setup_logging(run_dir=None): console (+ run_dir/run.log)
│  └─ hydro/
│     ├─ hydro_data.py      HydroData: read CR1000X files, name the columns, convert
│     ├─ calibration.py     sensor laws: CS616 and 5TM -> VWC, CS229 -> suction
│     └─ dashboard.py       Panel dashboard, takes {name: table}
├─ scripts/
│  └─ hydro/main.py         paths -> files -> HydroData -> dashboard
├─ journal.md               development journal: goals, decisions, next steps
├─ environment.yml
└─ pyproject.toml
```

**General rule** A folder in `scripts/` that becomes too specific moves to its own repo. A helper used
by two scripts moves to `src/`.

## How it works (hydro)

1. **Paths.** `paths.json`, outside the repo, lists the data folders, metadata and calibration
   files, relative to `user`. `load_paths` reads it: `paths.data_1a`, `paths.metadata_1a`...
2. **Load.** `HydroData(metadata).load_cr1000x(files, station_pattern)` reads the logger files,
   finds the station in each file name, names the columns from the site metadata and merges
   everything in `hydro.raw`. Values are not changed.
3. **Convert.** `hydro.cs616_vwc(calibration)`, `hydro.cs229_suction(...)`, `hydro.tm5_vwc(...)`
   return one table per quantity; `hydro.select("period")` returns raw values.
4. **Look.** The main puts the tables it wants in a dict, `hydro_dashboard(tables).show()`.

Data format: index `time`, columns `(station, type, depth_cm, location)`, plus `variable` for
`hydro.raw`. The site metadata format is described in the `HydroData` docstring.


## Run

```bash
conda env create -f environment.yml            # If venv not create
conda env update -f environment.yml --prune    # To update venv
conda activate geodataview
pip install -e .                               # once, so that `import geodataview` works everywhere
python scripts/hydro/main.py                   # opens the dashboard in the browser; Ctrl+C to stop
```