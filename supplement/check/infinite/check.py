"""Three independent exact arithmetic stages for the infinite ranges."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "common"))
from launch import python

if __name__ == "__main__":
    for file in ["omitter.py", "scaled.py", "short.py"]:
        python(here / file)
    print("PASS infinite ranges")
