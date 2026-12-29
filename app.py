import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path
import re

st.set_page_config(page_title="Affiliate Agent V1", page_icon="🛍️", layout="wide")

DATA = Path("products.csv")
COLUMNS = ["product", "platform", "category", "price", "commission_pct", "rating", "sales_signal", "affiliate_url", "notes"]

def load_data():
    if DATA.exists():
        try:
            df = pd.read_csv(DATA)
            for c in COLUMNS:
                if c not in df.columns:
                    df[c] = ""
            return df[COLUMNS]
        except Exception:
            pass
    return pd.DataFrame(columns=COLUMNS)

def save_data(df):
    df.to_csv(DATA, index=False)

def score_product(row):
    # Simple transparent heuristic; not a prediction of sales.
    try:
        commission = min(float(row["commission_pct"]), 30) / 30 * 25
        rating = max(0, min(float(row["rating"]), 5)) / 5 * 20
        signal = max(0, min(float(row["sales_signal"]), 100)) / 100 * 25
        price = float(row["price"])
        price_score = 15 if 20000 <= price <= 500000 else 9
        content_score = 15 if str(row["category"]).strip() else 7
        return round(commission + rating + signal + price_score + content_score)
    except Exception:
        return 0

def make_copy(product, platform, price, url, benefit, audience, disclosure):
    title = f"Rekomendasi {product}: cek dulu sebelum membeli"
    hook = f"Lagi mencari {product}? Ini beberapa hal yang bisa kamu pertimbangkan."
    body = (
        f"{hook}\n\n"
        f"Cocok dipertimbangkan jika kamu membutuhkan {benefit or 'produk sesuai kebutuhan sehari-hari'}. "
        f"Perhatikan spesifikasi, ulasan pembeli, dan kecocokan dengan kebutuhanmu sebelum checkout."
    )
    if price:
        body += f"\nHarga yang tercatat saat dibuat: Rp{int(price):,}. Harga dan stok dapat berubah."
    body += f"\n\n{disclosure}\n"
    if url:
        body += f"Link produk: {url}\n"
    body += "\n#RekomendasiProduk #Affiliate"
    return title, body

st.title("🛍️ Affiliate Agent V1")
st.caption("Pusat kerja affiliate sederhana: riset produk, skor prioritas, materi promosi, dan pemeriksaan kepatuhan.")

with st.sidebar:
    st.header("Pengaturan")
    st.write("Mode: hemat biaya — tanpa API berbayar.")
    st.info("V1 membuat draft. Tidak mengirim pesan atau mempublikasikan konten otomatis.")
    st.caption("Simpan file products.csv secara berkala sebagai cadangan.")

tabs = st.tabs(["Dashboard", "Tambah Produk", "Generator Konten", "Pemeriksaan", "Ekspor"])

