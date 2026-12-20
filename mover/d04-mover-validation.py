#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二篇 · Step 4 ─ MOVER 外部验证
动态驱动压 PIP-PEEP -> 院内死亡(DISCH_DISP=Expired)。复现 INSPIRE 主效应。
暴露:MOVER flowsheet PIP/PEEP(中位相减);结局+协变量:patient_information;IOH:m01。
全ASCII输出。"""
import csv, math, sys, re
import numpy as np, statsmodels.api as sm
from collections import defaultdict
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
MV=Path("../../第十一篇-数据/MOVER")
P11=Path("../../第十一篇-数据/MOVER分析")

# 1) 通气: log_id -> 中位 PIP/PEEP/VT
agg=defaultdict(lambda: defaultdict(list))
with open(MV/"intraop_vent_file1.csv",encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        try: v=float(r["value"])
        except: continue
        agg[r["log_id"]][r["item"]].append(v)
import statistics
vent={}
for lid,d in agg.items():
    pip=[x for x in d.get("pip",[]) if 5<=x<=70]
    peep=[x for x in d.get("peep",[]) if 0<=x<=25]
    vt=[x for x in d.get("vt",[]) if 50<=x<=2000]
    if len(pip)<3 or len(peep)<1: continue
    dp=statistics.median(pip)-statistics.median(peep)
    if not (3<=dp<=60): continue
    vent[lid]={"dp":dp,"pip":statistics.median(pip),"peep":statistics.median(peep),
               "vt":statistics.median(vt) if vt else None}
print(f"MOVER 有效驱动压 log_id={len(vent)}")

# 2) IOH
ioh={}
with open(P11/"m01-IOH-burden.csv",encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        try: ioh[r["log_id"]]=float(r["aut65"])
        except: pass

# 3) patient_information: 结局+协变量
def parse_ht(s):
    m=re.match(r"(\d+)'\s*(\d+)",s or "")
    if m: return (int(m.group(1))*12+int(m.group(2)))*2.54
    return None
pats={}
with open(MV/"EPIC_EMR/EMR/patient_information.csv",encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        lid=r["LOG_ID"]
        try: age=float(r["BIRTH_DATE"])
        except: continue
        wt_oz=None
        try: wt_oz=float(r["WEIGHT"])
        except: pass
        wt=wt_oz*0.0283495 if wt_oz else None   # 盎司->kg
        ht=parse_ht(r["HEIGHT"])
        try: asac=float(r["ASA_RATING_C"])
        except: asac=None
        dur=None
        pats[lid]={"death":1 if r["DISCH_DISP"].strip()=="Expired" else 0,
            "age":age,"wt":wt,"ht":ht,
            "sex":1 if r["SEX"].strip().lower().startswith("m") else 0,
            "asa3":1 if (asac and asac>=3) else 0,
            "anes":r["PRIMARY_ANES_TYPE_NM"].strip(),
            "icu":1 if r.get("ICU_ADMIN_FLAG","").strip()=="Yes" else 0}

# 4) 合并
rows=[]
for lid,v in vent.items():
    p=pats.get(lid); a=ioh.get(lid)
    if p is None or a is None: continue
    if p["anes"]!="General": continue
    if None in (p["age"],p["wt"],p["ht"]) or p["ht"]<120 or p["ht"]>210 or p["wt"]<30 or p["wt"]>250: continue
    bmi=p["wt"]/((p["ht"]/100)**2)
    rows.append({"lid":lid,"death":p["death"],"dp":v["dp"],"pip":v["pip"],
        "vtkg":(v["vt"]/p["wt"] if v["vt"] else None),
        "aut65":a,"age":p["age"],"sex":p["sex"],"asa3":p["asa3"],"bmi":bmi})
N=len(rows); yd=sum(r["death"] for r in rows)
print(f"MOVER 外验分析集 N={N}  死亡={yd} ({100*yd/N:.2f}%)")
if N<500: print("样本不足"); sys.exit()
# 落盘队列供 Table1 使用(真实数据)
with open(Path(__file__).parent/"d04-mover-cohort.csv","w",newline="",encoding="utf-8") as fo:
    w=csv.DictWriter(fo,fieldnames=["lid","death","dp","pip","vtkg","aut65","age","sex","asa3","bmi"])
    w.writeheader()
    for r in rows: w.writerow(r)

def col(k): return np.array([r[k] if r[k] is not None else np.nan for r in rows],float)
def zc(x): x=np.asarray(x,float); return (x-np.nanmean(x))/np.nanstd(x)
y=col("death"); dp=col("dp"); dpz=zc(dp); dp_sd=np.nanstd(dp)
age=zc(col("age")); sex=col("sex"); asa3=col("asa3"); bmi=zc(col("bmi"))
vtkg=zc(col("vtkg")); lioh=zc(np.log1p(col("aut65"))); pip=zc(col("pip"))
def fit(xc,label):
    X=sm.add_constant(np.column_stack(xc)); ok=~np.isnan(X).any(axis=1)
    m=sm.Logit(y[ok],X[ok]).fit(disp=0)
    b,se,p=m.params[1],m.bse[1],m.pvalues[1]
    print(f"  {label:40s} n={int(ok.sum())} OR/SD={math.exp(b):.3f} ({math.exp(b-1.96*se):.3f}-{math.exp(b+1.96*se):.3f}) p={p:.1e} [OR/+5={math.exp(b*5/dp_sd):.3f}]")
print(f"\n=== MOVER: 动态ΔP(PIP-PEEP) -> 院内死亡 (1SD={dp_sd:.2f}cmH2O) ===")
fit([dpz,age,sex,asa3], "调 年龄/性别/ASA")
fit([dpz,age,sex,asa3,lioh], "+IOH")
fit([dpz,age,sex,asa3,lioh,bmi,vtkg], "+BMI+潮气量/kg (对标INSPIRE M3)")
fit([dpz,age,sex,asa3,lioh,bmi,vtkg,pip], "+峰压PIP")
# 剂量反应
print("\n=== MOVER 剂量反应(ΔP四分位粗死亡率) ===")
qs=np.nanpercentile(dp,[25,50,75]); qc=np.digitize(dp,qs)
for q in range(4):
    m=qc==q
    print(f"  Q{q+1} ΔP[{dp[m].min():.0f}-{dp[m].max():.0f}] n={int(m.sum())} 死亡={100*y[m].mean():.2f}%")
