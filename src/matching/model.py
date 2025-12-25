import pandas as pd
import numpy as np
from sklearn.linear_model import SGDClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import log_loss, accuracy_score
import matplotlib.pyplot as plt

def prepare_data(data_path, val_ids, test_ids):
    """
    Đọc dữ liệu và chia tập dựa trên danh sách bib_id
    """
    df = pd.read_csv(data_path)
    
    # 1. Xác định các cột Feature (loại bỏ các cột định danh và label)
    feature_cols = [c for c in df.columns if c not in ['bib_id', 'candidate_arxiv_id', 'label']]
    target_col = 'label'
    
    print(f"Features sử dụng: {feature_cols}")

    # 2. Chia dữ liệu
    # Tập Val: Các dòng có bib_id nằm trong danh sách val_ids
    val_df = df[df['bib_id'].isin(val_ids)].copy()
    
    # Tập Test: Các dòng có bib_id nằm trong danh sách test_ids
    test_df = df[df['bib_id'].isin(test_ids)].copy()
    
    # Tập Train: Các dòng CÒN LẠI (không nằm trong cả Val và Test)
    exclude_ids = set(val_ids) | set(test_ids)
    train_df = df[~df['bib_id'].isin(exclude_ids)].copy()

    print(f"--- Thống kê dữ liệu ---")
    print(f"Train samples: {len(train_df)}")
    print(f"Val samples  : {len(val_df)}")
    print(f"Test samples : {len(test_df)}")

    # 3. Trích xuất X và y
    X_train = train_df[feature_cols].values
    y_train = train_df[target_col].values
    
    X_val = val_df[feature_cols].values
    y_val = val_df[target_col].values
    
    X_test = test_df[feature_cols].values
    y_test = test_df[target_col].values

    # 4. Chuẩn hóa dữ liệu (Scaling)
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_val = scaler.transform(X_val)
    X_test = scaler.transform(X_test)

    return (X_train, y_train), (X_val, y_val), (X_test, y_test), feature_cols, scaler

def train_logistic_regression(X_train, y_train, X_val, y_val, scaler, epochs=50, learning_rate=0.01):
    """
    Huấn luyện Logistic Regression sử dụng SGDClassifier với huấn luyện thủ công.
    """
        
    # 1. Khởi tạo mô hình SGDClassifier với loss='log' (tương đương Logistic Regression)
    model = SGDClassifier(loss='log_loss', 
                          learning_rate='constant', eta0=learning_rate, 
                          max_iter=1, tol=None, warm_start=True, random_state=42)
    
    train_losses = []
    val_losses = []

    print("\n--- Bắt đầu huấn luyện ---")
    print(f"{'Epoch':<10} | {'Train Loss':<15} | {'Val Loss':<15} | {'Val Acc':<10}")
    print("-" * 60)

    # 2. Vòng lặp huấn luyện thủ công
    classes = np.unique(y_train) # [0, 1]
    
    for epoch in range(1, epochs + 1):
        # Huấn luyện 1 epoch
        model.partial_fit(X_train, y_train, classes=classes)
        
        # Dự đoán xác suất để tính Log Loss
        y_train_prob = model.predict_proba(X_train)
        y_val_prob = model.predict_proba(X_val)
        
        # Tính Loss (Cross-Entropy Loss)
        t_loss = log_loss(y_train, y_train_prob)
        v_loss = log_loss(y_val, y_val_prob)
        
        # Tính Accuracy trên tập Val
        val_acc = model.score(X_val, y_val)
        
        train_losses.append(t_loss)
        val_losses.append(v_loss)
        
        print(f"{epoch:<10} | {t_loss:<15.4f} | {v_loss:<15.4f} | {val_acc:<10.2%}")

    # 3. Vẽ biểu đồ Loss
    plt.figure(figsize=(10, 5))
    plt.plot(train_losses, label='Train Loss')
    plt.plot(val_losses, label='Validation Loss')
    plt.xlabel('Epochs')
    plt.ylabel('Log Loss')
    plt.title('Training Process')
    plt.legend()
    plt.grid(True)
    plt.savefig('training_loss.png')
    print("\n Đã lưu biểu đồ loss tại 'training_loss.png'")
    
    return model, scaler
