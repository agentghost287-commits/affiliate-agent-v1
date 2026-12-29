import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import make_copy, score_product, validate_affiliate_url

def test_score_and_url():
    assert score_product({"commission_pct":30,"rating":5,"sales_signal":100,"price":100000,"category":"dapur"}) == 100
    assert validate_affiliate_url("Shopee Affiliate", "https://shopee.co.id/produk")[0]
    assert not validate_affiliate_url("Shopee Affiliate", "http://shopee.co.id/produk")[0]
    assert not validate_affiliate_url("Shopee Affiliate", "https://example.com/produk")[0]

def test_copy_disclosure():
    title, body = make_copy("Blender", "Shopee Affiliate", 150000, "https://shopee.co.id/x", "membuat jus", "ibu rumah tangga", "Disclosure affiliate.", "Review jujur")
    assert "Blender" in title
    assert "Disclosure affiliate" in body
    assert "Rp150,000" in body
