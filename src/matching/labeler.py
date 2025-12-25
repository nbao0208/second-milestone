import json
from difflib import SequenceMatcher
MANUALLY_LABELED = []

def calculate_similarity(text1, text2):
    """
    Tính độ tương đồng giữa 2 chuỗi văn bản sử dụng thuật toán Ratcliff/Obershelp.
    Trả về giá trị từ 0.0 đến 1.0.
    """
    if not text1 or not text2:
        return 0.0
    return SequenceMatcher(None, text1, text2).ratio()

def auto_generate_labels(clean_datas, threshold=0.85):
    """
    Tạo nhãn tự động dựa trên heuristic (so khớp chuỗi).
    
    Args:
        clean_datas (list): Danh sách các dictionary chứa dữ liệu đã làm sạch.
                            Mỗi phần tử có dạng: {"cleaned_bibs": {}, "cleaned_refs": {}}
        threshold (float): Ngưỡng tương đồng để chấp nhận một cặp là đúng (mặc định 0.85).
        
    Returns:
        dict: Dictionary chứa các nhãn đã gán.
              Format: { "bib_item_id": "arxiv_id", ... }
    """
    ground_truth_labels = {}
    
    total_processed = 0
    total_matched = 0

    # Duyệt qua từng bộ dữ liệu (tương ứng với từng bài báo)
    for data_batch in clean_datas:
        bibs = data_batch.get("cleaned_bibs", {})
        refs = data_batch.get("cleaned_refs", {})
        
        # Duyệt qua từng Bib Item trích xuất được từ LaTeX
        for bib_id, bib_content in bibs.items():
            if bib_id in MANUALLY_LABELED:
                # Bỏ qua các bib_id đã được gán nhãn thủ công
                continue
            bib_title = bib_content.get("clean_title", "")
            
            best_match_id = None
            best_score = -1.0
            
            # So sánh Bib Item này với TẤT CẢ Arxiv Reference trong danh sách
            for ref_id, ref_content in refs.items():
                ref_title = ref_content.get("clean_title", "")
                
                # Tính điểm tương đồng dựa trên Title
                score = calculate_similarity(bib_title, ref_title)
                
                # Cập nhật nếu tìm thấy điểm cao hơn
                if score > best_score:
                    best_score = score
                    best_match_id = ref_id
            
            # Kiểm tra ngưỡng (Threshold)
            # Nếu điểm cao nhất > threshold => Coi như là một match (Label)
            if best_score >= threshold and best_match_id is not None:
                ground_truth_labels[bib_id] = best_match_id
                total_matched += 1
            
            total_processed += 1

    print(f"--- THỐNG KÊ LABELING ---")
    print(f"Tổng số Bib Items đã duyệt: {total_processed}")
    print(f"Tổng số nhãn tạo được (Match > {threshold}): {total_matched}")
    print(f"Tỷ lệ phủ (Coverage): {total_matched/total_processed*100:.2f}%")
    
    return ground_truth_labels
