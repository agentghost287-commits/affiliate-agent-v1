import hmac
import io
import os
from datetime import date

import pandas as pd
import streamlit as st

from core import clean_text, make_copy, score_product, validate_affiliate_url
from db import add_product, delete_product, get_setting, init_db, list_products, set_setting, update_product

st.set_page_config(page_title="Affiliate Agent V2", page_icon="🛍️", layout="wide")
init_db()

PLATFORMS = ["Shopee Affiliate", "TikTok Affiliate", "Tokopedia Affiliate", "Linkreator", "Lainnya"]
STOCK = ["Belum dicek", "Tersedia", "Terbatas", "Habis"]

def configured_password():
    try:
        secret = st.secrets.get("ADMIN_PASSWORD", "")
    except Exception:
        secret = ""
    return secret or os.getenv("ADMIN_PASSWORD", "")

def require_login():
    expected = configured_password()
    if not expected or expected == "change-this-password":
        st.error("ADMIN_PASSWORD belum dikonfigurasi. Isi di Streamlit Secrets atau environment variable sebelum memakai dashboard.")
        st.stop()
    if st.session_state.get("authenticated"):
        return
    st.title("🛍️ Affiliate Agent V2")
    st.caption("Dashboard pribadi. Login diperlukan.")
    with st.form("login"):
        password = st.text_input("Password admin", type="password")
        submitted = st.form_submit_button("Masuk")
    if submitted:
        if hmac.compare_digest(password, expected):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Password salah.")
    st.stop()

require_login()

with st.sidebar:
    st.header("Pengaturan")
    st.write("Mode: hemat biaya — tanpa API berbayar.")
    st.info("V2 membuat draft dan mencatat hasil. Tidak auto-posting atau auto-DM.")
    if st.button("Keluar"):
        st.session_state.clear()
        st.rerun()

st.title("🛍️ Affiliate Agent V2")
st.caption("Riset produk, skor prioritas, generator konten, checklist, dan tracking hasil.")

search = st.text_input("Cari produk/kategori/platform", placeholder="Contoh: dapur, Shopee, blender")
products = list_products(search.strip())
for row in products:
    row["score"] = score_product(row)
products_sorted = sorted(products, key=lambda r: r["score"], reverse=True)

tabs = st.tabs(["Dashboard", "Tambah/Edit Produk", "Generator Konten", "Tracking Hasil", "TikTok Affiliate", "Pemeriksaan", "Import/Ekspor"])

