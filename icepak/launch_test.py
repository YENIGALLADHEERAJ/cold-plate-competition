"""Check that PyAEDT can start Icepak (Electronics Desktop Student 2025 R2) without the GUI."""
import time, traceback
t0 = time.time()
try:
    from ansys.aedt.core import Icepak
    ipk = Icepak(project=r"D:\Cold Plate Competition\icepak\launch_test.aedt", design="test",
                 version="2025.2", student_version=True, non_graphical=True, new_desktop=True, close_on_exit=True)
    print("Icepak started in %.0f s; AEDT version:" % (time.time() - t0), ipk.desktop_class.aedt_version_id)
    box = ipk.modeler.create_box([0, 0, 0], [1, 1, 1], name="probe", material="copper")
    print("created box:", box.name, "material", box.material_name)
    ipk.save_project()
    ipk.release_desktop(close_projects=True, close_desktop=True)
    print("OK, total %.0f s" % (time.time() - t0))
except Exception:
    traceback.print_exc()
