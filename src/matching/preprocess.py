import json
import re
import string
import nltk
from nltk.corpus import stopwords

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

STOP_WORDS = set(stopwords.words('english'))

def clean_text(text):
    """
    Hàm thực hiện tiền xử lý văn bản theo yêu cầu mục 2.2.1:
    - Chuyển về chữ thường (Lowercasing).
    - Loại bỏ dấu câu (Punctuation removal).
    - Loại bỏ từ dừng (Stop-word removal).
    - Chuẩn hóa khoảng trắng.
    """
    if not isinstance(text, str):
        return ""
    
    # 1. Chuyển về chữ thường
    text = text.lower()
    
    # 2. Loại bỏ các ký tự đặc biệt/dấu câu (giữ lại chữ cái và số)
    text = re.sub(f'[{re.escape(string.punctuation)}]', ' ', text)
    
    # 3. Tách từ (Tokenization đơn giản bằng khoảng trắng)
    tokens = text.split()
    
    # 4. Loại bỏ stop words và các token quá ngắn (tùy chọn)
    cleaned_tokens = [t for t in tokens if t not in STOP_WORDS]
    
    # 5. Ghép lại thành chuỗi
    return " ".join(cleaned_tokens)

def normalize_authors(authors_list):
    """
    Hàm xử lý danh sách tác giả từ references.json để chuyển thành chuỗi chuẩn hóa.
    """
    if not authors_list:
        return ""
    # Nối các tên tác giả lại thành một chuỗi duy nhất để dễ so sánh
    full_author_str = " ".join(authors_list)
    return clean_text(full_author_str)

def load_and_clean_data(bib_ref_path, refs_path):
    """
    Đọc file bib_reference.json và references.json, thực hiện làm sạch dữ liệu.
    
    Args:
        bib_ref_path (str): Đường dẫn đến file bib_reference.json
        refs_path (str): Đường dẫn đến file references.json
        
    Returns:
        dict: Dictionary chứa dữ liệu đã làm sạch gồm 2 key chính:
              'cleaned_bibs' và 'cleaned_refs'
    """
    try:
        # 1. Đọc dữ liệu từ file
        with open(bib_ref_path, 'r', encoding='utf-8') as f:
            bib_data = json.load(f)
            
        with open(refs_path, 'r', encoding='utf-8') as f:
            ref_data = json.load(f)
    except Exception as e:
        print(f"Error reading files: {e}")
        return None
        
    cleaned_data = {
        "cleaned_bibs": {},
        "cleaned_refs": {}
    }
    
    # 2. Xử lý bib_reference.json
    for bib_id, content in bib_data.items():
        raw_title = content.get('title', '')
        raw_author = content.get('author', '')
        
        if isinstance(raw_author, list):
            raw_author = " ".join(raw_author)
            
        cleaned_data["cleaned_bibs"][bib_id] = {
            "clean_title": clean_text(raw_title),
            "clean_authors": clean_text(raw_author),
            "original_data": content 
        }

    # 3. Xử lý references.json
    for arxiv_id, content in ref_data.items():
        raw_title = content.get('title', '')
        authors_list = content.get('authors', [])
        
        cleaned_data["cleaned_refs"][arxiv_id] = {
            "clean_title": clean_text(raw_title),
            "clean_authors": normalize_authors(authors_list),
            "original_data": content
        }
        
    return cleaned_data
