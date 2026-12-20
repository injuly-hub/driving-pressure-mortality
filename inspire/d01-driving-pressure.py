#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第十二篇 · Step 1 ─ 术中驱动压暴露提取  [INSPIRE 推导库]
================================================================
输入 (../../第十一篇-数据/INSPIRE/)：
    operations.csv.gz   手术级 (anstart/anend 框术中窗、cpbon 排心脏、协变量、院内死亡)
    vitals.csv.gz       术中监测长表 (item_name=pip/peep/pplat/vt/rr → 驱动压/机械能)
输出 (本目录)：
    d01-driving-pressure-perop.csv   每台手术一行的驱动压/机械能指标 + 协变量
    d01-driving-pressure-summary.txt 汇总 (覆盖/来源/样本流)

方法学要点（可写入 Methods / SAP）：
  · 人群：noncardiac (无 CPB) + 全麻 (antype=General，机械通气前提)。
  · 术中窗：[anstart, anend]；缺失回退 [orin, orout]；再缺回退记录首末。
  · 驱动压两定义：
      - 动态驱动压 ΔP_dyn = PIP − PEEP（跨队列共同暴露，MOVER 只有 PIP；含气道阻力成分，诚实标注）
      - 静态/真驱动压 ΔP_stat = Pplat − PEEP（INSPIRE refinement，更贴肺应力）
    时序配对：对每个 PIP/Pplat 时间点，用"最近既往"PEEP（前向填充）配对算瞬时 ΔP，
    再取该台的中位(主)与时间加权均值(敏感性)。PEEP 术中较稳，配对近似前向填充。
  · 过阈负荷：ΔP>14 与 >16 cmH2O 的占比（时间近似=点占比），供剂量阈值敏感性。
  · 机械能 MP (J/min) = 0.098 × RR × VT(L) × (PIP − ½·ΔP_dyn)  [Gattinoni 简化式]，二级暴露。
  · 伪迹清洗(保留区间)：PIP 5–70、PEEP 0–25、Pplat 5–60、VT 50–2000 mL、RR 4–60、ΔP 3–60。
