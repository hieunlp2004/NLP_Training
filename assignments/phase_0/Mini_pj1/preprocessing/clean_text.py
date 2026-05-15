"""
clean_text.py
-------------
Các hàm chuẩn hóa và làm sạch văn bản tiếng Việt cho hệ thống tìm kiếm thuốc/TPCN.
"""

import re
import unicodedata
from typing import Optional


# ---------------------------------------------------------------------------
# Bảng từ viết tắt thông dụng trong ngành dược / TPCN
# ---------------------------------------------------------------------------
ABBREVIATION_MAP = {
    # Đơn vị
    "mg": "miligam",
    "mcg": "microgram",
    "iu": "đơn vị quốc tế",
    "ml": "mililit",
    # Dạng bào chế
    "tpcn": "thực phẩm chức năng",
    "vtm": "vitamin",
    "vit": "vitamin",
    # Từ thông dụng
    "sp": "sản phẩm",
    "hsd": "hạn sử dụng",
    "nsx": "nhà sản xuất",
    "nk": "nhập khẩu",
    "pp": "phân phối",
    "đk": "đăng ký",
    "tp": "thành phố",
    # Quốc gia
    "us": "mỹ",
    "usa": "mỹ",
    "uk": "anh",
    "jp": "nhật",
}

# Từ nhiễu không có giá trị tìm kiếm
STOPWORDS = {
    "và", "của", "là", "các", "cho", "với", "trong", "có",
    "được", "từ", "không", "một", "này", "đến", "khi", "về",
    "theo", "bởi", "để", "tại", "trên", "sau", "đã", "sẽ",
    "rất", "như", "hay", "hoặc", "cũng", "vì", "mà", "thì",
    "nên", "nếu", "vào", "ra", "lên", "xuống", "đây", "đó",
    "hơn", "nhất", "thêm", "bao", "nhiêu", "giúp", "hỗ", "trợ",
}


# ---------------------------------------------------------------------------
# Hàm chuẩn hóa cơ bản
# ---------------------------------------------------------------------------

def normalize_unicode(text: str) -> str:
    """Chuẩn hóa unicode về dạng NFC (quan trọng với tiếng Việt)."""
    return unicodedata.normalize("NFC", text)


def normalize_whitespace(text: str) -> str:
    """Gộp nhiều khoảng trắng / xuống dòng thành một khoảng trắng."""
    text = text.replace("\n", " ").replace("\t", " ").replace("\r", " ")
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def remove_special_characters(text: str, keep_digits: bool = True) -> str:
    """
    Loại bỏ ký tự đặc biệt, giữ lại chữ cái, số và khoảng trắng.
    keep_digits=False nếu không cần số (ít dùng trong search).
    """
    pattern = r"[^\w\s]" if keep_digits else r"[^\D\s]"
    # \w bao gồm [a-zA-Z0-9_] — với tiếng Việt cần giữ dấu → dùng cách khác
    text = re.sub(r"[^\w\sáàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵđÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴĐ]",
                  " ", text)
    return normalize_whitespace(text)


def lowercase(text: str) -> str:
    return text.lower()


def expand_abbreviations(text: str) -> str:
    """Thay thế từ viết tắt bằng dạng đầy đủ."""
    words = text.split()
    expanded = []
    for word in words:
        expanded.append(ABBREVIATION_MAP.get(word.lower(), word))
    return " ".join(expanded)


def normalize_price(price_str: str) -> Optional[int]:
    """
    Chuyển chuỗi giá '1.611.000đ' → 1611000 (int).
    Trả về None nếu không parse được.
    """
    if not price_str:
        return None
    cleaned = re.sub(r"[^\d]", "", price_str)
    return int(cleaned) if cleaned else None


def normalize_category(category: str) -> dict:
    """
    Parse chuỗi category 'A > B > C' thành dict phân cấp.
    Trả về {'level1': 'A', 'level2': 'B', 'level3': 'C', 'full': 'A > B > C'}
    """
    # Một số category trong data bị lỗi (là tên sản phẩm), xử lý gracefully
    parts = [p.strip() for p in category.split(">")]
    result = {"full": category}
    levels = ["level1", "level2", "level3"]
    for i, level in enumerate(levels):
        result[level] = parts[i] if i < len(parts) else ""
    # Nếu category không theo format chuẩn → đưa vào level1
    if len(parts) == 1:
        result["level1"] = category
    return result


# ---------------------------------------------------------------------------
# Pipeline làm sạch chính
# ---------------------------------------------------------------------------

def clean_for_search(text: str, remove_stopwords: bool = False) -> str:
    """
    Pipeline chuẩn hóa text để index và tìm kiếm:
      1. Normalize unicode
      2. Lowercase
      3. Expand abbreviations
      4. Remove special characters
      5. (Optional) Remove stopwords
      6. Normalize whitespace
    """
    if not text:
        return ""
    text = normalize_unicode(text)
    text = lowercase(text)
    text = expand_abbreviations(text)
    text = remove_special_characters(text)
    if remove_stopwords:
        words = text.split()
        words = [w for w in words if w not in STOPWORDS]
        text = " ".join(words)
    text = normalize_whitespace(text)
    return text


def clean_for_display(text: str) -> str:
    """
    Làm sạch text để hiển thị (giữ nguyên case, giữ dấu câu cơ bản).
    Chỉ loại bỏ ký tự thừa và chuẩn hóa khoảng trắng.
    """
    if not text:
        return ""
    text = normalize_unicode(text)
    text = normalize_whitespace(text)
    return text


# ---------------------------------------------------------------------------
# Test nhanh
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    samples = [
        "Codeage  Liposomal  Magnesium   Glycinate\nhỗ trợ bổ sung magie 240mg cho xương & cơ bắp!!!",
        "TPCN bổ sung VTM C 1000IU từ USA - hỗ trợ tăng đề kháng",
        "Giá: 1.611.000đ/lọ",
    ]
    print("=== clean_for_search ===")
    for s in samples:
        print(f"IN : {s!r}")
        print(f"OUT: {clean_for_search(s)!r}")
        print()

    print("=== normalize_price ===")
    for p in ["1.611.000đ", "135.000đ", "N/A", ""]:
        print(f"{p!r} → {normalize_price(p)}")

    print()
    print("=== normalize_category ===")
    cats = [
        "Thực phẩm chức năng > Vitamin Tổng Hợp Và Khoáng Chất > Vitamin D",
        "Thực phẩm chức năng > Hỗ trợ tiêu hóa",
        "Thực phẩm chức năng",
    ]
    for c in cats:
        print(normalize_category(c))