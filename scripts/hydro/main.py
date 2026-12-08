from geodataview.hydro.dashboard import hydro_dashboard
from geodataview.hydro.hydro_data import HydroData
from geodataview.loading_tools import load_json, load_paths, load_yaml
from geodataview.logs import setup_logging

def main():
    # Configure logging once
    # setup_logging(run_dir) write them to run_dir/run.log.
    setup_logging()

    paths = load_paths("C:/Users/alexi/Projects/paths.json")

    hydro = HydroData(load_yaml(paths.metadata_1a))
    hydro.load_cr1000x(paths.data_1a)

    tables = {
        "VWC (m3/m3)": hydro.cs616_vwc(load_json(paths.cal_cs616_wsp)),
        #"Suction (kPa)": hydro.cs229_suction(load_json(paths.cal_cs229)),
        #"Temperature (degC)": hydro.select("temperature"),
        #"CS616 period (us)": hydro.select("period"),
    }
    hydro_dashboard(tables).show(title="Hydro 1A")

if __name__ == "__main__":
    main()