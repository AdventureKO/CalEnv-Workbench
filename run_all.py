"""One-command reproducible runner for the unified CalEnv Workbench."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    ROOT / "src" / "water_epanet.py",
    ROOT / "src" / "water_safer_gis.py",
    ROOT / "src" / "fetch_epa_air.py",
    ROOT / "src" / "air_naaqs.py",
    ROOT / "src" / "stormwater_lid.py",
    ROOT / "src" / "build_workbench.py",
]

for script in SCRIPTS:
    print(f"\n>>> Running {script.name} ...")
    subprocess.check_call([sys.executable, str(script)])

print(f"\nCalEnv Workbench build complete! Open: {ROOT / 'index.html'}")
