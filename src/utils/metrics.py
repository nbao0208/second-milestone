import pandas as pd
import numpy as np
import json
import os

def generate_partition_reports(model, scaler, data_path, val_ids, test_ids, root_dir="processed"):
    """
    Thực hiện đánh giá và sinh file pred.json cho toàn bộ dataset theo từng partition.
    
    Args:
        model: Mô hình đã train (SGDClassifier/LogisticRegression).
        scaler: Scaler đã fit.
        data_path: Đường dẫn file data.csv.
        val_ids (list): Danh sách bib_id thuộc tập Validation.
        test_ids (list): Danh sách bib_id thuộc tập Test.
        root_dir (str): Thư mục gốc chứa các folder bài báo
    """
    print(f"--- BẮT ĐẦU QUÁ TRÌNH ĐÁNH GIÁ VÀ XUẤT FILE ---")
    
    # 1. Đọc dữ liệu tổng
    df = pd.read_csv(data_path)
    all_ids = df['bib_id'].unique()
    
    exclude_ids = set(val_ids) | set(test_ids)
    train_ids = [pid for pid in all_ids if pid not in exclude_ids]
    
    feature_cols = [c for c in df.columns if c not in ['bib_id', 'candidate_arxiv_id', 'label']]
    
    partitions = [
        ("test", test_ids),
        ("validation", val_ids),
        ("train", train_ids)
    ]
    
    # 2. Loop qua từng Partition
    for part_name, part_ids in partitions:
        if not part_ids:
            continue
            
        print(f"\n>>> Đang xử lý Partition: {part_name.upper()} (Số lượng ID: {len(part_ids)})")
        
        # Lọc dữ liệu thuộc partition này
        part_df = df[df['bib_id'].isin(part_ids)].copy()
        
        # Tạo cột 'publication_name' để group
        # Format bib_id: "2304-04620-bib-1" -> publication_name: "2304-04620"
        # Logic: Lấy chuỗi trước ký tự "-bib-" đầu tiên
        part_df['pub_name'] = part_df['bib_id'].apply(lambda x: x.split('-bib')[0] if '-bib' in x else x.split('-')[0])
        
        # Group theo từng Publication
        pub_groups = part_df.groupby('pub_name')
        
        for pub_name, pub_data in pub_groups:
            output_json = {
                "partition": part_name,
                "groundtruth": {},
                "prediction": {}
            }
            
            pub_mrr_sum = 0
            pub_queries = 0
            bib_groups = pub_data.groupby('bib_id')
            
            for bib_id, group in bib_groups:
                pub_queries += 1
                
                # --- PREDICTION ---
                X = group[feature_cols].values
                X_scaled = scaler.transform(X)
                
                # Tính xác suất matching (class 1)
                probs = model.predict_proba(X_scaled)[:, 1]
                temp = group.copy()
                temp['score'] = probs
                
                # Xếp hạng candidate giảm dần theo score
                ranked = temp.sort_values(by='score', ascending=False)
                sorted_candidates = ranked['candidate_arxiv_id'].tolist()
                
                # --- GROUND TRUTH & MRR ---
                # Tìm dòng có label = 1
                match_row = group[group['label'] == 1]
                
                if not match_row.empty:
                    true_id = match_row.iloc[0]['candidate_arxiv_id']
                    output_json["groundtruth"][bib_id] = true_id
                    
                    # Tính MRR cho bib_id này (chỉ xét Top 5)
                    rank = 0
                    if true_id in sorted_candidates:
                        actual_rank = sorted_candidates.index(true_id) + 1
                        if actual_rank <= 5:
                            rank = 1 / actual_rank
                    
                    pub_mrr_sum += rank
                
                output_json["prediction"][bib_id] = sorted_candidates
            
            # Tính MRR trung bình của bài báo này
            avg_mrr = pub_mrr_sum / pub_queries if pub_queries > 0 else 0
            print(f"   - Publication: {pub_name:<15} | MRR: {avg_mrr:.4f} | Saved pred.json")
            
            # 3. Lưu file vào thư mục tương ứng
            save_dir = os.path.join(root_dir, pub_name)
            if not os.path.exists(save_dir):
                os.makedirs(save_dir, exist_ok=True)
                
            save_path = os.path.join(save_dir, "pred.json")
            
            with open(save_path, "w", encoding='utf-8') as f:
                json.dump(output_json, f, indent=2)

    print("\nHOÀN TẤT TOÀN BỘ QUÁ TRÌNH.")
