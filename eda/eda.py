#!/usr/bin/env python3
"""Analisis eksploratif (EDA) dataset esai multi-rater.

Pemakaian:  python eda/eda.py [folder_data] [folder_keluaran]
Membaca essay_answers.csv, essay_scores_long.csv, essay_items.csv hasil compile_dataset.py.
Menulis eda_summary.json, eda_summary.md dan grafik PNG.
"""
import sys, json, itertools, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

data = sys.argv[1] if len(sys.argv) > 1 else "data"
out = sys.argv[2] if len(sys.argv) > 2 else "eda"
os.makedirs(out, exist_ok=True)
A = pd.read_csv(f"{data}/essay_answers.csv")
S = pd.read_csv(f"{data}/essay_scores_long.csv", low_memory=False)
I = pd.read_csv(f"{data}/essay_items.csv")
S["duplikat_dari"] = S["duplikat_dari"].fillna("")
S = S.merge(A[["response_id"]], on="response_id")


def qwk(a, b, lo=0, hi=10):
    n = hi - lo + 1
    O = np.zeros((n, n))
    for x, y in zip(a, b):
        O[int(x) - lo, int(y) - lo] += 1
    W = np.array([[(i - j) ** 2 for j in range(n)] for i in range(n)]) / (n - 1) ** 2
    E = np.outer(O.sum(1), O.sum(0)) / O.sum()
    return 1 - (W * O).sum() / (W * E).sum()


R = {}
R["jumlah_jawaban"] = int(len(A)); R["jumlah_soal"] = int(len(I))
R["jawaban_per_jenis"] = A["jenis_esai"].value_counts().to_dict()
R["jawaban_unik"] = int(A["jawaban"].nunique())
R["kata_per_jawaban"] = A.groupby("jenis_esai")["jumlah_kata"].describe().round(1).to_dict("index")
R["jawaban_kosong_atau_<=2_kata"] = A[A["jumlah_kata"] <= 2].groupby("jenis_esai").size().to_dict()
R["kolom_penilai_total"] = int(S["rater_id"].nunique())
R["kolom_penilai_unik"] = int(S[S["duplikat_dari"] == ""]["rater_id"].nunique())
R["skor_dinilai_unik_per_jenis"] = S[S["duplikat_dari"] == ""].groupby("jenis_esai")["rater_id"].nunique().to_dict()
U = S[S["duplikat_dari"] == ""]
R["skor_total"] = U.groupby("jenis_esai")["skor_total"].describe().round(2).to_dict("index")
R["skor_total_nol_persen"] = (U.assign(z=U["skor_total"] == 0).groupby("jenis_esai")["z"].mean() * 100).round(1).to_dict()
comp = {"Argumentative": ["skor_A", "skor_B", "skor_C", "skor_D", "skor_E"], "Descriptive": ["skor_A", "skor_B", "skor_C", "skor_D"]}
R["rerata_komponen"] = {j: U[U["jenis_esai"] == j][c].mean().round(2).to_dict() for j, c in comp.items()}

# kesepakatan antar penilai (QWK) pada kolom unik, per jenis esai
agree = {}
for j in ["Argumentative", "Descriptive"]:
    P = U[U["jenis_esai"] == j].pivot(index="response_id", columns="rater_id", values="skor_total").dropna()
    # satu kolom per berkas sumber (R1) agar sebanding antarberkas
    cols = [c for c in P.columns if c.endswith("-R1")]
    q = {f"{a}~{b}": round(qwk(P[a], P[b]), 3) for a, b in itertools.combinations(cols, 2)}
    agree[j] = {"kolom": cols, "qwk_berpasangan": q,
                "qwk_rerata": round(float(np.mean(list(q.values()))), 3) if q else None}
R["kesepakatan_antar_berkas_R1"] = agree
json.dump(R, open(f"{out}/eda_summary.json", "w"), indent=2, ensure_ascii=False, default=str)

# --- grafik ---
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
for a, j in zip(ax, ["Argumentative", "Descriptive"]):
    v = U[U["jenis_esai"] == j]["skor_total"].dropna()
    a.hist(v, bins=np.arange(-0.5, 11.5, 1), color="#2E6F9E", edgecolor="white")
    a.set(title=f"Sebaran skor total – {j}", xlabel="Skor total (0–10)", ylabel="Jumlah penilaian")
