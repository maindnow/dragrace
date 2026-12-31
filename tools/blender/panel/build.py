"""python3 panel/build.py <car> [raw] [key=value ...]   raw: unreduced GLB in $NEON_SCRATCH/raw for the previews; without it the finished GLB + LOD go to $NEON_OUT"""
import importlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

if __name__ == "__main__":
    a = sys.argv[1:]
    m = importlib.import_module(f"panel.cars.{a[0]}.build")
    car = m.build(**dict(q.split("=") for q in a[1:] if "=" in q))
    car.finish(raw="raw" in a, **getattr(m, "FINISH", {}))
