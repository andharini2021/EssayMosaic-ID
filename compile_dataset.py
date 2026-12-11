#!/usr/bin/env python3
"""Menggabungkan berkas penilaian esai (xlsx/csv) dari banyak peer rater menjadi satu dataset.

Pemakaian:
    python compile_dataset.py <folder_berkas_mentah> [folder_keluaran]

Keluaran (folder_keluaran, bawaan: data/):
    essay_items.csv        daftar 28 soal (14 argumentative + 14 descriptive)
    essay_answers.csv      satu baris per jawaban mahasiswa
    essay_scores_long.csv  satu baris per (jawaban x kolom penilai) berisi skor komponen rubrik
    compile_report.json    ringkasan kendali mutu (kolom kosong, kolom kembar, dll.)

Identitas penilai TIDAK ditulis ke keluaran: setiap berkas sumber diganti kode F1, F2, ... dan
setiap kolom penilai di dalamnya menjadi F1-R1, F1-R2, F1-R3.
"""
import csv, io, json, sys, glob, os
import pandas as pd

KOMPONEN = {
    "ARG": ["A_Posisi/Klaim", "B_Penalaran/Alasan", "C_Bukti/Contoh",
            "D_Kontra_Argumen/Nuansa", "E_OrganisasiBahasa"],
    "DES": ["A_Konsep", "B_Kelengkapan", "C_Contoh", "D_OrganisasiBahasa"],
}
NAMA_KOLOM = {
    "A_Posisi/Klaim": "A", "B_Penalaran/Alasan": "B", "C_Bukti/Contoh": "C",
    "D_Kontra_Argumen/Nuansa": "D", "E_OrganisasiBahasa": "E",
    "A_Konsep": "A", "B_Kelengkapan": "B", "C_Contoh": "C", "D_OrganisasiBahasa": "D",
}


def baca_csv(path):
    raw = open(path, "rb").read()
    try:
        txt = raw.decode("utf-8")
    except UnicodeDecodeError:
        txt = raw.decode("cp1252")
    blok, cur = {}, None
    for r in csv.reader(io.StringIO(txt)):
        if r and r[0].startswith("Template Penilaian"):
            cur = "ARG" if "Argumentative" in r[0] else "DES"
            blok[cur] = []
        if cur:
            blok[cur].append(r)
    return {k: pd.DataFrame(v) for k, v in blok.items()}


def baca_berkas(path):
    if path.lower().endswith(".csv"):
        return baca_csv(path)
    s = pd.read_excel(path, sheet_name=None, header=None)
    return {"ARG": s["Rater ARG"], "DES": s["Rater DES"]}


def baca_soal(path):
    s = pd.read_excel(path, sheet_name="Soal", header=None)
    h = s.index[s.iloc[:, 0].astype(str).str.strip() == "Soal_ID"][0]
    t = s.iloc[h + 1:, :4].dropna(how="all")
    t.columns = ["soal_id", "jenis_esai", "pertanyaan", "poin_kunci"]
    t["poin_kunci"] = t["poin_kunci"].where(t["jenis_esai"] == "Descriptive")
    return t.reset_index(drop=True)


def urai(df, jenis):
    """Mengembalikan (jawaban_df, daftar_kolom_penilai) dari satu blok ARG/DES."""
    h = df.index[df.iloc[:, 0].astype(str).str.strip() == "No"][0]
    atas, komp = df.iloc[h], df.iloc[h + 1]
    d = df.iloc[h + 2:].reset_index(drop=True)
    d = d[pd.to_numeric(d.iloc[:, 0], errors="coerce").notna()].reset_index(drop=True)
    jawaban = pd.DataFrame({
        "response_id": d.iloc[:, 1].astype(str).str.strip(),
        "soal_id": d.iloc[:, 2].astype(str).str.strip(),
        "jawaban": d.iloc[:, 3].astype(str).str.strip(),
    })
    penilai, cur = {}, None
    for i in range(4, df.shape[1]):
        t = atas.iloc[i]
        if isinstance(t, str) and t.strip().startswith("Rater"):
            cur = t.strip()
        if cur is None:
            continue
        penilai.setdefault(cur, {})[str(komp.iloc[i]).strip()] = i
    kolom = {}
    for nama, cols in penilai.items():
        kolom[nama] = {k: pd.to_numeric(d.iloc[:, i], errors="coerce") for k, i in cols.items()}
    return jawaban, kolom


