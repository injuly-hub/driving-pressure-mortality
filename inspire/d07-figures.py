#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二篇 · 阶段08 三图渲染 (nature-figure, Python 独占)
Fig1 STROBE 双队列流程 / Fig2 森林图 / Fig3 四分位剂量反应
所有数字硬编码自 d01-d06 真实输出;零编造。输出:论著草稿/figures/"""
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.ticker import NullFormatter
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "论著草稿" / "figures"
OUT.mkdir(exist_ok=True)

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
    "mathtext.fontset": "dejavusans",
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "font.size": 7,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
    "axes.titlesize": 7.5,
    "axes.labelsize": 7,
    "xtick.labelsize": 6.5,
    "ytick.labelsize": 6.5,
    "legend.fontsize": 6.5,
})

GRAY_E = "#4D4D4D"; GRAY_F = "#F2F2F2"
BLUE = "#2E5E8C"   # derivation (INSPIRE)
BRICK = "#A64B35"  # external validation (MOVER)
INK = "#1A1A1A"; MUTE = "#6B6B6B"

mm = 1/25.4
def save_pub(fig, stem, dpi=600):
    fig.savefig(OUT/f"{stem}.png", dpi=dpi, bbox_inches="tight")
    fig.savefig(OUT/f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(OUT/f"{stem}.svg", bbox_inches="tight")
    plt.close(fig)
    print("saved", stem)

# ================================================================ Fig 1 STROBE
def box(ax, x, y, w, h, text, fc=GRAY_F, ec=GRAY_E, lw=0.7, fs=6.2, hero=False):
    ax.add_patch(FancyBboxPatch((x-w/2, y-h/2), w, h,
        boxstyle="round,pad=0.010,rounding_size=0.010",
        fc=fc, ec=ec, lw=lw + (0.5 if hero else 0), zorder=2))
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        ax.text(x, y + (len(lines)-1)*0.016 - i*0.032, ln,
                ha="center", va="center", fontsize=fs, color=INK,
                fontweight=("bold" if i == 0 else "normal"), zorder=3)

def arrow(ax, x, y0, y1):
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1),
        arrowstyle="-|>", mutation_scale=7, lw=0.7, color=GRAY_E,
        shrinkA=0, shrinkB=0, zorder=1))

fig, ax = plt.subplots(figsize=(170*mm, 86*mm), dpi=300)
ax.set_xlim(0, 1); ax.set_ylim(0.315, 1.0); ax.axis("off")

W = 0.44
xL, xR = 0.26, 0.74
ax.text(xL, 0.988, "Derivation cohort — INSPIRE (Republic of Korea)",
        ha="center", fontsize=7.6, fontweight="bold", color=BLUE)
ax.text(xR, 0.988, "External-validation cohort — MOVER (USA)",
        ha="center", fontsize=7.6, fontweight="bold", color=BRICK)

# ---- INSPIRE flow
box(ax, xL, 0.905, W, 0.075,
    "Noncardiac surgery under general anaesthesia\nINSPIRE · n = 100,268")
arrow(ax, xL, 0.8675, 0.775)
ax.text(xL+0.018, 0.822, "Excluded (n = 26,998):\n<3 paired pressure values",
        ha="left", va="center", fontsize=5.6, color=MUTE, linespacing=1.05)
box(ax, xL, 0.735, W, 0.075,
    "Computable dynamic driving pressure (≥3 paired values)\nn = 73,270")
arrow(ax, xL, 0.6975, 0.605)
ax.text(xL+0.018, 0.652, "Excluded (n = 1,459):\nno IOH (18), covariates (1,441)",
        ha="left", va="center", fontsize=5.6, color=MUTE, linespacing=1.05)
box(ax, xL, 0.550, W, 0.100,
    "Analysed · n = 71,811 cases (60,027 patients)\nIn-hospital deaths 814 (1.13%)",
    fc="#EAF0F6", ec=BLUE, hero=True)
box(ax, xL, 0.415, W, 0.110,
    "Data subsets (cases)\nStatic ΔP (plateau) 50,681 (50,676 modelled)\nEBL/transfusion 44,554 (44,536)\nPostoperative ventilation 3,927",
    fc="#FFFFFF", fs=5.7)

# ---- MOVER flow
box(ax, xR, 0.905, W, 0.075,
    "Noncardiac surgery under general anaesthesia\nwith computable ΔP · MOVER · n = 17,033")
arrow(ax, xR, 0.8675, 0.7425)
ax.text(xR-W/2+0.018, 0.807, "Excluded (n = 4,955):\nmissing covariates,\nimplausible anthropometrics",
        ha="left", va="center", fontsize=5.6, color=MUTE, linespacing=1.05)
box(ax, xR, 0.690, W, 0.100,
    "Analysed · n = 12,078 cases\nIn-hospital deaths 245 (2.03%)",
    fc="#F6ECE8", ec=BRICK, hero=True)

save_pub(fig, "Figure1-STROBE-flow")

# ================================================================ Fig 2 forest
rows = [
    ("M1  Base (age, sex, ASA, emergency, duration)", 1.222, 1.128, 1.323, "insp", False),
    ("M2  + IOH burden", 1.234, 1.140, 1.336, "insp", False),
    ("M3  + BMI + VT/kg (core model)", 1.362, 1.264, 1.468, "insp", True),
    ("M4  + peak inspiratory pressure", 1.153, 0.990, 1.344, "insp", False),
    ("M4b  + PEEP", 1.378, 1.277, 1.487, "insp", False),
    ("M5  + EBL + transfusion (n = 44,536)", 1.232, 1.126, 1.348, "insp", False),
    ("Static ΔP (Pplat − PEEP)", 1.410, 1.295, 1.535, "insp", False),
    ("Mechanical power", 1.255, 1.146, 1.374, "insp", False),
    ("M1  Age, sex, ASA", 1.757, 1.588, 1.944, "mov", False),
    ("M2  + IOH burden", 1.788, 1.612, 1.984, "mov", False),
    ("M3  + BMI + VT/kg (core model)", 1.783, 1.595, 1.993, "mov", True),
    ("M4  + peak inspiratory pressure", 0.991, 0.713, 1.378, "mov", False),
]

fig = plt.figure(figsize=(160*mm, 104*mm), dpi=300)
gs = fig.add_gridspec(1, 3, width_ratios=[2.05, 3.1, 4.1], wspace=0.10,
                      left=0.01, right=0.99, top=0.97, bottom=0.10)
axn = fig.add_subplot(gs[0, 0])   # OR (95% CI) column
axp = fig.add_subplot(gs[0, 1])   # forest plot
axl = fig.add_subplot(gs[0, 2])   # model labels

entries, y = [], 0.0
entries.append(("hdr", "DERIVATION COHORT — INSPIRE (per 1 SD = 3.62 cmH$_2$O)", BLUE, y)); y -= 1.0
for i, (lab, orv, lo, hi, grp, core) in enumerate(rows):
    if i == 8:
        y -= 1.0
        entries.append(("hdr", "EXTERNAL VALIDATION — MOVER (per 1 SD = 4.95 cmH$_2$O)", BRICK, y)); y -= 1.0
    entries.append(("row", (lab, orv, lo, hi, grp, core), None, y)); y -= 1.0
ytop = 0.9; ybot = y + 0.0

for kind, payload, colr, yy in entries:
    if kind == "hdr":
        axl.text(0.0, yy, payload, ha="left", va="center", fontsize=6.9,
                 fontweight="bold", color=colr)
        continue
    lab, orv, lo, hi, grp, core = payload
    c = BLUE if grp == "insp" else BRICK
    axp.plot([lo, hi], [yy, yy], color=c, lw=1.1 if core else 0.9,
             solid_capstyle="butt", zorder=2)
    axp.plot(orv, yy, "s", ms=5.0 if core else 4.0,
             mfc=(c if core else "white"), mec=c, mew=0.9, zorder=3)
    txt = f"{orv:.2f} ({lo:.2f}–{hi:.2f})"
    axn.text(0.97, yy, txt, ha="right", va="center", fontsize=6.3,
             fontweight=("bold" if core else "normal"), color=INK)
    axl.text(0.0, yy, lab, ha="left", va="center", fontsize=6.3,
             fontweight=("bold" if core else "normal"), color=INK)

# column headers
axn.text(0.97, ytop+0.35, "OR (95% CI)", ha="right", va="bottom", fontsize=6.6, fontweight="bold")
axl.text(0.0, ytop+0.35, "Model", ha="left", va="bottom", fontsize=6.6, fontweight="bold")

for a in (axn, axl):
    a.set_xlim(0, 1)
    a.set_ylim(ybot-0.6, ytop+0.8)
    a.axis("off")
axp.set_xscale("log"); axp.set_xlim(0.65, 2.15)
axp.set_ylim(ybot-0.6, ytop+0.8)
axp.axvline(1, color="#8C8C8C", lw=0.7, ls=(0, (3, 2)), zorder=1)
axp.set_yticks([])
axp.set_xticks([0.7, 0.8, 1.0, 1.25, 1.5, 2.0])
axp.set_xticklabels(["0.7", "0.8", "1.0", "1.25", "1.5", "2.0"])
axp.set_xlabel("Odds ratio for in-hospital mortality (log scale)")
axp.spines["left"].set_visible(False); axp.spines["top"].set_visible(False)
axp.spines["right"].set_visible(False)
axp.text(0.5, -0.115, "← lower mortality        higher mortality →",
         transform=axp.transAxes, ha="center", va="top", fontsize=5.9, color=MUTE)
save_pub(fig, "Figure2-forest")

# ================================================================ Fig 3 dose-response
fig, (axA, axB) = plt.subplots(1, 2, figsize=(170*mm, 68*mm), dpi=300)
q = [1, 2, 3, 4]
crude_insp = [0.75, 0.95, 1.19, 1.57]
crude_mov = [0.56, 1.00, 1.80, 4.27]
adj_insp = [(1.0, 1.0, 1.0), (1.30, 1.00, 1.69), (1.84, 1.42, 2.39), (2.46, 1.90, 3.17)]
adj_mov = [(1.0, 1.0, 1.0), (1.24, 0.72, 2.11), (2.26, 1.38, 3.70), (5.16, 3.21, 8.32)]

# Panel A: crude mortality
axA.plot(q, crude_insp, "-o", color=BLUE, lw=1.2, ms=4.5, mfc="white", mew=1.0, label="INSPIRE (derivation)")
axA.plot(q, crude_mov, "-s", color=BRICK, lw=1.2, ms=4.5, mfc="white", mew=1.0, label="MOVER (validation)")
for (xi, yi), (dx, dy, ha) in zip(zip(q, crude_insp),
        [(None, None, None), (0, -12, "center"), (0, -12, "center"), (0, -12, "center")]):
    if dx is None: continue
    axA.annotate(f"{yi:.2f}%", (xi, yi), textcoords="offset points",
                 xytext=(dx, dy), ha=ha, fontsize=6, color=BLUE)
for (xi, yi), (dx, dy, ha) in zip(zip(q, crude_mov),
        [(None, None, None), (0, 7, "center"), (-9, 2, "right"), (0, 7, "center")]):
    if dx is None: continue
    axA.annotate(f"{yi:.2f}%", (xi, yi), textcoords="offset points",
                 xytext=(dx, dy), ha=ha, fontsize=6, color=BRICK)
axA.set_xticks(q); axA.set_xticklabels(["Q1", "Q2", "Q3", "Q4"])
axA.set_xlabel("Driving-pressure quartile")
axA.set_ylabel("Crude in-hospital mortality (%)")
axA.set_ylim(0, 5.2)
axA.set_title("A  Crude mortality by quartile", loc="left", fontweight="bold")
axA.legend(loc="upper left")
axA.spines["right"].set_visible(False); axA.spines["top"].set_visible(False)

# Panel B: adjusted OR vs Q1
def orplot(ax, data, color, marker, label):
    ors = [d[0] for d in data]; los = [d[1] for d in data]; his = [d[2] for d in data]
    ax.errorbar(q, ors,
                yerr=[[o-l for o, l in zip(ors, los)], [h-o for o, h in zip(ors, his)]],
                fmt=marker, color=color, ms=4.5, mfc="white", mew=1.0,
                lw=1.2, capsize=2.2, elinewidth=0.8, label=label)
orplot(axB, adj_insp, BLUE, "-o", "INSPIRE (derivation)")
orplot(axB, adj_mov, BRICK, "-s", "MOVER (validation)")
for (xi, (o, lo, hi)), (dx, dy, ha) in zip(zip(q, adj_insp),
        [(None, None, None), (None, None, None), (None, None, None), (-11, 7, "center")]):
    if dx is None:
        continue
    axB.annotate(f"{o:.2f}", (xi, o), textcoords="offset points",
                 xytext=(dx, dy), ha=ha, fontsize=5.9, color=BLUE)
for (xi, (o, lo, hi)), (dx, dy, ha) in zip(zip(q, adj_mov),
        [(None, None, None), (None, None, None), (None, None, None), (11, -5, "center")]):
    if dx is None:
        continue
    axB.annotate(f"{o:.2f}", (xi, o), textcoords="offset points",
                 xytext=(dx, dy), ha=ha, fontsize=5.9, color=BRICK)
axB.set_yscale("log")
axB.set_yticks([0.8, 1.0, 1.5, 2, 3, 5, 8])
axB.set_yticklabels(["0.8", "1.0", "1.5", "2", "3", "5", "8"])
axB.yaxis.set_minor_formatter(NullFormatter())
axB.axhline(1, color="#8C8C8C", lw=0.7, ls=(0, (3, 2)))
axB.set_xticks(q); axB.set_xticklabels(["Q1 (ref)", "Q2", "Q3", "Q4"])
axB.set_xlabel("Driving-pressure quartile")
axB.set_ylabel("Adjusted OR for in-hospital mortality (95% CI)")
axB.set_title("B  Adjusted odds ratio vs Q1", loc="left", fontweight="bold")
axB.legend(loc="upper left")
axB.spines["right"].set_visible(False); axB.spines["top"].set_visible(False)

fig.tight_layout(w_pad=2.4)
save_pub(fig, "Figure3-dose-response")
print("ALL DONE")
