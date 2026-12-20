import sys, gzip, csv
from collections import defaultdict
from pathlib import Path
WV=Path("../../第十一篇-数据/INSPIRE/ward_vitals.csv.gz")
flag=defaultdict(lambda:{"vent":0,"crrt":0,"ecmo":0})
with gzip.open(WV,"rt",encoding="utf-8-sig",newline="") as f:
    rd=csv.reader(f); next(rd,None)
    for row in rd:
        if len(row)<4: continue
        sid=row[0]; it=row[2]
        if it in ("vent","crrt","ecmo"):
            try: v=float(row[3])
            except: continue
            if v==1: flag[sid][it]=1
with open("d01b-ward-mediators.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["subject_id","postop_vent","postop_crrt","postop_ecmo"])
    for sid,d in flag.items(): w.writerow([sid,d["vent"],d["crrt"],d["ecmo"]])
sys.stderr.write(f"DONE subjects_with_any={len(flag)}\n")
