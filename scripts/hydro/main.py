#from geodataview.hydro.dashboard import hydro_dashboard
from geodataview.dashboards import dashboards
from geodataview.hydro.hydro_data import HydroData
from geodataview.loading_tools import *
from geodataview.logs import setup_logging
from pathlib import Path

# Finds the station name in a file name: CR1000X_1A_PL_S2.dat -> 1A_PL_S2
#   \d        one digit: cover number (the 1 of 1A)
#   [AB]      one letter, A or B: the cover (1A, 1B)
#   _         a literal underscore
#   (?:SL|PL) SL or PL (slope or plateau); (?:...) groups the two options, | means "or"
#   _
#   [PS]      one letter, P or S
#   \d?       one optional digit (? = 0 or 1 time): S2, P1, or none
# r"..." is a raw string: Python passes the backslashes to the regex as they are.
STATION_PATTERN = r"\d[AB]_(?:SL|PL)_[PS]\d?"  # CR1000X_1A_PL_S2.dat -> 1A_PL_S2

def main():
    # Configure logging once
    # setup_logging(run_dir) write them to run_dir/run.log.
    setup_logging()
    user = Path.home()

    paths = load_paths(user / "Projects/paths.json", user) # json file in C:\Users\<user>\...
 
    files = resolve_files(source=paths.data_1a, pattern="*.dat")
    print(f"{len(files)} files found in {paths.data_1a}")

    hydro = HydroData(load_yaml(paths.metadata_1a))
    hydro.load_cr1000x(files, STATION_PATTERN)

    dfs = {
        #"VWC (m3/m3)": hydro.cs616_vwc(load_yaml(paths.cal_cs616_okane)),
        #"VWC (m3/m3)": hydro.tm5_vwc(load_yaml(paths.cal_5tm_okane)),
        #"Suction (kPa)": hydro.cs229_suction(load_yaml(paths.cal_cs229_okane)),
        #"Temperature (degC)": hydro.select("temperature"),
        #"CS616 period (us)": hydro.select("period"),
        #"CS229 delta T (degC)": hydro.select("delta_t"),
    }
    #hydro_dashboard(dfs).show(title="Hydro 1A")

    weather = load_weather(paths.weather)
    
    vwc = hydro.cs616_vwc(load_yaml(paths.cal_cs616_wsp))#.resample("1D").mean()
    suction = hydro.cs229_suction(load_yaml(paths.cal_cs229_okane))#.resample("1D").mean()
    #temperature = hydro.select("temperature")#.resample("1D").mean()

    dfs = {
        "VWC (m3/m3)": vwc, 
        "Suction (kPa)": suction, 
        #"Temperature (degC)": temperature
        }
    #dashboards.one_row_per_quantity(dfs, weather=None, title="Hydro 1A")
    dashboards.quantity_and_weather(dfs, weather, stations_metadata=hydro.metadata["stations"],
                                    positions=load_yaml(paths.station_pos), title="Hydro 1A")
    #dashboards.retention(vwc, suction)

if __name__ == "__main__":
    main()