with tabs[0]:
    df = load_data()
    st.subheader("Ringkasan katalog")
    c1, c2, c3 = st.columns(3)
    c1.metric("Produk tersimpan", len(df))
    c2.metric("Platform", df["platform"].nunique() if len(df) else 0)
    c3.metric("Produk prioritas (skor ≥ 75)", sum(df.apply(score_product, axis=1) >= 75) if len(df) else 0)
    if len(df):
        view = df.copy()
        view["score"] = view.apply(score_product, axis=1)
        view = view.sort_values("score", ascending=False)
        st.dataframe(view, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada produk. Buka tab Tambah Produk untuk memasukkan produk pertama.")

with tabs[1]:
    st.subheader("Masukkan produk affiliate")
    with st.form("add_product"):
        product = st.text_input("Nama produk *")
        platform = st.selectbox("Program/platform", ["Shopee Affiliate", "TikTok Affiliate", "Tokopedia Affiliate", "Lainnya"])
        category = st.text_input("Kategori", placeholder="Contoh: perlengkapan dapur")
        col1, col2 = st.columns(2)
        price = col1.number_input("Harga (Rp)", min_value=0, step=1000, value=0)
        commission = col2.number_input("Komisi (%)", min_value=0.0, max_value=100.0, step=0.5, value=0.0)
        col3, col4 = st.columns(2)
        rating = col3.number_input("Rating (0–5)", min_value=0.0, max_value=5.0, step=0.1, value=0.0)
        sales_signal = col4.slider("Sinyal permintaan (perkiraan 0–100)", 0, 100, 50)
        url = st.text_input("Link affiliate (boleh dikosongkan)")
        notes = st.text_area("Catatan: kelebihan, kekurangan, target pembeli")
        submitted = st.form_submit_button("Simpan produk")
        if submitted:
            if not product.strip():
                st.error("Nama produk wajib diisi.")
            elif url and not re.match(r"^https?://", url.strip(), re.I):
                st.error("Link harus diawali http:// atau https://.")
            else:
                current = load_data()
                new_row = {
                    "product": product.strip(), "platform": platform, "category": category.strip(),
                    "price": price, "commission_pct": commission, "rating": rating,
                    "sales_signal": sales_signal, "affiliate_url": url.strip(), "notes": notes.strip()
                }
                current = pd.concat([current, pd.DataFrame([new_row])], ignore_index=True)
                save_data(current)
                st.success("Produk tersimpan.")
                st.rerun()

with tabs[2]:
    st.subheader("Generator materi promosi")
    df = load_data()
    names = df["product"].dropna().astype(str).tolist() if len(df) else []
    if not names:
        st.info("Tambahkan produk terlebih dahulu.")
    else:
        chosen = st.selectbox("Pilih produk", names)
        row = df[df["product"].astype(str) == chosen].iloc[-1]
        audience = st.text_input("Target audiens", "Orang yang sedang mencari produk ini")
        benefit = st.text_input("Manfaat yang benar-benar dapat dibuktikan", str(row["notes"])[:160])
        disclosure = st.text_input("Disclosure affiliate", "Info: tautan ini adalah link affiliate. Saya dapat menerima komisi jika kamu membeli melalui tautan ini.")
        if st.button("Buat draft promosi"):
            title, copy = make_copy(chosen, row["platform"], row["price"], row["affiliate_url"], benefit, audience, disclosure)
            st.text_input("Judul / hook", title)
            st.text_area("Caption / pesan promosi", copy, height=260)
            st.download_button("Unduh draft .txt", f"{title}\n\n{copy}", file_name="draft_affiliate.txt")
            st.caption("Periksa fakta, harga, stok, izin penggunaan gambar/video, dan aturan platform sebelum dipublikasikan.")

with tabs[3]:
    st.subheader("Pemeriksaan sebelum publikasi")
    checks = [
        "Saya punya hak/izin menggunakan foto, video, musik, dan materi produk.",
        "Klaim manfaat sesuai fakta dan dapat dibuktikan.",
        "Harga, stok, dan spesifikasi sudah diperiksa; tidak menjanjikan hal yang belum pasti.",
        "Link mengarah ke halaman produk yang benar dan program affiliate mengizinkan kanal ini.",
        "Konten mengungkapkan hubungan affiliate secara jelas.",
        "Pesan langsung hanya dikirim kepada orang yang telah menyetujui menerima promosi.",
        "Ada cara mudah untuk berhenti menerima pesan; permintaan berhenti akan dihormati.",
        "Konten tidak menyesatkan, tidak spam, dan tidak menggunakan klik/pesanan palsu."
    ]
    passed = 0
    for item in checks:
        if st.checkbox(item, key="check_" + str(checks.index(item))):
            passed += 1
    st.metric("Pemeriksaan selesai", f"{passed}/{len(checks)}")
    if passed == len(checks):
        st.success("Checklist lengkap. Ini bukan jaminan persetujuan platform; tetap periksa kebijakan program dan kanal.")
    else:
        st.warning("Jangan publikasikan sebelum semua poin yang relevan diperiksa.")

with tabs[4]:
    st.subheader("Ekspor dan cadangan")
    df = load_data()
    if len(df):
        export = df.copy()
        export["score"] = export.apply(score_product, axis=1)
        st.download_button("Unduh katalog CSV", export.to_csv(index=False).encode("utf-8-sig"),
                           file_name="affiliate_products.csv", mime="text/csv")
        st.dataframe(export, use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada data untuk diekspor.")

st.divider()
st.caption(f"Affiliate Agent V1 • Draft tool • {datetime.now().strftime('%Y-%m-%d')}")