with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Produk", len(products))
    c2.metric("Prioritas skor ≥75", sum(r["score"] >= 75 for r in products))
    c3.metric("Klik tercatat", sum(int(r.get("clicks") or 0) for r in products))
    c4.metric("Komisi tercatat", f"Rp{sum(float(r.get('commission_earned') or 0) for r in products):,.0f}")
    if products_sorted:
        st.dataframe(pd.DataFrame(products_sorted), use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada produk. Tambahkan produk pertama di tab berikutnya.")

with tabs[1]:
    st.subheader("Tambah atau edit produk")
    options = ["Produk baru"] + [f"#{r['id']} — {r['product']}" for r in products]
    chosen_label = st.selectbox("Pilih data", options)
    existing = None
    if chosen_label != "Produk baru":
        chosen_id = int(chosen_label.split("—")[0].replace("#", "").strip())
        existing = next((r for r in products if r["id"] == chosen_id), None)
    base = existing or {}
    with st.form("product_form"):
        product = st.text_input("Nama produk *", value=base.get("product", ""))
        platform = st.selectbox("Program/platform", PLATFORMS, index=PLATFORMS.index(base.get("platform", PLATFORMS[0])) if base.get("platform") in PLATFORMS else 0)
        category = st.text_input("Kategori", value=base.get("category", ""))
        col1, col2 = st.columns(2)
        price = col1.number_input("Harga (Rp)", min_value=0, step=1000, value=int(base.get("price") or 0))
        commission = col2.number_input("Komisi (%)", min_value=0.0, max_value=100.0, step=0.5, value=float(base.get("commission_pct") or 0))
        col3, col4 = st.columns(2)
        rating = col3.number_input("Rating (0–5)", min_value=0.0, max_value=5.0, step=0.1, value=float(base.get("rating") or 0))
        sales_signal = col4.slider("Sinyal permintaan (0–100)", 0, 100, int(base.get("sales_signal") or 50))
        url = st.text_input("Link affiliate https", value=base.get("affiliate_url", ""))
        stock_status = st.selectbox("Status stok", STOCK, index=STOCK.index(base.get("stock_status", STOCK[0])) if base.get("stock_status") in STOCK else 0)
        checked_at = st.date_input("Tanggal cek harga/stok", value=date.today())
        notes = st.text_area("Catatan kelebihan, kekurangan, target pembeli", value=base.get("notes", ""))
        submitted = st.form_submit_button("Simpan produk")
    if submitted:
        ok, message = validate_affiliate_url(platform, url)
        if not product.strip():
            st.error("Nama produk wajib diisi.")
        elif not ok:
            st.error(message)
        else:
            data = {
                "product": clean_text(product, 180), "platform": platform, "category": clean_text(category, 100),
                "price": price, "commission_pct": commission, "rating": rating, "sales_signal": sales_signal,
                "affiliate_url": url.strip(), "notes": clean_text(notes, 1000), "stock_status": stock_status,
                "checked_at": checked_at.isoformat(), "clicks": int(base.get("clicks") or 0),
                "orders": int(base.get("orders") or 0), "commission_earned": float(base.get("commission_earned") or 0),
            }
            try:
                if existing:
                    update_product(existing["id"], data)
                    st.success("Produk diperbarui.")
                else:
                    add_product(data)
                    st.success("Produk tersimpan.")
                st.rerun()
            except Exception as exc:
                st.error(f"Gagal menyimpan. Mungkin produk/link sudah ada. Detail: {exc}")
    if existing and st.button("Hapus produk ini", type="secondary"):
        delete_product(existing["id"])
        st.success("Produk dihapus.")
        st.rerun()

with tabs[2]:
    st.subheader("Generator materi promosi")
    if not products_sorted:
        st.info("Tambahkan produk terlebih dahulu.")
    else:
        labels = [f"#{r['id']} — {r['product']} (skor {r['score']})" for r in products_sorted]
        chosen = st.selectbox("Pilih produk", labels)
        row = products_sorted[labels.index(chosen)]
        style = st.selectbox("Gaya konten", ["Edukasi", "Review jujur", "Masalah-solusi"])
        audience = st.text_input("Target audiens", "Orang yang sedang mencari produk ini")
        benefit = st.text_input("Manfaat yang dapat dibuktikan", str(row.get("notes") or "")[:160])
        disclosure = st.text_input("Disclosure affiliate", "Info: tautan ini adalah link affiliate. Saya dapat menerima komisi jika kamu membeli melalui tautan ini.")
        if st.button("Buat draft promosi"):
            title, copy = make_copy(row["product"], row["platform"], row["price"], row["affiliate_url"], benefit, audience, disclosure, style)
            st.text_input("Judul / hook", title)
            st.text_area("Caption / pesan promosi", copy, height=280)
            st.download_button("Unduh draft .txt", f"{title}\n\n{copy}", file_name="draft_affiliate.txt")
            st.caption("Periksa fakta, harga, stok, izin gambar/video, dan aturan platform sebelum publikasi.")

with tabs[3]:
    st.subheader("Tracking klik, order, komisi")
    if not products:
        st.info("Belum ada produk.")
    else:
        labels = [f"#{r['id']} — {r['product']}" for r in products]
        chosen = st.selectbox("Produk", labels, key="tracking_product")
        row = products[labels.index(chosen)]
        with st.form("tracking_form"):
            clicks = st.number_input("Klik", min_value=0, value=int(row.get("clicks") or 0))
            orders = st.number_input("Order", min_value=0, value=int(row.get("orders") or 0))
            earned = st.number_input("Komisi diterima (Rp)", min_value=0, step=1000, value=int(row.get("commission_earned") or 0))
            submitted = st.form_submit_button("Simpan hasil")
        if submitted:
            data = dict(row)
            data.update({"clicks": clicks, "orders": orders, "commission_earned": earned})
            update_product(row["id"], data)
            st.success("Hasil tersimpan.")
            st.rerun()
        if products:
            df = pd.DataFrame(products)
            df["conversion_pct"] = df.apply(lambda r: round((r["orders"] / r["clicks"] * 100), 2) if r["clicks"] else 0, axis=1)
            st.dataframe(df[["product", "platform", "clicks", "orders", "conversion_pct", "commission_earned"]], use_container_width=True, hide_index=True)

with tabs[4]:
    st.subheader("TikTok Ads Affiliate Program")
    st.write("Menu ini menyiapkan jawaban dan mencatat status onboarding. Pengisian survei tetap dilakukan manual di browser yang login ke akun TikTok Ads yang benar.")
    st.link_button("Buka survei onboarding TikTok Ads", "https://ads.tiktok.com/affiliate/onboarding/survey?modal=no&language=id")
    with st.form("tiktok_affiliate_form"):
        business_name = st.text_input("Business name", value=get_setting("tiktok_business_name", "Twinforce"))
        website_url = st.text_input("Website URL (opsional)", value=get_setting("tiktok_website_url", "https://agentghost287-commits.github.io/"))
        role_options = ["Creator", "Publisher/Website", "Agency/Network", "Other"]
        saved_role = get_setting("tiktok_role", "Creator")
        role = st.selectbox("What role best describes you?", role_options, index=role_options.index(saved_role) if saved_role in role_options else 0)
        strategy_options = ["Short video", "Displaying Banners & Graphics", "Educational Blog & Reviews", "Email Marketing & Newsletter", "Direct Referral & Community", "Other"]
        saved_strategies = [item for item in get_setting("tiktok_strategies", "Short video|Educational Blog & Reviews|Direct Referral & Community").split("|") if item in strategy_options]
        strategies = st.multiselect("What promotional strategies do you use?", strategy_options, default=saved_strategies)
        status_options = ["Belum diajukan", "Survei dikirim", "Menunggu review", "Disetujui", "Ditolak", "Perlu perbaikan"]
        saved_status = get_setting("tiktok_status", "Disetujui")
        status = st.selectbox("Status pendaftaran", status_options, index=status_options.index(saved_status) if saved_status in status_options else 0)
        referral_link = st.text_input("Referral link TikTok Ads", value=get_setting("tiktok_referral_link", "https://getstartedtiktok.partnerlinks.io/3pfhe1rsud4x"))
        commission_info = st.text_input("Komisi dasar", value=get_setting("tiktok_commission_info", "23% dari belanja advertiser baru selama 28 hari pada campaign pertama yang dibayar tunai"))
        confirmation_notes = st.text_area("Catatan konfirmasi/status", value=get_setting("tiktok_confirmation_notes", "Onboarding selesai 2026-12-30. Available Balance $0.00, Pending Balance $0.00. Link referral dapat butuh sampai 5 menit untuk aktif."), placeholder="Contoh: tanggal kirim, email konfirmasi, paket komisi, atau alasan review")
        submitted = st.form_submit_button("Simpan draft & status")
    if submitted:
        set_setting("tiktok_business_name", clean_text(business_name, 180))
        set_setting("tiktok_website_url", website_url.strip())
        set_setting("tiktok_role", role)
        set_setting("tiktok_strategies", "|".join(strategies))
        set_setting("tiktok_status", status)
        set_setting("tiktok_referral_link", referral_link.strip())
        set_setting("tiktok_commission_info", clean_text(commission_info, 300))
        set_setting("tiktok_confirmation_notes", clean_text(confirmation_notes, 1000))
        st.success("Draft dan status TikTok Affiliate tersimpan.")
        st.rerun()
    st.subheader("Checklist sebelum klik Confirmation")
    tiktok_checks = [
        "Akun TikTok Ads yang aktif sudah benar.",
        "Business name sesuai nama bisnis atau akun kreator.",
        "Website URL bisa dibuka publik.",
        "Kode negara nomor HP Indonesia +62 dan nomor aktif.",
        "Role dan strategi promosi sesuai aktivitas nyata.",
        "Syarat program dan kebijakan promosi sudah dibaca.",
        "Screenshot/email konfirmasi disimpan setelah survei dikirim.",
    ]
    passed_tiktok = sum(st.checkbox(item, key=f"tiktok_check_{i}") for i, item in enumerate(tiktok_checks))
    st.metric("Checklist TikTok selesai", f"{passed_tiktok}/{len(tiktok_checks)}")
    draft = "\n".join([
        "TikTok Ads Affiliate Program — Draft Onboarding",
        f"Business name: {get_setting('tiktok_business_name', 'Twinforce')}",
        f"Website URL: {get_setting('tiktok_website_url', 'https://agentghost287-commits.github.io/')}",
        "Phone number: isi manual dengan kode negara Indonesia +62",
        f"Role: {get_setting('tiktok_role', 'Creator')}",
        f"Promotional strategies: {get_setting('tiktok_strategies', 'Short video|Educational Blog & Reviews|Direct Referral & Community').replace('|', ', ')}",
        f"Status: {get_setting('tiktok_status', 'Disetujui')}",
        f"Referral link: {get_setting('tiktok_referral_link', 'https://getstartedtiktok.partnerlinks.io/3pfhe1rsud4x')}",
        f"Komisi dasar: {get_setting('tiktok_commission_info', '23% dari belanja advertiser baru selama 28 hari pada campaign pertama yang dibayar tunai')}",
        f"Catatan: {get_setting('tiktok_confirmation_notes', 'Onboarding selesai 2026-12-30. Available Balance $0.00, Pending Balance $0.00.')}",
    ])
    st.text_area("Draft jawaban siap salin", draft, height=220)
    st.download_button("Unduh draft TikTok Affiliate .txt", draft, file_name="tiktok_affiliate_onboarding.txt")
    st.warning("Jangan simpan password, OTP, atau nomor HP lengkap di catatan dashboard ini.")

with tabs[5]:
    st.subheader("Pemeriksaan sebelum publikasi")
    checks = [
        "Saya punya hak/izin menggunakan foto, video, musik, dan materi produk.",
        "Klaim manfaat sesuai fakta dan dapat dibuktikan.",
        "Harga, stok, dan spesifikasi sudah diperiksa.",
        "Link mengarah ke produk benar dan program mengizinkan kanal ini.",
        "Konten mengungkapkan hubungan affiliate secara jelas.",
        "Pesan langsung hanya untuk orang yang menyetujui promosi.",
        "Ada cara berhenti menerima pesan dan permintaan berhenti dihormati.",
        "Tidak spam, klik palsu, order palsu, atau janji penghasilan.",
    ]
    passed = sum(st.checkbox(item, key=f"check_{i}") for i, item in enumerate(checks))
    st.metric("Pemeriksaan selesai", f"{passed}/{len(checks)}")
    if passed == len(checks):
        st.success("Checklist lengkap. Tetap periksa kebijakan program dan kanal.")
    else:
        st.warning("Jangan publikasikan sebelum poin relevan diperiksa.")

with tabs[6]:
    st.subheader("Import dan ekspor")
    uploaded = st.file_uploader("Import CSV produk", type=["csv"])
    if uploaded and st.button("Import CSV"):
        try:
            df = pd.read_csv(uploaded)
            count = 0
            for _, item in df.iterrows():
                platform = str(item.get("platform") or "Lainnya")
                if platform not in PLATFORMS:
                    platform = "Lainnya"
                ok, _ = validate_affiliate_url(platform, str(item.get("affiliate_url") or ""))
                if not ok or not str(item.get("product") or "").strip():
                    continue
                add_product({
                    "product": clean_text(item.get("product"), 180), "platform": platform,
                    "category": clean_text(item.get("category"), 100), "price": float(item.get("price") or 0),
                    "commission_pct": float(item.get("commission_pct") or 0), "rating": float(item.get("rating") or 0),
                    "sales_signal": int(item.get("sales_signal") or 50), "affiliate_url": str(item.get("affiliate_url") or "").strip(),
                    "notes": clean_text(item.get("notes"), 1000), "stock_status": str(item.get("stock_status") or "Belum dicek"),
                    "checked_at": str(item.get("checked_at") or ""), "clicks": int(item.get("clicks") or 0),
                    "orders": int(item.get("orders") or 0), "commission_earned": float(item.get("commission_earned") or 0),
                })
                count += 1
            st.success(f"{count} produk diimport.")
            st.rerun()
        except Exception as exc:
            st.error(f"Import gagal: {exc}")
    if products:
        export = pd.DataFrame(products)
        st.download_button("Unduh katalog CSV", export.to_csv(index=False).encode("utf-8-sig"), file_name="affiliate_products_v2.csv", mime="text/csv")
        st.dataframe(export, use_container_width=True, hide_index=True)

st.divider()
st.caption("Affiliate Agent V2 • Dashboard pribadi • Draft dan tracking manual • Bukan jaminan penghasilan")
