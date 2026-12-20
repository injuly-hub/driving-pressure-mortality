#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第十二篇 · Step 2 ─ 建分析集 (STROBE 级联)  [INSPIRE]
合并：d01 驱动压暴露+协变量 + IOH(aut65) + 手术大小(ebl/rbc) + 术后机械通气(中介)
输出：d02-analytic-cohort.csv + d02-STROBE-flow.txt
"""
import csv, math
from pathlib import Path
HERE=Path(__file__).resolve().parent
P11=HERE.parent.parent/"第十一篇-数据"/"分析"

def rd(path,key,enc="utf-8-sig"):
    d={}
    with open(path,encoding=enc,newline="") as f:
        for r in csv.DictReader(f): d[r[key]]=r
    return d

dp=rd(HERE/"d01-driving-pressure-perop.csv","op_id")
ioh=rd(P11/"01-IOH-burden-perop.csv","op_id")
ebl=rd(HERE/"d01c-ebl-rbc-perop.csv","op_id") if (HERE/"d01c-ebl-rbc-perop.csv").exists() else {}
med=rd(HERE/"d01b-ward-mediators.csv","subject_id")

def fnum(s):
    try: return float(s)
    except: return None

flow=[]
n0=len(dp); flow.append(f"起点: d01 有效驱动压台(noncardiac+General+PIP−PEEP≥3点) = {n0}")
rows=[]; drop_ioh=drop_cov=drop_age=0
for op,r in dp.items():
    # 携带 IOH
    a=ioh.get(op)
    aut65=fnum(a["aut65"]) if a else None
    if aut65 is None: drop_ioh+=1; continue
    age=fnum(r["age"]); w=fnum(r["weight"]); h=fnum(r["height"])
    if None in (age,w,h) or h<120 or h>210 or w<30 or w>200: drop_cov+=1; continue
    dur=fnum(r["an_dur_min"])
    if dur is None or dur<=0: drop_cov+=1; continue
    bmi=w/((h/100)**2)
    sid=r["subject_id"]
    m=med.get(sid,{})
    e=ebl.get(op,{})
    rows.append({"op_id":op,"subject_id":sid,"death":int(r["death"]),
        "dp_dyn":fnum(r["dp_dyn_med"]),"dp_stat":fnum(r["dp_stat_med"]),
        "frac_dp16":fnum(r["frac_dp16"]),"mp":fnum(r["mp"]),"has_pplat":int(r["has_pplat"]),
        "pip":fnum(r["pip_med"]),"peep":fnum(r["peep_med"]),
        "vt":fnum(r["vt_med"]),"vtkg":(fnum(r["vt_med"])/w if fnum(r["vt_med"]) else None),
        "aut65":aut65,"age":age,"sex":1 if r["sex"].upper().startswith("M") else 0,
        "bmi":bmi,"asa3":1 if r["asa"] in ("3","4","5") else 0,
        "emop":1 if str(r["emop"]).strip() in ("1","Y") else 0,
        "dept":r["department"],"an_dur_min":dur,
        "ebl":fnum(e.get("ebl_total")) if e else None,
        "rbc":1 if (e and fnum(e.get("rbc_total")) and fnum(e.get("rbc_total"))>0) else 0,
        "postop_vent":int(m.get("postop_vent",0)) if m else 0})
flow.append(f"排除 无IOH负荷配对 = {drop_ioh}")
flow.append(f"排除 协变量缺失/异常(age/身高体重/时长) = {drop_cov}")
flow.append(f"★最终分析集 N = {len(rows)}")
nd=sum(r["death"] for r in rows)
flow.append(f"院内死亡事件 = {nd} ({100*nd/len(rows):.2f}%)")
flow.append(f"有静态Pplat−PEEP子集 = {sum(r['has_pplat'] for r in rows)}")
flow.append(f"有EBL = {sum(1 for r in rows if r['ebl'] is not None)}")
flow.append(f"术后机械通气 = {sum(r['postop_vent'] for r in rows)}")

cols=list(rows[0].keys())
with open(HERE/"d02-analytic-cohort.csv","w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=cols); w.writeheader()
    for r in rows: w.writerow(r)
with open(HERE/"d02-STROBE-flow.txt","w",encoding="utf-8") as f:
    f.write("\n".join(flow)+"\n")
print("\n".join(flow))