fig.tight_layout(); fig.savefig(f"{out}/fig_sebaran_skor.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
for a, j in zip(ax, ["Argumentative", "Descriptive"]):
    v = A[A["jenis_esai"] == j]["jumlah_kata"].clip(upper=A["jumlah_kata"].quantile(0.99))
    a.hist(v, bins=40, color="#C77D2E", edgecolor="white")
    a.set(title=f"Panjang jawaban – {j}", xlabel="Jumlah kata", ylabel="Jumlah jawaban")
fig.tight_layout(); fig.savefig(f"{out}/fig_panjang_jawaban.png", dpi=200); plt.close(fig)

m = U.groupby(["soal_id"])["skor_total"].mean()
fig, a = plt.subplots(figsize=(9, 3.2))
cols = ["#2E6F9E" if s.startswith("ARG") else "#C77D2E" for s in m.index]
a.bar(m.index, m.values, color=cols)
a.set(title="Rerata skor total per soal (biru: argumentative, oranye: descriptive)", ylabel="Rerata skor (0–10)")
a.tick_params(axis="x", rotation=90)
fig.tight_layout(); fig.savefig(f"{out}/fig_rerata_per_soal.png", dpi=200); plt.close(fig)


# --- grafik tambahan ---
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2), gridspec_kw={"width_ratios": [5, 4]})
maks = {"Argumentative": [2, 3, 3, 2, 0], "Descriptive": [3, 3, 2, 2]}
for a, (j, cs) in zip(ax, comp.items()):
    m_ = U[U["jenis_esai"] == j][cs].mean()
    a.bar([c[-1] for c in cs], m_.values, color="#2E6F9E" if j == "Argumentative" else "#C77D2E")
    a.set(title=f"Rerata skor komponen – {j}", xlabel="Komponen rubrik", ylabel="Rerata skor")
fig.tight_layout(); fig.savefig(f"{out}/fig_komponen_rubrik.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(9, 3.8))
for a, j in zip(ax, ["Argumentative", "Descriptive"]):
    P_ = U[U["jenis_esai"] == j].pivot(index="response_id", columns="rater_id", values="skor_total").dropna()
    cs = [c for c in P_.columns if c.endswith("-R1")]
    M = np.array([[qwk(P_[x], P_[y]) for y in cs] for x in cs])
    im = a.imshow(M, vmin=0, vmax=1, cmap="Blues")
    a.set_xticks(range(len(cs))); a.set_yticks(range(len(cs)))
    a.set_xticklabels([c[:-3] for c in cs]); a.set_yticklabels([c[:-3] for c in cs])
    for p_ in range(len(cs)):
        for q_ in range(len(cs)):
            a.text(q_, p_, f"{M[p_, q_]:.2f}", ha="center", va="center", fontsize=7,
                   color="white" if M[p_, q_] > 0.6 else "black")
    a.set_title(f"QWK antar berkas penilai – {j}")
fig.tight_layout(); fig.savefig(f"{out}/fig_qwk_antarpenilai.png", dpi=200); plt.close(fig)

# diagram alur program
from matplotlib.patches import FancyBboxPatch
fig, a = plt.subplots(figsize=(9, 3.4)); a.axis("off"); a.set_xlim(0, 100); a.set_ylim(0, 40)
kotak = [("Berkas penilaian\nmentah (xlsx/csv)\n8 berkas penilai", 2), ("compile_dataset.py\nbaca · anonimkan\ngabung · kendali mutu", 27),
         ("Dataset gabungan\nessay_items · answers\nscores_long (csv)", 52), ("eda/eda.py\nstatistik · QWK\ngrafik", 77)]
for t, x in kotak:
    a.add_patch(FancyBboxPatch((x, 12), 21, 16, boxstyle="round,pad=0.4", fc="#EAF1F8", ec="#2E6F9E"))
    a.text(x + 10.5, 20, t, ha="center", va="center", fontsize=8)
for x in (23.8, 48.8, 73.8):
    a.annotate("", xy=(x + 2.6, 20), xytext=(x, 20), arrowprops=dict(arrowstyle="->", color="#444"))
a.text(50, 4, "Keluaran: ringkasan JSON/Markdown dan grafik PNG", ha="center", fontsize=8, style="italic")
fig.tight_layout(); fig.savefig(f"{out}/fig_alur_program.png", dpi=200); plt.close(fig)

with open(f"{out}/eda_summary.md", "w", encoding="utf-8") as f:
    f.write("# Ringkasan EDA\n\n```json\n" + json.dumps(R, indent=2, ensure_ascii=False, default=str) + "\n```\n")
print(json.dumps(R, indent=2, ensure_ascii=False, default=str))
