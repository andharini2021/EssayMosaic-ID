# EssayMosaic-ID: Korpus Esai Bahasa Indonesia Multi-Rater dengan Analytic Rubric Score dan Exploratory Data Analysis (EDA)

Program komputer berisi dataset esai berbahasa Indonesia mata kuliah **Rekayasa Perangkat Lunak**
yang telah digabung (compile) menjadi satu, beserta skrip kompilasi dan analisis eksploratif (EDA).

## Isi dataset
- **3.213 jawaban esai** mahasiswa atas **28 soal**: 14 *argumentative* (1.586 jawaban) dan 14 *descriptive* (1.627 jawaban).
- Penilaian memakai **rubrik analitik skor 0–10** oleh beberapa *peer rater*
  (argumentative: komponen A–E; descriptive: komponen A–D).
- Identitas penilai dan mahasiswa **tidak disertakan**; penilai diberi kode `F<berkas>-R<kolom>`.

| Berkas | Isi |
|---|---|
| `data/essay_items.csv` | 28 soal, jenis esai, poin kunci (descriptive) |
| `data/essay_answers.csv` | satu baris per jawaban (`response_id`, `soal_id`, `jenis_esai`, `jawaban`, `jumlah_kata`) |
| `data/essay_scores_long.csv` | skor komponen dan skor total per (jawaban × kolom penilai); kolom `duplikat_dari` menandai kolom identik |
| `data/compile_report.json` | ringkasan kendali mutu hasil kompilasi |
| `compile_dataset.py` | skrip penggabung berkas penilaian mentah |
| `eda/eda.py` | skrip EDA; keluaran: `eda_summary.json`, `eda_summary.md`, grafik PNG |

## Menjalankan
```bash
pip install -r requirements.txt
python compile_dataset.py <folder_berkas_mentah> data   # berkas mentah tidak dipublikasikan
python eda/eda.py data eda
```

## Catatan kualitas data
- Beberapa kolom penilai identik satu sama lain (nilai bawaan templat); ditandai pada `duplikat_dari`, tidak dihapus.
- Satu berkas sumber hanya memuat set argumentative.
- Kolom `F5-R1` pada set descriptive memiliki kesepakatan sangat rendah dengan penilai lain (QWK 0,08–0,14); verifikasi sebelum dipakai sebagai acuan.

## Hak cipta
© 2026 Universitas Trunodjoyo Madura. Pencipta: Andharini Dwi Cahyani, Ari Basuki.
