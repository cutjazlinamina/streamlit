# Dasbor Persediaan Royal PetCare (A26-CS071)

Dasbor Streamlit untuk memantau stok, tanggal kedaluwarsa, penjualan, dan nilai stok berisiko.

## Cara menjalankan
Butuh Python 3.10 atau lebih baru.

```bash
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux
pip install -r requirements.txt
streamlit run dashboard.py
```
Buka http://localhost:8501.

## Data
- **Google Drive** (bawaan): berkas harus dibagikan "Anyone with the link".
- **Unggah CSV**: dua berkas, batch stok dan penjualan harian.
  - Batch: `batch_id, product_id, product_name, category, unit_price, initial_stock, quantity_sold, current_stock, entry_date, expiry_date`
  - Penjualan: `batch_id, product_id, sale_date, qty`
  - Format tanggal: `YYYY-MM-DD`

Data bersifat **SINTETIS**, bukan transaksi asli Royal PetCare. Pola penjualan harian dibuat seragam,
sehingga tren tidak menggambarkan musim atau promo.

## Deploy (gratis)
Push ketiga berkas ke GitHub, lalu di https://share.streamlit.io pilih repo dan `dashboard.py`.
