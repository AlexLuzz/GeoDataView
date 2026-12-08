# Coding journal
The goal of this journal is to document the development of this project, notable the development decisions, what have been done and what need to be done.

## Daily template :

## 202X-XX-XX
Goal:
Done:
Decided:
Next:


## 2026-12-08
Goal: Check hydro code, develop visu scripts (panel ?), get a look at data
Done:
Decided:
Next:

## 2026-12-07
Goal: Creating the repo, import hydrogeo data and visualize some
Done: Repo done, structure kinda final, need to check the code and finalize the code,  
Decided: 
- `loaders/hydro_loader.py`, **HydroLoader**: reads CR1000X files, merges, deduplicates, checks types, attaches site metadata. Never changes a value.
- `hydro/station.py`, **HydroStation**: holds one station's raw data; conversions (`cs616_to_vwc`, ...) return new tables.
- `hydro/calibration.py`: generic sensor formulas, Series in, Series out.
- **Data format:** DataFrame, time index, MultiIndex columns `(type, depth_cm, location, quantity)`.
Next: Correct site.yaml format, fill the paths.json file, and start visualization framework (using panel and Altair ?)
