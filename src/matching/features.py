import pandas as pd
import csv
import difflib

# --- CÁC HÀM TÍNH TOÁN ĐỘ TƯƠNG ĐỒNG (FEATURES) ---

def get_levenshtein_sim(s1, s2):
    """Tính độ tương đồng chuỗi dựa trên Levenshtein Ratio (0.0 -> 1.0)"""
    if not s1 or not s2:
        return 0.0
    return difflib.SequenceMatcher(None, s1, s2).ratio()

def get_jaccard_sim(s1, s2):
    """
    Tính độ tương đồng Jaccard dựa trên tập hợp từ (tokens).
    Phù hợp để so sánh khi trật tự từ bị đảo lộn.
    """
    if not s1 or not s2:
        return 0.0
    set1 = set(s1.split())
    set2 = set(s2.split())
    
    if not set1 and not set2:
        return 0.0
        
    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    return intersection / union

def get_token_overlap_count(s1, s2):
    """Đếm số lượng từ trùng nhau"""
    if not s1 or not s2:
        return 0
    set1 = set(s1.split())
    set2 = set(s2.split())
    return len(set1.intersection(set2))


def extract_features_and_save_csv(clean_datas, ground_truth_labels, output_csv="training_data.csv"):
    """
    Tạo dataset cho mô hình Logistic Regression.
    
    Args:
        clean_datas (list): Danh sách dữ liệu đã làm sạch từ bước 2.2.1
        ground_truth_labels (dict): Nhãn đúng {bib_id: arxiv_id} từ bước 2.2.2
        output_csv (str): Tên file xuất ra.
    """
    
    # Định nghĩa tên các cột cho file CSV
    # Cấu trúc: [ID nhận diện, Các Features, Label]
    headers = [
        "bib_id", "candidate_arxiv_id",     # ID để truy vết
        "title_levenshtein",                # Feature 1: Sim title kiểu chuỗi
        "title_jaccard",                    # Feature 2: Sim title kiểu từ
        "author_levenshtein",               # Feature 3: Sim author kiểu chuỗi
        "author_jaccard",                   # Feature 4: Sim author kiểu từ
        "common_words_title",               # Feature 5: Số từ trùng trong title
        "label"                             # Target: 1 (Match) hoặc 0 (No-match)
    ]
    
    with open(output_csv, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers) # Ghi header
        
        count_pairs = 0
        count_positives = 0
        
        # 1. Duyệt qua từng bài báo (từng folder)
        for data_batch in clean_datas:
            bibs = data_batch.get("cleaned_bibs", {})
            refs = data_batch.get("cleaned_refs", {})
            
            # 2. Duyệt qua từng Bib Item (Reference trích xuất từ Latex)
            for bib_id, bib_val in bibs.items():
                bib_title = bib_val.get("clean_title", "")
                bib_author = bib_val.get("clean_authors", "")
                
                # Lấy nhãn đúng của bib_id này
                true_match_id = ground_truth_labels.get(bib_id)
                
                # 3. Ghép cặp Bib Item này với TẤT CẢ Candidate Ref trong list
                for ref_id, ref_val in refs.items():
                    ref_title = ref_val.get("clean_title", "")
                    ref_author = ref_val.get("clean_authors", "")
                    
                    # --- TÍNH TOÁN FEATURES ---
                    # Title features
                    f_title_lev = get_levenshtein_sim(bib_title, ref_title)
                    f_title_jac = get_jaccard_sim(bib_title, ref_title)
                    f_common_w  = get_token_overlap_count(bib_title, ref_title)
                    
                    # Author features
                    f_auth_lev = get_levenshtein_sim(bib_author, ref_author)
                    f_auth_jac = get_jaccard_sim(bib_author, ref_author)
                    
                    # --- XÁC ĐỊNH LABEL ---
                    # Nếu ref_id hiện tại chính là true_match_id thì label = 1
                    label = 1 if (true_match_id == ref_id) else 0
                    
                    if label == 1:
                        count_positives += 1
                    
                    # --- GHI VÀO CSV ---
                    row = [
                        bib_id, ref_id,
                        f_title_lev, f_title_jac,
                        f_auth_lev, f_auth_jac,
                        f_common_w,
                        label
                    ]
                    writer.writerow(row)
                    count_pairs += 1

    print(f"Đã trích xuất xong!")
    print(f"   - File lưu tại: {output_csv}")
    print(f"   - Tổng số dòng (samples): {count_pairs}")
    print(f"   - Số lượng Positive samples (Label=1): {count_positives}")
    print(f"   - Số lượng Negative samples (Label=0): {count_pairs - count_positives}")
