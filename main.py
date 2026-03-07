from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import Response, JSONResponse
import fitz  # PyMuPDF
import io
from PIL import Image  # Thư viện xử lý ảnh
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

app = FastAPI(
    title="Hệ thống API Đa Năng",
    description="API gộp: So sánh độ giống nhau của ảnh và Chèn chữ ký vào PDF"
)

# =======================================================
# 1. API SO SÁNH ẢNH 
# Đường dẫn: /api/compare-images
# =======================================================

def calculate_similarity(img1_bytes, img2_bytes):
    npimg1 = np.frombuffer(img1_bytes, np.uint8)
    npimg2 = np.frombuffer(img2_bytes, np.uint8)
    
    img1 = cv2.imdecode(npimg1, cv2.IMREAD_GRAYSCALE)
    img2 = cv2.imdecode(npimg2, cv2.IMREAD_GRAYSCALE)

    if img1 is None or img2 is None:
        raise ValueError("Không thể đọc được file ảnh.")

    img1 = cv2.resize(img1, (256, 256))
    img2 = cv2.resize(img2, (256, 256))

    score, _ = ssim(img1, img2, full=True)
    return score

@app.post("/api/compare-images", summary="So sánh 2 bức ảnh")
async def compare_api(
    image1: UploadFile = File(..., description="File ảnh thứ nhất"),
    image2: UploadFile = File(..., description="File ảnh thứ hai")
):
    try:
        img1_bytes = await image1.read()
        img2_bytes = await image2.read()

        score = calculate_similarity(img1_bytes, img2_bytes)
        similarity_percent = round(score * 100, 2)

        return {
            "status": "success",
            "similarity_percent": similarity_percent
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# =======================================================
# 2. API CHÈN CHỮ KÝ VÀO PDF (Đã gỡ bỏ code trùng lặp)
# Đường dẫn: /api/sign-pdf
# =======================================================

@app.post("/api/sign-pdf", summary="Chèn chữ ký vào PDF")
async def sign_pdf(
    pdf_file: UploadFile = File(..., description="File PDF cần ký"),
    signature_file: UploadFile = File(..., description="File ảnh chữ ký (.png)"),
    x0: float = Form(350, description="Tọa độ X (Góc trái)"),
    y0: float = Form(650, description="Tọa độ Y (Góc trên)"),
    desired_width: float = Form(150, description="Chiều rộng mong muốn của chữ ký (Point)"),
    page_num: int = Form(-1, description="Trang cần ký (-1 là trang cuối)"),
    sign_all_pages: bool = Form(False, description="Chọn True để ký TẤT CẢ các trang (sẽ bỏ qua page_num)")
):
    try:
        pdf_bytes = await pdf_file.read()
        sig_bytes = await signature_file.read()

        # XỬ LÝ KÍCH THƯỚC ẢNH
        img = Image.open(io.BytesIO(sig_bytes))
        orig_w, orig_h = img.size

        if orig_w > 1000:
            img.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
            img_byte_arr = io.BytesIO()
            img.save(img_byte_arr, format='PNG')
            sig_bytes = img_byte_arr.getvalue() 
            orig_w, orig_h = img.size 

        ratio = orig_h / orig_w
        calculated_height = desired_width * ratio

        x1 = x0 + desired_width
        y1 = y0 + calculated_height

        # MỞ VÀ GẮN VÀO PDF
        doc = fitz.open("pdf", pdf_bytes)
        rect = fitz.Rect(x0, y0, x1, y1)

        # LOGIC KÝ NHIỀU TRANG
        if sign_all_pages:
            for page in doc:
                page.insert_image(rect, stream=sig_bytes)
        else:
            target_page = doc[-1] if page_num == -1 else doc[page_num]
            target_page.insert_image(rect, stream=sig_bytes)

        output_buffer = io.BytesIO()
        doc.save(output_buffer)
        doc.close()

        return Response(
            content=output_buffer.getvalue(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="signed_{pdf_file.filename}"'}
        )

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Đã xảy ra lỗi: {str(e)}"})