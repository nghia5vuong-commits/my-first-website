from flask import Flask, request, jsonify
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

app = Flask(__name__)

# Hàm so sánh 2 bức ảnh
def calculate_similarity(img1_bytes, img2_bytes):
    # 1. Đọc dữ liệu ảnh từ byte
    npimg1 = np.frombuffer(img1_bytes, np.uint8)
    npimg2 = np.frombuffer(img2_bytes, np.uint8)
    
    img1 = cv2.imdecode(npimg1, cv2.IMREAD_GRAYSCALE)
    img2 = cv2.imdecode(npimg2, cv2.IMREAD_GRAYSCALE)

    # 2. Đưa 2 ảnh về cùng một kích thước (ví dụ 256x256) để so sánh
    img1 = cv2.resize(img1, (256, 256))
    img2 = cv2.resize(img2, (256, 256))

    # 3. Tính điểm giống nhau (SSIM: điểm từ -1 đến 1, 1 là giống hệt nhau)
    score, _ = ssim(img1, img2, full=True)
    return score

# Tạo một "cửa" (API endpoint) để Google Apps Script gọi tới
@app.route('/compare', methods=['POST'])
def compare_api():
    try:
        # Lấy 2 file ảnh từ request
        file1 = request.files.get('image1')
        file2 = request.files.get('image2')

        if not file1 or not file2:
            return jsonify({"error": "Vui lòng gửi đủ 2 ảnh"}), 400

        # Tính toán
        score = calculate_similarity(file1.read(), file2.read())
        
        # Đổi điểm từ thang 1 sang thang 100%
        similarity_percent = round(score * 100, 2)

        # Trả kết quả về cho Google Apps Script
        return jsonify({
            "status": "success",
            "similarity_percent": similarity_percent
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Lệnh chạy server
if __name__ == '__main__':
    # Lấy port do Render cấp, nếu không có thì mặc định là 5000 (để bạn vẫn chạy được trên máy tính)
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)