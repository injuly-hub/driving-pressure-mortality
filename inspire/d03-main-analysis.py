#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二篇 · Step 3 ─ 主分析 [INSPIRE 推导]
主暴露=动态驱动压 dp_dyn(PIP-PEEP,跨队列共同);refinement=静态 dp_stat(Pplat-PEEP)
结局=院内死亡。患者层聚类稳健SE。递进调整+剂量反应+中介(术后机械通气)+机械能+E-value。
全部ASCII输出(避Windows GBK)。"""
import csv, math, sys
import numpy as np, statsmodels.api as sm
sys.stdout.reconfigure(encoding="utf-8")

rows=[]
with open("d02-analytic-cohort.csv",encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        try:
            rows.append({k:(float(v) if k not in("op_id","subject_id","dept") and v!="" else v)
                         for k,v in r.items()})
        except: pass
N=len(rows); grp=np.array([r["subject_id"] for r in rows])
y=np.array([r["death"] for r in rows],float)
print(f"分析集 N={N}  死亡={int(y.sum())} ({100*y.mean():.2f}%)  患者数={len(set(grp))}")

def col(k): return np.array([r[k] if r[k]!="" else np.nan for r in rows],float)
def zc(x):
    x=np.asarray(x,float); m=np.nanmean(x); s=np.nanstd(x)
    return (x-m)/s
dp=col("dp_dyn"); dp_z=zc(dp); dp_sd=np.nanstd(dp)
age=zc(col("age")); sex=col("sex"); asa3=col("asa3"); emop=col("emop")
ldur=zc(np.log(np.clip(col("an_dur_min"),1,None)))
lioh=zc(np.log1p(col("aut65"))); bmi=zc(col("bmi")); vtkg=zc(col("vtkg"))
pip=zc(col("pip")); peep=zc(col("peep"))

def fit(xcols, label, y=y, grp=grp):
    X=sm.add_constant(np.column_stack(xcols))
    ok=~np.isnan(X).any(axis=1)
    m=sm.Logit(y[ok],X[ok]).fit(disp=0, cov_type="cluster",
                                cov_kwds={"groups":grp[ok]})
    b,se,p=m.params[1],m.bse[1],m.pvalues[1]
    orr=math.exp(b); lo,hi=math.exp(b-1.96*se),math.exp(b+1.96*se)
    # per +5 cmH2O
    b5=b*(5.0/dp_sd); or5=math.exp(b5)
    print(f"  {label:46s} n={int(ok.sum()):5d} OR/SD={orr:.3f} ({lo:.3f}-{hi:.3f}) p={p:.1e}  [OR/+5cmH2O={or5:.3f}]")
    return m,orr,lo,hi

print("\n=== 主暴露: 动态驱动压 PIP-PEEP -> 院内死亡 (每+1SD; 患者聚类SE) ===")
print(f"  (ΔP 1SD = {dp_sd:.2f} cmH2O)")
fit([dp_z,age,sex,asa3,emop,ldur], "M1 基础(年龄/性别/ASA>=3/急诊/时长)")
fit([dp_z,age,sex,asa3,emop,ldur,lioh], "M2 +IOH负荷")
fit([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg], "M3 +BMI+潮气量/kg")
m4=fit([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg,pip], "M4 +峰压PIP(LAS VEGAS关键检验)")
fit([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg,peep], "M4b +PEEP")

# 手术大小子集(有EBL)
ebl=col("ebl"); lebl=zc(np.log1p(ebl)); rbc=col("rbc")
print("\n=== 手术大小调整子集(有EBL) ===")
fit([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg,lebl,rbc], "M5 +EBL(log)+输血")

# 剂量反应: 四分位
print("\n=== 剂量-反应: 动态驱动压四分位 ===")
qs=np.nanpercentile(dp,[25,50,75])
qcat=np.digitize(dp,qs)  # 0..3
for q in range(4):
    mask=qcat==q
    rng=f"[{dp[mask].min():.0f}-{dp[mask].max():.0f}]"
    print(f"  Q{q+1} ΔP{rng:9s} n={int(mask.sum()):5d} 粗死亡={100*y[mask].mean():.2f}%")
# 调整OR(以Q1为参照)
D=np.column_stack([(qcat==1),(qcat==2),(qcat==3)]).astype(float)
X=sm.add_constant(np.column_stack([D,age,sex,asa3,emop,ldur,lioh,bmi,vtkg]))
ok=~np.isnan(X).any(axis=1)
m=sm.Logit(y[ok],X[ok]).fit(disp=0,cov_type="cluster",cov_kwds={"groups":grp[ok]})
print("  调整OR(vs Q1): "+", ".join(f"Q{i+2}={math.exp(m.params[i+1]):.2f}({math.exp(m.params[i+1]-1.96*m.bse[i+1]):.2f}-{math.exp(m.params[i+1]+1.96*m.bse[i+1]):.2f})" for i in range(3)))

# 静态驱动压 refinement
print("\n=== Refinement: 静态驱动压 Pplat-PEEP (子集) ===")
sub=[r for r in rows if r["dp_stat"]!="" ]
ys=np.array([r["death"] for r in sub],float); gs=np.array([r["subject_id"] for r in sub])
def c2(k): return np.array([r[k] if r[k]!="" else np.nan for r in sub],float)
dps=zc(c2("dp_stat"))
X=sm.add_constant(np.column_stack([dps,zc(c2("age")),c2("sex"),c2("asa3"),c2("emop"),
    zc(np.log(np.clip(c2("an_dur_min"),1,None))),zc(np.log1p(c2("aut65"))),zc(c2("bmi")),zc(c2("vtkg"))]))
ok=~np.isnan(X).any(axis=1)
m=sm.Logit(ys[ok],X[ok]).fit(disp=0,cov_type="cluster",cov_kwds={"groups":gs[ok]})
b,se=m.params[1],m.bse[1]
print(f"  静态ΔP n={int(ok.sum())} OR/SD={math.exp(b):.3f} ({math.exp(b-1.96*se):.3f}-{math.exp(b+1.96*se):.3f}) p={m.pvalues[1]:.1e}")

# 机械能二级暴露
print("\n=== 二级暴露: 机械能 MP ===")
mp=col("mp"); mpz=zc(mp)
fit([mpz,age,sex,asa3,emop,ldur,lioh,bmi], "MP(每+1SD)")

# 中介分析: ΔP -> 术后机械通气 -> 死亡
print("\n=== 中介分析: ΔP -> 术后机械通气(M) -> 死亡 ===")
pv=col("postop_vent")
# a路径: ΔP->M
Xa=sm.add_constant(np.column_stack([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg]))
oka=~np.isnan(Xa).any(axis=1)
ma=sm.Logit(pv[oka],Xa[oka]).fit(disp=0,cov_type="cluster",cov_kwds={"groups":grp[oka]})
print(f"  a路径 ΔP->术后通气 OR/SD={math.exp(ma.params[1]):.3f} p={ma.pvalues[1]:.1e}")
# 总效应 vs 调M后直接效应
_,tot_or,_,_=fit([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg], "  总效应(ΔP->死亡,未调M)")
_,dir_or,_,_=fit([dp_z,age,sex,asa3,emop,ldur,lioh,bmi,vtkg,pv], "  直接效应(+调术后通气M)")
print(f"  -> 调M后OR {tot_or:.3f}->{dir_or:.3f}, 提示部分经术后呼吸衰竭中介" if dir_or<tot_or else f"  -> 调M后OR {tot_or:.3f}->{dir_or:.3f}")

# E-value (主效应 M4 近似用 per-SD OR)
print("\n=== E-value (M4 调峰压后主效应) ===")
orr=m4[1]; lo=m4[2]
def evalue(o):
    o=o if o>=1 else 1/o
    return o+math.sqrt(o*(o-1))
print(f"  点估计OR={orr:.3f} -> E-value={evalue(orr):.2f}; CI下限OR={lo:.3f} -> E-value={evalue(lo):.2f}")
