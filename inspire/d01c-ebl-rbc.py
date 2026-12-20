import sys
from collections import defaultdict
# ebl=术中累计估计失血(取最大值,因累计量);rbc=输血单位(取总和)
ebl=defaultdict(float); rbc=defaultdict(float); seen=set()
for line in sys.stdin:
    p=line.rstrip("\n").split(",")
    if len(p)<5: continue
    op=p[0]; it=p[3]
    try: v=float(p[4])
    except: continue
    if it=="ebl":
        if v>ebl[op]: ebl[op]=v
        seen.add(op)
    elif it=="rbc":
        rbc[op]+=v; seen.add(op)
import csv
with open("d01c-ebl-rbc-perop.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["op_id","ebl_total","rbc_total"])
    for op in seen: w.writerow([op, ebl.get(op,""), rbc.get(op,0)])
sys.stderr.write(f"DONE ops={len(seen)}\n")
