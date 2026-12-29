import re
from urllib.parse import urlparse

ALLOWED_DOMAINS = {
    "Shopee Affiliate": ("shopee.co.id", "shope.ee", "s.shopee.co.id"),
    "TikTok Affiliate": ("tiktok.com", "vt.tiktok.com", "vm.tiktok.com"),
    "Tokopedia Affiliate": ("tokopedia.com", "tokopedia.link"),
    "Linkreator": ("linkreator.id",),
    "Lainnya": (),
}

def score_product(row):
    try:
        commission = min(float(row.get("commission_pct") or 0), 30) / 30 * 25
        rating = max(0, min(float(row.get("rating") or 0), 5)) / 5 * 20
        signal = max(0, min(float(row.get("sales_signal") or 0), 100)) / 100 * 25
        price = float(row.get("price") or 0)
        price_score = 15 if 20000 <= price <= 500000 else 9 if price else 0
        content_score = 15 if str(row.get("category") or "").strip() else 7
        stock_score = 0 if str(row.get("stock_status") or "").lower() == "habis" else 0
        return max(0, min(100, round(commission + rating + signal + price_score + content_score + stock_score)))
    except Exception:
        return 0

def validate_affiliate_url(platform, url):
    url = (url or "").strip()
    if not url:
        return True, ""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        return False, "Link affiliate wajib memakai https:// dan domain yang valid."
    host = parsed.netloc.lower().split(":")[0]
    allowed = ALLOWED_DOMAINS.get(platform, ())
    if allowed and not any(host == d or host.endswith("." + d) for d in allowed):
        return False, f"Domain {host} tidak sesuai platform {platform}. Periksa lagi link-nya."
    return True, ""

def make_copy(product, platform, price, url, benefit, audience, disclosure, style="Edukasi"):
    product = (product or "produk ini").strip()
    benefit = (benefit or "kebutuhan sehari-hari").strip()
    audience = (audience or "kamu yang sedang mencari produk ini").strip()
    if style == "Review jujur":
        title = f"Review jujur {product}: plus minusnya sebelum checkout"
        hook = f"Buat {audience}, ini hal yang perlu dicek dari {product}."
    elif style == "Masalah-solusi":
        title = f"Lagi cari solusi untuk {benefit}? Cek {product} dulu"
        hook = f"Kalau kebutuhanmu {benefit}, {product} bisa masuk daftar pertimbangan."
    else:
        title = f"Rekomendasi {product}: cek dulu sebelum membeli"
        hook = f"Lagi mencari {product}? Ini beberapa hal yang bisa kamu pertimbangkan."
    body = (
        f"{hook}\n\n"
        f"Cocok dipertimbangkan untuk {audience} yang membutuhkan {benefit}. "
        "Perhatikan spesifikasi, ulasan pembeli, kekurangan produk, dan kecocokan dengan kebutuhanmu sebelum checkout."
    )
    if price:
        body += f"\nHarga tercatat saat dibuat: Rp{int(price):,}. Harga dan stok dapat berubah."
    body += f"\n\n{disclosure}\n"
    if url:
        body += f"Link produk: {url}\n"
    body += "\n#RekomendasiProduk #Affiliate #ReviewJujur"
    return title, body

def clean_text(value, limit=500):
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]