def main(src, out="data"):
    os.makedirs(out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(src, "*.xlsx")) + glob.glob(os.path.join(src, "*.csv")))
    xl = [f for f in files if f.lower().endswith(".xlsx")]
    items = baca_soal(xl[0])
    jaw, longrows, laporan = {}, [], {"berkas": [], "kolom_kosong": [], "kolom_kembar": []}
    for n, f in enumerate(files, 1):
        kode = f"F{n}"
        blok = baca_berkas(f)
        info = {"kode": kode, "format": os.path.splitext(f)[1][1:], "blok": sorted(blok)}
        laporan["berkas"].append(info)
        for jenis, df in blok.items():
            j, kolom = urai(df, jenis)
            if jenis not in jaw:
                jaw[jenis] = j
            for r, komp in kolom.items():
                rid = f"{kode}-R{r.split()[-1]}"
                tabel = j[["response_id"]].copy()
                tabel["soal_id"] = j["soal_id"]
                tabel["jenis_esai"] = "Argumentative" if jenis == "ARG" else "Descriptive"
                tabel["rater_id"] = rid
                nama = KOMPONEN[jenis]
                for k in nama:
                    tabel["skor_" + NAMA_KOLOM[k]] = komp.get(k)
                total = komp.get("Skor_Total")
                hitung = tabel[["skor_" + NAMA_KOLOM[k] for k in nama]].sum(axis=1, min_count=len(nama))
                tabel["skor_total"] = total if total is not None else hitung
                tabel["skor_total"] = tabel["skor_total"].fillna(hitung)
                longrows.append(tabel)
    L = pd.concat(longrows, ignore_index=True)
    # kendali mutu: kolom kosong dan kolom kembar (vektor skor identik)
    vek = {}
    for (rid, jenis), g in L.groupby(["rater_id", "jenis_esai"]):
        s = tuple(g["skor_total"].tolist())
        if g["skor_total"].notna().sum() == 0:
            laporan["kolom_kosong"].append([rid, jenis])
        elif s in vek:
            laporan["kolom_kembar"].append([rid, vek[s], jenis])
        else:
            vek[s] = rid
    flag_k = {tuple(x) for x in laporan["kolom_kosong"]}
    flag_d = {(a, c): b for a, b, c in laporan["kolom_kembar"]}
    L["kolom_kosong"] = [(r, j) in flag_k for r, j in zip(L["rater_id"], L["jenis_esai"])]
    L["duplikat_dari"] = [flag_d.get((r, j), "") for r, j in zip(L["rater_id"], L["jenis_esai"])]
    L = L[~L["kolom_kosong"]].drop(columns="kolom_kosong")  # kolom tanpa skor tidak disertakan
    A = pd.concat([jaw["ARG"].assign(jenis_esai="Argumentative"),
                   jaw["DES"].assign(jenis_esai="Descriptive")], ignore_index=True)
    A["jumlah_kata"] = A["jawaban"].str.split().str.len()
    items.to_csv(f"{out}/essay_items.csv", index=False, encoding="utf-8")
    A.to_csv(f"{out}/essay_answers.csv", index=False, encoding="utf-8")
    L.to_csv(f"{out}/essay_scores_long.csv", index=False, encoding="utf-8")
    laporan.update(jumlah_jawaban=len(A), jumlah_soal=len(items),
                   jawaban_per_jenis=A["jenis_esai"].value_counts().to_dict(),
                   baris_skor=len(L), kolom_penilai=int(L["rater_id"].nunique()))
    json.dump(laporan, open(f"{out}/compile_report.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in laporan.items() if k != "berkas"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "data")
