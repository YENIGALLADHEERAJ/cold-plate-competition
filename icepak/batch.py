"""Sequential Icepak batch: py batch.py jobs.txt   (each line: xcol spec die)"""
import sys, os, json, subprocess, time
HERE = r"D:\Cold Plate Competition\icepak"
lines = list(open(sys.argv[1]))
if len(sys.argv) > 2 and sys.argv[2] == "reverse": lines = lines[::-1]
for line in lines:
    if not line.strip() or line.startswith("#"): continue
    parts = line.split(); x, spec, die = parts[:3]; mz = parts[3] if len(parts) > 3 else "0.3"; rg = parts[4] if len(parts) > 4 else ""
    tag = "st2_x%g_%s_d%g" % (float(x), spec.replace(",", "-").replace("+", "_"), float(die)) + ("" if float(mz) == 0.3 else "_mz%g" % float(mz)) + ("" if not rg else "_rg" + rg.replace(",", "-"))
    rj = os.path.join(HERE, tag + "_result.json")
    if os.path.exists(rj) and "die_T" in json.load(open(rj)) and not isinstance(json.load(open(rj))["die_T"], str):
        print("skip", tag, flush=True); continue
    lg_path = os.path.join(HERE, tag + ".log")
    if os.path.exists(lg_path) and time.time() - os.path.getmtime(lg_path) < 60:
        print("busy (another batch)", tag, flush=True); continue
    t0 = time.time()
    with open(os.path.join(HERE, tag + ".log"), "w") as lg:
        try: subprocess.run(["py", os.path.join(HERE, "slice_stack2.py"), x, spec, die, mz] + ([rg] if rg else []), stdout=lg, stderr=subprocess.STDOUT, timeout=1800)
        except subprocess.TimeoutExpired: print("TIMEOUT", tag, flush=True)
    subprocess.run("taskkill /F /IM ansysedtsv.exe", shell=True, capture_output=True)   # free the single student session
    ok = os.path.exists(rj) and "error" not in json.load(open(rj))
    print("%s %s %.0fs" % ("done" if ok else "FAIL", tag, time.time() - t0), flush=True)
