import os
import shutil

def export_data_exclude_files(src_dir, dst_dir, excluded_files):
    """
    Copy thư mục từ src_dir sang dst_dir, loại bỏ các file trong excluded_files.
    """
    # 1. Kiểm tra thư mục nguồn
    if not os.path.exists(src_dir):
        print(f"Lỗi: Không tìm thấy thư mục nguồn '{src_dir}'")
        return

    # 2. Kiểm tra thư mục đích (Nếu tồn tại thì hỏi trước khi xóa để tạo mới)
    if os.path.exists(dst_dir):
        print(f"Thư mục '{dst_dir}' đã tồn tại.")
        # Xóa luôn để đảm bảo dữ liệu mới nhất (hoặc bạn có thể comment dòng dưới nếu muốn giữ lại)
        shutil.rmtree(dst_dir)
        print(f"   Đã xóa thư mục cũ '{dst_dir}' để chuẩn bị ghi mới.")

    try:
        # 3. Thực hiện Copy toàn bộ cây thư mục với bộ lọc ignore
        # shutil.ignore_patterns giúp tạo ra danh sách các file cần bỏ qua
        shutil.copytree(
            src_dir, 
            dst_dir, 
            ignore=shutil.ignore_patterns(*excluded_files)
        )
        
        print(f"Đã copy thành công từ '{src_dir}' sang '{dst_dir}'")
        print(f"Các file đã bị loại bỏ: {excluded_files}")
                
    except Exception as e:
        print(f"Có lỗi xảy ra: {e}")
