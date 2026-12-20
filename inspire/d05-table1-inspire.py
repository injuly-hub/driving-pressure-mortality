#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二篇 Step5 INSPIRE Table1 基线特征(按院内死亡分层)。真实数据,零编造。全ASCII输出。"""
import csv, sys, statistics as st
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
rows=list(csv.DictReader(open(Path(__file__).parent/"d02-analytic-cohort.csv",encoding="utf-8-sig")))
def f(x):
    try: return float(x)
    except: return None
def med_iqr(vals):
    vals=sorted(v for v in vals if v is not None)
    if not vals: return "NA"
    n=len(vals)
    q1=vals[int(0.25*(n-1))]; q3=vals[int(0.75*(n-1))]; md=st.median(vals)
    return f"{md:.1f} ({q1:.1f}-{q3:.1f})"
def n_pct(vals,cond):
    tot=len(vals); k=sum(1 for v in vals if cond(v))
    return f"{k} ({100*k/tot:.1f}%)" if tot else "NA"

groups={"all":rows,"alive":[r for r in rows if r["death"]=="0"],"dead":[r for r in rows if r["death"]=="1"]}
def col(key,fn):
    return {g:fn([f(r[key]) for r in rr]) for g,rr in groups.items()}

print("=== INSPIRE Table 1 (noncardiac, 全麻) ===")
print(f"N: all={len(groups['all'])} alive={len(groups['alive'])} dead={len(groups['dead'])}")
print(f"院内死亡率: {100*len(groups['dead'])/len(groups['all']):.2f}%\n")
print(f"{'变量':<28}{'全体':<22}{'存活':<22}{'死亡':<22}")
def line(label,key,kind):
    if kind=="mediqr":
        c=col(key,med_iqr)
    elif kind=="cont_median":
        c=col(key,med_iqr)
    print(f"{label:<28}{c['all']:<22}{c['alive']:<22}{c['dead']:<22}")
def line_npct(label,key,cond):
    c={g:n_pct([f(r[key]) for r in rr],cond) for g,rr in groups.items()}
    print(f"{label:<28}{c['all']:<22}{c['alive']:<22}{c['dead']:<22}")

line("年龄 median(IQR)","age","mediqr")
line_npct("男性 n(%)","sex",lambda v:v==1)
line("BMI median(IQR)","bmi","mediqr")
line_npct("ASA>=3 n(%)","asa3",lambda v:v==1)
line_npct("急诊手术 n(%)","emop",lambda v:v==1)
line("麻醉时长min median(IQR)","an_dur_min","mediqr")
line("动态驱动压PIP-PEEP median(IQR)","dp_dyn","mediqr")
line("静态驱动压Pplat-PEEP median(IQR)","dp_stat","mediqr")
line("PIP median(IQR)","pip","mediqr")
line("PEEP median(IQR)","peep","mediqr")
line("潮气量mL median(IQR)","vt","mediqr")
line("潮气量mL/kg median(IQR)","vtkg","mediqr")
line("机械能J/min median(IQR)","mp","mediqr")
line("IOH负荷AUT65 median(IQR)","aut65","mediqr")
line("EBL mL median(IQR)","ebl","mediqr")
line_npct("术中输血RBC n(%)","rbc",lambda v:v and v>0)
line_npct("术后机械通气 n(%)","postop_vent",lambda v:v==1)
