"""panel kit"""
import glob, os, re


def panel_built():
    """ids of the cars that are built with this kit: every panel/cars/<id>/build.py with a line INSTALLED = True. No shared list, so that
    several people can add cars at the same time. neon/finish.py refuses to overwrite these with the old builder"""
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cars", "*", "build.py"))
                  if re.search(r"^INSTALLED\s*=\s*True", open(p).read(), re.M))
