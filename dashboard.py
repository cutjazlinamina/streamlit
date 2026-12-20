"""Dasbor persediaan Royal PetCare (A26-CS071)."""
import pandas as pd
import plotly.express as px
import streamlit as st

# Sumber bawaan: berkas Google Drive yang sama dengan notebook analisis
DRIVE = "https://drive.google.com/uc?export=download&id="
URL_BATCH = DRIVE + "1pPoTwK1Xbn729mUdosd0IIMH205WHmDC"
URL_SALES = DRIVE + "1M6yD89_jSqwoc3XLbODayWG8M3OyU0QW"

KOLOM_BATCH = ["batch_id", "product_id", "product_name", "category", "unit_price",
               "initial_stock", "quantity_sold", "current_stock", "entry_date", "expiry_date"]
KOLOM_SALES = ["batch_id", "product_id", "sale_date", "qty"]
WARNA = "#0F766E"

st.set_page_config(page_title="Royal PetCare", page_icon="🐾", layout="wide")


@st.cache_data(ttl=600, show_spinner="Memuat data...")
def baca_csv(sumber):
    return pd.read_csv(sumber)


def validasi(df, wajib, tanggal, angka, nama):
    """Cek kolom wajib, lalu buang baris kosong, salah format, negatif, atau duplikat."""
    hilang = [k for k in wajib if k not in df.columns]
    if hilang:
        st.error(f"Data {nama} tidak punya kolom: {', '.join(hilang)}. Perbaiki CSV lalu unggah ulang.")
        st.stop()
    df = df.copy()
    for k in tanggal:
        df[k] = pd.to_datetime(df[k], errors="coerce", format="%Y-%m-%d")
    for k in angka:
        df[k] = pd.to_numeric(df[k], errors="coerce")
    bersih = df.dropna(subset=wajib)
    bersih = bersih[(bersih[angka] >= 0).all(axis=1)].drop_duplicates()
    if nama == "batch":
        bersih = bersih[bersih["expiry_date"] > bersih["entry_date"]].drop_duplicates("batch_id")
    if len(bersih) < len(df):
        st.warning(f"{len(df) - len(bersih):,} baris {nama} tidak valid atau duplikat, tidak dihitung.")
    if bersih.empty:
        st.error(f"Tidak ada baris {nama} yang valid.")
        st.stop()
    return bersih


def hitung_kolom_bantu(df, acuan):
    df = df.copy()
    df["umur_batch"] = (acuan - df["entry_date"]).dt.days
    df["persen_terjual"] = df["quantity_sold"] / df["initial_stock"].clip(lower=1) * 100
    df["sisa_hari"] = (df["expiry_date"] - acuan).dt.days
    akhir_jual = df["expiry_date"].where(df["expiry_date"] < acuan, acuan)
    hari_jual = (akhir_jual - df["entry_date"]).dt.days.clip(lower=1)
    laju = df["quantity_sold"] / hari_jual
    lewat = df["sisa_hari"] < 0
    df["perkiraan_sisa"] = (df["current_stock"] - laju * df["sisa_hari"]).clip(lower=0).mask(lewat, 0)
    df["nilai_kedaluwarsa"] = (df["current_stock"] * df["unit_price"]).where(lewat, 0)
    df["nilai_berisiko"] = df["nilai_kedaluwarsa"] + df["perkiraan_sisa"] * df["unit_price"]
    df["stok_berisiko"] = df["current_stock"].where(lewat, df["perkiraan_sisa"])
    return df


def rupiah(x):
    if x >= 1e6:
        return f"Rp {x / 1e6:,.1f} jt".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"Rp {x:,.0f}".replace(",", ".")


def kartu(kolom, judul, nilai, catatan, warna):
    kolom.markdown(
        f"<div style='background:{warna};color:#1f2937;padding:16px;border-radius:10px;margin-bottom:8px'>"
        f"{judul}<div style='font-size:1.8rem;font-weight:700'>{nilai}</div>"
        f"<small>{catatan}</small></div>", unsafe_allow_html=True)


def unduh(df, nama_file):
    st.download_button("Unduh CSV", df.to_csv(index=False).encode("utf-8"), nama_file, "text/csv")


