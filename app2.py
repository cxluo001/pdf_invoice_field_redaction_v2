import streamlit as st
import io
from PIL import Image
import fitz  # PyMuPDF
import os
from typing import List, Tuple
import zipfile
from io import BytesIO

# Patterns to redact from PDF
REDACTION_PATTERNS = [
    "WISE (Shanghai Wise Supply Chain Managements Co., Ltd)",
    "Att: Jack Wang",
    "419 Gongyue Road",
    "Baoshan Ditrict",
    "Shanghai, China",
    "GST # 101750818RT0001",
    "Account NO#01661-001-1062879",
    "Swift address = BOFMCAM2",
    "Bank of Montreal",
    "1299 Greene Avenue",
    "Westmount, Quebec H3Z 2A6",
    "If you have any questions concerning this invoice please call: 514-676-1113"
]

def redact_pdf(input_pdf_bytes):
    """Find and redact text using precise white boxes."""
    doc = fitz.open(stream=input_pdf_bytes, filetype="pdf")
    
    for page in doc:
        for pattern in REDACTION_PATTERNS:
            text_instances = page.search_for(pattern)
            for rect in text_instances:
                annot = page.add_redact_annot(rect)
                annot.set_colors(stroke=(1, 1, 1), fill=(1, 1, 1))
                annot.update()
        page.apply_redactions()
    
    output = io.BytesIO()
    doc.save(output)
    doc.close()
    return output.getvalue()

def pdf_to_image(pdf_bytes):
    """Convert PDF first page to image."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc.load_page(0)
    pix = page.get_pixmap()
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    doc.close()
    return img

def get_clean_filename(filename):
    """Remove the .pdf extension if present"""
    if filename.lower().endswith('.pdf'):
        return filename[:-4]
    return filename

def process_single_pdf(uploaded_file):
    """Process and display a single PDF file."""
    pdf_bytes = uploaded_file.read()
    original_filename = get_clean_filename(uploaded_file.name)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("原始发票")
        try:
            img = pdf_to_image(pdf_bytes)
            st.image(img, use_column_width=True)
        except Exception as e:
            st.warning(f"无法预览原始PDF: {e}")
    
    with col2:
        st.subheader("涂改后的发票")
        try:
            redacted_pdf = redact_pdf(pdf_bytes)
            img = pdf_to_image(redacted_pdf)
            st.image(img, use_column_width=True)
            
            # Generate download button with original filename
            st.download_button(
                f"下载 {uploaded_file.name}",
                redacted_pdf,
                file_name=f"{original_filename}_redacted.pdf",
                mime="application/pdf",
                key=f"dl_{uploaded_file.name}"
            )
            return True
        except Exception as e:
            st.error(f"处理失败 {uploaded_file.name}: {e}")
            return False

def process_multiple_pdfs(uploaded_files):
    """Process multiple PDF files and provide a zip download option."""
    success_count = 0
    zip_buffer = BytesIO()
    
    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
        for uploaded_file in uploaded_files:
            try:
                pdf_bytes = uploaded_file.read()
                redacted_pdf = redact_pdf(pdf_bytes)
                original_filename = get_clean_filename(uploaded_file.name)
                zip_file.writestr(f"{original_filename}_redacted.pdf", redacted_pdf)
                success_count += 1
            except Exception as e:
                st.warning(f"处理失败 {uploaded_file.name}: {e}")
    
    if success_count > 0:
        st.success(f"成功处理 {success_count}/{len(uploaded_files)} 个文件")
        
        # Offer zip download
        zip_buffer.seek(0)
        st.download_button(
            "下载全部涂改后的PDF (ZIP)",
            zip_buffer.getvalue(),
            file_name="redacted_invoices.zip",
            mime="application/zip"
        )
    else:
        st.error("没有文件被成功处理")

def main():
    st.set_page_config(page_title="❤️ 罗爸爸的爱之 - 发票涂改 ❤️", layout="centered")
    st.title("❤️ 罗爸爸的爱之 - 发票涂改 ❤️")
    
    # File uploader with multiple option
    uploaded_files = st.file_uploader(
        "上传PDF发票 (可多选)", 
        type=["pdf"],
        accept_multiple_files=True
    )
    
    if not uploaded_files:
        return
    
    if len(uploaded_files) == 1:
        # Single file mode - show previews
        process_single_pdf(uploaded_files[0])
    else:
        # Batch mode - process all files
        if st.button("批量涂改"):
            with st.spinner(f"正在处理 {len(uploaded_files)} 个文件..."):
                process_multiple_pdfs(uploaded_files)

if __name__ == "__main__":
    main()