合规：输出均手术级聚合量；原始病人级数据仅本机处理，勿外传。
"""
import csv, gzip, sys, statistics
from collections import defaultdict
from pathlib import Path

HERE    = Path(__file__).resolve().parent
INSPIRE = HERE.parent.parent / "第十一篇-数据" / "INSPIRE"
OPS     = INSPIRE / "operations.csv.gz"
VIT     = INSPIRE / "vitals.csv.gz"
OUT     = HERE / "d01-driving-pressure-perop.csv"
SUM     = HERE / "d01-driving-pressure-summary.txt"

ITEMS = ("pip","peep","pplat","vt","rr")
VALID = {"pip":(5,70),"peep":(0,25),"pplat":(5,60),"vt":(50,2000),"rr":(4,60)}
DP_LO, DP_HI = 3.0, 60.0
PROGRESS = 10_000_000

def fnum(s):
    s=(s or "").strip()
    if s=="": return None
    try: return float(s)
    except ValueError: return None

def load_ops():
    ops={}
    with gzip.open(OPS,"rt",encoding="utf-8-sig",newline="") as fh:
        for r in csv.DictReader(fh):
            op=(r.get("op_id") or "").strip()
            if not op: continue
            anst,anen=fnum(r.get("anstart_time")),fnum(r.get("anend_time"))
            orin,orout=fnum(r.get("orin_time")),fnum(r.get("orout_time"))
            if anst is not None and anen is not None and anen>anst: w0,w1,ws=anst,anen,"anesthesia"
            elif orin is not None and orout is not None and orout>orin: w0,w1,ws=orin,orout,"or_inout"
            else: w0,w1,ws=None,None,"record"
            ops[op]={"subject_id":(r.get("subject_id") or "").strip(),
                "win_lo":w0,"win_hi":w1,"win_src":ws,
                "had_cpb":1 if fnum(r.get("cpbon_time")) is not None else 0,
                "antype":(r.get("antype") or "").strip(),
                "an_dur_min":(anen-anst) if (anst is not None and anen is not None) else "",
                "age":(r.get("age") or "").strip(),"sex":(r.get("sex") or "").strip(),
                "weight":(r.get("weight") or "").strip(),"height":(r.get("height") or "").strip(),
                "asa":(r.get("asa") or "").strip(),"emop":(r.get("emop") or "").strip(),
                "department":(r.get("department") or "").strip(),
                "death":1 if (r.get("inhosp_death_time") or "").strip() else 0}
    return ops

def rep_peep_at(peep_pts, t):
    """前向填充：返回 <=t 的最近 PEEP；若无则返回最早 PEEP。"""
    best=None
    for (pt,pv) in peep_pts:
        if pt<=t: best=pv
        else: break
    if best is None and peep_pts: best=peep_pts[0][1]
    return best

def main():
    ops=load_ops()
    # 仅保留 noncardiac + General 的台，减内存
    keep={op for op,o in ops.items() if o["had_cpb"]==0 and o["antype"]=="General"}
    # 每台每信号收集术中窗内 (time,value)
    series=defaultdict(lambda: defaultdict(list))
    n=0; t0=statistics
    with gzip.open(VIT,"rt",encoding="utf-8-sig",newline="") as fh:
        rd=csv.reader(fh); next(rd,None)
        for row in rd:
            n+=1
            if n%PROGRESS==0: sys.stderr.write(f"  vitals {n:,}\n")
            if len(row)<5: continue
            op=row[0]; it=row[3]
            if it not in ITEMS or op not in keep: continue
            o=ops[op]; t=fnum(row[2]); v=fnum(row[4])
            if t is None or v is None: continue
            lo,hi=VALID[it]
            if v<lo or v>hi: continue
            if o["win_lo"] is not None and not (o["win_lo"]<=t<=o["win_hi"]): continue
            series[op][it].append((t,v))

    rows=[]
    cov_cnt=defaultdict(int)
    for op,sig in series.items():
        o=ops[op]
        peep=sorted(sig.get("peep",[]))
        pip=sorted(sig.get("pip",[]))
        pplat=sorted(sig.get("pplat",[]))
        vt=[v for _,v in sig.get("vt",[])]
        rr=[v for _,v in sig.get("rr",[])]
        if len(pip)<3 or len(peep)<1: continue   # 需 PIP + PEEP
        # 时序配对 ΔP_dyn = PIP − 最近PEEP
        dp_dyn=[]
        for (t,pv) in pip:
            pe=rep_peep_at(peep,t)
            if pe is None: continue
            d=pv-pe
            if DP_LO<=d<=DP_HI: dp_dyn.append(d)
        if len(dp_dyn)<3: continue
        dp_dyn_med=statistics.median(dp_dyn)
        dp_dyn_mean=statistics.mean(dp_dyn)
        frac14=sum(1 for d in dp_dyn if d>14)/len(dp_dyn)
        frac16=sum(1 for d in dp_dyn if d>16)/len(dp_dyn)
        # 静态驱动压 Pplat−PEEP
        dp_stat=[]
        for (t,pv) in pplat:
            pe=rep_peep_at(peep,t)
            if pe is None: continue
            d=pv-pe
            if DP_LO<=d<=DP_HI: dp_stat.append(d)
        dp_stat_med=statistics.median(dp_stat) if len(dp_stat)>=3 else ""
        # 代表值
        pip_med=statistics.median([v for _,v in pip])
        peep_med=statistics.median([v for _,v in peep])
        vt_med=statistics.median(vt) if vt else ""
        rr_med=statistics.median(rr) if rr else ""
        # 机械能 MP (J/min) = 0.098 × RR × VT(L) × (PIP − ½ΔP_dyn)
        mp=""
        if vt and rr:
            mp=0.098*rr_med*(vt_med/1000.0)*(pip_med-0.5*dp_dyn_med)
        rows.append({"op_id":op,"subject_id":o["subject_id"],"death":o["death"],
            "dp_dyn_med":round(dp_dyn_med,2),"dp_dyn_mean":round(dp_dyn_mean,2),
            "dp_stat_med":dp_stat_med if dp_stat_med=="" else round(dp_stat_med,2),
            "frac_dp14":round(frac14,3),"frac_dp16":round(frac16,3),
            "pip_med":round(pip_med,1),"peep_med":round(peep_med,1),
            "vt_med":vt_med,"rr_med":rr_med,"mp":"" if mp=="" else round(mp,2),
            "n_dp":len(dp_dyn),"has_pplat":1 if dp_stat_med!="" else 0,
            "age":o["age"],"sex":o["sex"],"weight":o["weight"],"height":o["height"],
            "asa":o["asa"],"emop":o["emop"],"department":o["department"],
            "an_dur_min":o["an_dur_min"],"win_src":o["win_src"]})

    cols=["op_id","subject_id","death","dp_dyn_med","dp_dyn_mean","dp_stat_med",
          "frac_dp14","frac_dp16","pip_med","peep_med","vt_med","rr_med","mp",
          "n_dp","has_pplat","age","sex","weight","height","asa","emop","department",
          "an_dur_min","win_src"]
    with open(OUT,"w",encoding="utf-8",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=cols); w.writeheader()
        for r in rows: w.writerow(r)
    npl=sum(r["has_pplat"] for r in rows)
    with open(SUM,"w",encoding="utf-8") as fh:
        fh.write(f"noncardiac+General 候选台={len(keep)}\n")
        fh.write(f"有效驱动压(PIP−PEEP≥3点)台={len(rows)}\n")
        fh.write(f"其中有静态Pplat−PEEP台={npl}\n")
        fh.write(f"院内死亡={sum(r['death'] for r in rows)}\n")
    sys.stderr.write(f"DONE rows={len(rows)} with_pplat={npl}\n")

if __name__=="__main__": main()
