from geodataview.paths import load_paths

paths = load_paths("paths.json")
run_dir = paths.output / "MCM_CR1000X"
#run_dir.mkdir(parents=True, exist_ok=True)
print(run_dir)