# ---------- Sumber data ----------
with st.sidebar:
    st.header("Sumber data")
    mode = st.radio("Ambil data dari", ["Google Drive", "Unggah CSV"])
    if mode == "Unggah CSV":
        src_batch = st.file_uploader("Data batch stok", type="csv")
        src_sales = st.file_uploader("Data penjualan harian", type="csv")
    else:
        src_batch, src_sales = URL_BATCH, URL_SALES
        if st.button("Muat ulang data"):
            baca_csv.clear()
    acuan = pd.Timestamp(st.date_input(
        "Tanggal acuan", value=pd.Timestamp("2026-11-25"),
        help="Bawaan: tanggal snapshot data sintetis. Ganti ke hari ini untuk data baru."))

st.title("Persediaan Royal PetCare")

if src_batch is None or src_sales is None:
    st.info("Unggah kedua berkas CSV di panel kiri untuk menampilkan dasbor.")
    st.stop()
try:
    batch, sales = baca_csv(src_batch), baca_csv(src_sales)
except Exception as e:
    st.error(f"Data gagal dimuat. Cek koneksi/izin Drive, atau pilih Unggah CSV. Detail: {e}")
    st.stop()

batch = validasi(batch, KOLOM_BATCH, ["entry_date", "expiry_date"],
                 ["unit_price", "initial_stock", "quantity_sold", "current_stock"], "batch")
sales = validasi(sales, KOLOM_SALES, ["sale_date"], ["qty"], "penjualan")
if "data_source" in batch and batch["data_source"].eq("SINTETIS").any():
    st.caption("⚠️ Data SINTETIS untuk demonstrasi, bukan transaksi asli Royal PetCare.")

# ---------- Filter ----------
_, f1, f2 = st.columns([2, 1, 1])
kategori = f1.selectbox("Kategori", ["Semua kategori"] + sorted(batch["category"].unique()))
periode = f2.selectbox("Periode penjualan", ["6 bulan terakhir", "3 bulan terakhir", "Seluruh periode"])

df = hitung_kolom_bantu(batch, acuan)
if kategori != "Semua kategori":
    df = df[df["category"] == kategori]
jual = sales[sales["batch_id"].isin(df["batch_id"]) & (sales["sale_date"] < acuan)]

akhir = min(acuan - pd.Timedelta(days=1), sales["sale_date"].max())
if periode == "Seluruh periode":
    awal = sales["sale_date"].min()
else:
    awal = (akhir - pd.DateOffset(months=int(periode[0]))).replace(day=1)
jual = jual[jual["sale_date"].between(awal, akhir)]

tab_dasbor, tab_stok, tab_laporan = st.tabs(["Dasbor", "Stok Barang", "Laporan"])
ada = df["current_stock"] > 0
segera = df[ada & df["sisa_hari"].between(0, 30)].sort_values(
    ["sisa_hari", "current_stock"], ascending=[True, False])

