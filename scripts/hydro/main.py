from geodataview.paths import load_paths
from geodataview.loaders.hydro_loader import HydroLoader
import json

def main():
    paths = load_paths("paths.json")
    run_dir = paths.output / "MCM_CR1000X"
    run_dir.mkdir(parents=True, exist_ok=True)
    
    site = json.loads(paths.site_1a.read_text(encoding="utf-8"))
    cal_cs616 = json.loads(paths.cs616_wsp.read_text(encoding="utf-8"))

    stations = HydroLoader(site).load_cr1000x(paths.cr1000x_1a)

    for name, station in stations.items():
        station = station.between(start="2021-01-01")
        period = station.get("CS616", "period")      # raw, to look at
        vwc = station.cs616_to_vwc(cal_cs616)
        temperature = station.get("CS229", "temperature")
    
if __name__ == "__main__":
    main()