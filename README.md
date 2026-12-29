# Affiliate Agent V2

Dashboard pribadi untuk riset produk affiliate, skor prioritas, generator draft konten, checklist kepatuhan, dan tracking klik/order/komisi.

## Keamanan
- Wajib login dengan `ADMIN_PASSWORD` dari Streamlit Secrets atau environment variable.
- Jangan commit `.streamlit/secrets.toml`, `.env`, database, atau link/data pribadi yang tidak ingin publik.
- Aplikasi tidak auto-posting, auto-DM, scraping, klik palsu, atau order palsu.
- Skor adalah heuristik prioritas, bukan prediksi penjualan/penghasilan.
- Selalu tampilkan disclosure affiliate dan periksa aturan program/platform.

## Fitur
- SQLite lokal/persisten melalui `AFFILIATE_DB_PATH`.
- Tambah, edit, hapus, cari produk.
- Status stok dan tanggal cek harga/stok.
- Validasi link https dan domain platform.
- Generator caption gaya Edukasi, Review jujur, Masalah-solusi.
- Tracking klik, order, konversi, komisi diterima.
- Import/ekspor CSV.
- Checklist sebelum publikasi.

## Jalankan lokal
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Edit ADMIN_PASSWORD
streamlit run app.py
```

Alternatif environment variable:
```bash
ADMIN_PASSWORD='password-kuat' AFFILIATE_DB_PATH='data/affiliate.db' streamlit run app.py
```

## Deploy
Untuk Streamlit Community Cloud:
1. Gunakan repo private bila dashboard hanya untuk pribadi, atau pastikan autentikasi aktif.
2. Isi `ADMIN_PASSWORD` di Secrets, bukan di kode.
3. Storage cloud dapat bersifat sementara; untuk data jangka panjang gunakan database eksternal/persisten dan backup CSV berkala.
4. Jangan masukkan API key/password media sosial ke repo.

## Test
```bash
pip install pytest
pytest -q
```