# ---------- Dasbor ----------
with tab_dasbor:
    k = st.columns(4)
    exp = df[ada & (df["sisa_hari"] < 0)]
    b60 = df[ada & df["sisa_hari"].between(31, 60)]
    kartu(k[0], "Sudah kedaluwarsa", f"{exp['current_stock'].sum():,.0f} unit",
          f"{len(exp):,} batch, {rupiah(exp['nilai_kedaluwarsa'].sum())}", "#FECACA")
    kartu(k[1], "Kedaluwarsa 0-30 hari", f"{segera['current_stock'].sum():,.0f} unit",
          f"{len(segera):,} batch", "#FED7AA")
    kartu(k[2], "Kedaluwarsa 31-60 hari", f"{b60['current_stock'].sum():,.0f} unit",
          f"{len(b60):,} batch", "#FEF08A")
    kartu(k[3], "Nilai stok berisiko", rupiah(df["nilai_berisiko"].sum()),
          f"{df['perkiraan_sisa'].sum():,.0f} unit diperkirakan tidak habis", "#BAE6FD")

    st.subheader("Ringkasan penjualan")
    mode_waktu = st.radio("Kelompokkan", ["Harian", "Mingguan", "Bulanan"], index=2, horizontal=True)
    if jual.empty:
        st.info("Tidak ada data penjualan pada filter ini.")
    else:
        harian = jual.groupby("sale_date")["qty"].sum().reindex(
            pd.date_range(awal, akhir), fill_value=0)
        tren = harian.resample({"Harian": "D", "Mingguan": "W", "Bulanan": "MS"}[mode_waktu]).sum()
        fig = px.line(x=tren.index, y=tren.values, labels={"x": "", "y": "Unit terjual"},
                      color_discrete_sequence=[WARNA])
        fig.update_yaxes(rangemode="tozero")
        st.plotly_chart(fig, width="stretch")

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Peringkat produk")
        urutan = st.radio("Tampilkan", ["Terlaris", "Paling lambat"], horizontal=True)
        total = jual.groupby("product_id")["qty"].sum()
        # reindex: produk tanpa penjualan tetap ikut (0/hari)
        produk = df.drop_duplicates("product_id").set_index("product_id")["product_name"]
        laju = pd.DataFrame({"produk": produk,
                             "per_hari": total.reindex(produk.index, fill_value=0) / max((akhir - awal).days + 1, 1)})
        top = (laju.nlargest if urutan == "Terlaris" else laju.nsmallest)(5, "per_hari")
        fig = px.bar(top, x="per_hari", y="produk", orientation="h",
                     text=top["per_hari"].map(lambda v: f"{v:.2f}/hari".replace(".", ",")),
                     labels={"per_hari": "Unit per hari", "produk": ""},
                     color_discrete_sequence=[WARNA])
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch")
    with kanan:
        st.subheader("Perlu diperhatikan")
        if segera.empty:
            st.success("Tidak ada batch yang kedaluwarsa dalam 30 hari.")
        else:
            t = segera.head(5)
            st.dataframe(pd.DataFrame({
                "Produk": t["product_name"], "Batch": t["batch_id"], "Stok": t["current_stock"],
                "Kedaluwarsa": t["sisa_hari"].map(lambda h: f"{h} hari")}),
                hide_index=True, width="stretch")
            st.caption("Daftar lengkap ada di tab Stok Barang.")

    st.subheader("Nilai berisiko per kategori")
    per_kat = df.groupby("category", as_index=False)["nilai_berisiko"].sum().sort_values("nilai_berisiko")
    fig = px.bar(per_kat, x="nilai_berisiko", y="category", orientation="h",
                 text=per_kat["nilai_berisiko"].map(rupiah),
                 labels={"nilai_berisiko": "Rupiah", "category": ""},
                 color_discrete_sequence=[WARNA])
    st.plotly_chart(fig, width="stretch")
    st.caption("Berdasarkan harga jual. Rincian per produk ada di tab Laporan.")

# ---------- Stok Barang ----------
with tab_stok:
    kolom = {"product_name": "Produk", "category": "Kategori", "batch_id": "Batch",
             "umur_batch": "Umur (hari)", "persen_terjual": "Terjual (%)",
             "current_stock": "Stok", "nilai": "Nilai (Rp)"}
    lama = df[ada & (df["umur_batch"] >= 90) & (df["persen_terjual"] < 10)]
    lama = lama.assign(nilai=lama["current_stock"] * lama["unit_price"]).sort_values(
        "umur_batch", ascending=False)
    lama = lama[list(kolom)].round({"persen_terjual": 1}).rename(columns=kolom)
    st.subheader(f"Stok mengendap ({len(lama):,} batch)")
    st.dataframe(lama, hide_index=True, width="stretch")
    unduh(lama, "stok_mengendap.csv")

    daftar = segera[["product_name", "category", "batch_id", "current_stock", "expiry_date", "sisa_hari"]]
    daftar = daftar.assign(expiry_date=daftar["expiry_date"].dt.date)
    daftar.columns = ["Produk", "Kategori", "Batch", "Stok", "Tanggal kedaluwarsa", "Sisa hari"]
    st.subheader(f"Kedaluwarsa dalam 30 hari ({len(daftar):,} batch)")
    st.dataframe(daftar, hide_index=True, width="stretch")
    unduh(daftar, "segera_kedaluwarsa.csv")

# ---------- Laporan ----------
with tab_laporan:
    st.subheader("10 produk dengan nilai berisiko terbesar")
    lap = df.groupby(["product_id", "product_name", "category"], as_index=False)[
        ["stok_berisiko", "nilai_berisiko"]].sum().nlargest(10, "nilai_berisiko")
    lap = lap.drop(columns="product_id").round(0)
    lap.columns = ["Produk", "Kategori", "Stok berisiko", "Nilai (Rp)"]
    lap.insert(0, "Peringkat", range(1, len(lap) + 1))
    st.dataframe(lap, hide_index=True, width="stretch")
    unduh(lap, "produk_berisiko.csv")
