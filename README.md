# Project Azmi - Deteksi Email Spam/Phishing dengan CNN

Website Flask untuk prototipe skripsi deteksi email menggunakan model 1D-CNN yang sudah dilatih di Google Colab.

## Fitur

- Login dan logout Admin
- Dashboard ringkasan deteksi
- Upload dataset CSV dengan kolom `text_combined` dan opsional `label`
- Pengujian dataset menggunakan model CNN final
- Ringkasan cleaning, distribusi prediksi, metrik evaluasi, dan confusion matrix
- Laporan pengujian yang bisa dicetak

## Struktur Artefak Model

Letakkan file hasil Google Colab di folder `models/`:

```text
models/
  phishing_cnn.keras
  tokenizer.pkl
  model_config.json
```

Konfigurasi inference mengikuti notebook final:

- `max_words`: `30000`
- `max_len`: `500`
- `threshold`: `0.5`
- padding dan truncating: `post`

## Persiapan

1. Buat virtual environment.

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependency.

```bash
pip install -r requirements.txt
```

3. Salin `.env.example` menjadi `.env`, lalu sesuaikan koneksi MySQL.

```text
SECRET_KEY=isi-dengan-secret-yang-kuat
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=project_azmi
DB_USER=root
DB_PASSWORD=
```

4. Buat database MySQL.

```sql
CREATE DATABASE project_azmi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

5. Buat tabel.

```bash
flask init-db
```

6. Buat akun Admin.

```bash
flask create-admin
```

7. Jalankan aplikasi.

```bash
flask run
```

Aplikasi dapat dibuka di `http://127.0.0.1:5000`.

## Catatan Implementasi

Aplikasi tidak melakukan training ulang model. Flask hanya memuat `phishing_cnn.keras`, `tokenizer.pkl`, dan `model_config.json` untuk inference/pengujian dataset.

Label tampilan yang digunakan:

- `0`: `Legitimate`
- `1`: `Spam/Phishing`
