# Coding journal
The goal of this journal is to document the development of this project, notable the development decisions, what have been done and what need to be done.

## Daily template :

## 202X-XX-XX
Goal:
Done:
Decided:
Next:

## 2026-12-10
Goal: Work on the dashboard (legend, visual, tiny detail, building logic)
Done:
- legend plot added
Next:

## 2026-12-09
Goal: Check the calibrations, Implement CS229 and 5TM calibration, Run the dashboard on all stations and check the time series
Done: 
- Corrected paths.json import logic, user is retrieved using Path lib
- Check the calibrations : Done with VWC 1A_SL_S3, 4 CS616/229 same depth sensors (44, 73, 133 and 280) for 2022 data
- 5Tm cal implemented (same as CS616, simple polynomial)
- Change format of site.yaml, lysimeter now mapped among sensors, same for serial numbers
- Dashboard updated, need to check the code on it though 
- Implement CS229 calibration
Decided: switch metdata .json files to .yaml, more practical (allow comments) and doesn't change anything in the code (loaded as dicts)
Next: 
Improve the dashboard, do some checks and doc
- Run the dashboard on all stations and interpret.

## 2026-12-08
Goal: Check hydro code, develop visu scripts (panel ?), get a look at data
Done:
- Hydro code refactored: `hydro/hydro_data.py` (HydroData: load, name columns, convert), `calibration.py`, `dashboard.py`; `loading_tools.py` replaces `paths.py`, `loaders/` removed.
- First Panel dashboard: quantity, stations, sensor types, time window, resampling.
Decided:
- One folder per data type (hydro/, later ert/, das/), loader + conversions in one class.
- Station found with a regex defined in the main; columns matched by name from the site metadata.
- No default calibration: missing material -> warning, sensor removed.
- Dashboard takes a dict {name: DataFrame} built in the main.
Next:
- Run the dashboard on all stations and check the time series.
- Check the calibrations (identical to the 5TM one)
- Implement CS229 calibration, and 5TM ?

## 2026-12-07
Goal: Creating the repo, import hydrogeo data and visualize some
Done: Repo done, structure kinda final, need to check the code and finalize the code,  
Decided: 
- `loaders/hydro_loader.py`, **HydroLoader**: reads CR1000X files, merges, deduplicates, checks types, attaches site metadata. Never changes a value.
- `hydro/station.py`, **HydroStation**: holds one station's raw data; conversions (`cs616_to_vwc`, ...) return new dfs.
- `hydro/calibration.py`: generic sensor formulas, Series in, Series out.
- **Data format:** DataFrame, time index, MultiIndex columns `(type, depth_cm, location, quantity)`.
Next: Correct site.yaml format, fill the paths.json file, and start visualization framework (using panel and Altair ?)
