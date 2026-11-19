"""Wait until no slice_stack2 run is active, then run the given job files in order with batch.py."""
import subprocess, sys, time
def busy():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Process -Filter \"name='python.exe'\").CommandLine"], capture_output=True, text=True).stdout
    return "slice_stack2" in out
while busy(): time.sleep(15)
for jf in sys.argv[1:]:
    subprocess.run(["py", r"D:\Cold Plate Competition\icepak\batch.py", jf])
