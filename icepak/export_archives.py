"""Archive finished Icepak column projects as portable .aedtz files (guidance: use Export, not just saved files).
Usage: py export_archives.py <tag> [<tag> ...]   (run only when no batch is solving)"""
import sys, os, shutil
from ansys.aedt.core import Icepak
HERE = r"D:\Cold Plate Competition\icepak"; OUT = r"D:\Cold Plate Competition\submission\simulation"
os.makedirs(OUT, exist_ok=True)
for tag in sys.argv[1:]:
    ipk = None
    try:
        ipk = Icepak(project=os.path.join(HERE, tag + ".aedt"), design="stack", version="2025.2", student_version=True, non_graphical=True, new_desktop=True)
        if os.environ.get("RESOLVE") == "1":           # re-solve and SAVE so the archive carries the solved fields
            print(tag, "solved", ipk.analyze(setup="steady", cores=4), flush=True); ipk.save_project()
        dest = os.path.join(OUT, tag + ".aedtz")
        print(tag, "archive ->", ipk.archive_project(dest, include_external_files=True, include_results_file=True), flush=True)
    except Exception as e:
        print(tag, "FAILED", repr(e)[:300], flush=True)
    finally:
        if ipk is not None:
            try: ipk.release_desktop(close_projects=True, close_desktop=True)
            except Exception: pass
