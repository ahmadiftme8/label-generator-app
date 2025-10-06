import streamlit as st
import pandas as pd
import os
from io import BytesIO
from datetime import datetime
from merged_generator import process_excel, SmallLabelGenerator, LargeLabelGenerator

# Session state for metrics (initialize if not set)  # NEW: This tracks values across re-runs
if 'files_uploaded' not in st.session_state:
    st.session_state.files_uploaded = 0
if 'labels_generated' not in st.session_state:
    st.session_state.labels_generated = 0
if 'downloads' not in st.session_state:
    st.session_state.downloads = 0
if 'data_processed' not in st.session_state:
    st.session_state.data_processed = "0 KB"

# Page config: Title, wide layout, expanded sidebar
st.set_page_config(page_title="Label Studio Pro", layout="wide", initial_sidebar_state="expanded")

# Custom CSS: Purple theme, rounded elements (mimics screenshot)
st.markdown("""
<style>
    .main-header { font-size: 2rem; color: #6b46c1; text-align: center; }
    .upload-area { border: 2px dashed #6b46c1; border-radius: 10px; padding: 40px; text-align: center; background: #f7f5ff; margin: 20px 0; }
    .metric-container { background: #f0f2f6; border-radius: 5px; padding: 10px; }
    .feature-box { border: 1px solid #e2e8f0; border-radius: 8px; padding: 15px; margin: 10px 0; text-align: center; background: white; }
    .stButton > button { background: #6b46c1; color: white; border-radius: 5px; border: none; }
    .stFileUploader { border: 2px dashed #6b46c1; border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">🏷️ Label Studio Pro<br><small>Professional Shelf Label Generator</small></h1>', unsafe_allow_html=True)

# Metrics: Always render based on session_state  # UPDATED: No [1] indexing
col1, col2, col3, col4 = st.columns(4)
col1.metric("Files Uploaded", st.session_state.files_uploaded)
col2.metric("Labels Generated", st.session_state.labels_generated)
col3.metric("Downloads", st.session_state.downloads)
col4.metric("Data Processed", st.session_state.data_processed)

# Main row: Left (Upload + Controls), Right (Features)
col_left, col_right = st.columns([3, 1])

with col_left:
    st.markdown("### Upload Your Product Data")
    st.markdown("*Transform your Excel files into professional shelf labels with our advanced AI-powered generator*")
    
    # Drag/Drop Upload (10MB limit)
    uploaded_file = st.file_uploader(
        "Drag and drop your files here or click to browse",
        type=['xlsx', 'xls'],
        help="Supports XLS, XLSX files up to 10MB each"
    )
    
    if uploaded_file is not None and uploaded_file.size <= 10 * 1024 * 1024:  # 10MB check
        # Update session state  # UPDATED: Set state vars here
        file_size_kb = uploaded_file.size / 1024
        st.session_state.files_uploaded = 1
        st.session_state.data_processed = f"{file_size_kb:.0f} KB"
        
        # Preview table (first 5 rows)
        try:
            df_preview = pd.read_excel(uploaded_file)
            st.subheader("📊 Data Preview (First 5 Rows)")
            st.dataframe(df_preview.head(), use_container_width=True)
        except Exception as e:
            st.error(f"Preview error: {e}. Check file format.")
        
        # Controls Row: Size Dropdown + Conversion Checkbox
        col_ctrl1, col_ctrl2 = st.columns(2)
        with col_ctrl1:
            size_map = {
                "مهروماه (Small)": SmallLabelGenerator,
                "همه شعبه (Large)": LargeLabelGenerator
            }
            selected_size = st.selectbox("Label Size", list(size_map.keys()), index=0)
            generator_class = size_map[selected_size]
        with col_ctrl2:
            convert_to_toman = st.checkbox("Convert prices from Rials to Tomans (÷10, add تومان)")
        
        # Buttons Row
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            upload_btn = st.button("☁️ Upload Data", use_container_width=True)
            if upload_btn:
                st.success("✅ File uploaded successfully!")
        with col_btn2:
            preview_btn = st.button("👁️ Preview & Edit", use_container_width=True)
            if preview_btn:
                st.info("📝 Preview shown above. Edit in Excel and re-upload if needed.")
        with col_btn3:
            generate_btn = st.button("✏️ Generate Labels", use_container_width=True, type="primary")
            if generate_btn:
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                try:
                    # Prepare bytes for backend
                    uploaded_file.seek(0)
                    excel_bytes = BytesIO(uploaded_file.read())
                    
                    status_text.text("🔄 Processing Excel data...")
                    progress_bar.progress(30)
                    
                    status_text.text("🖼️ Generating labels...")
                    zip_path, success_count, fail_count, total_rows = process_excel(
                        excel_bytes, convert_to_toman=convert_to_toman, generator_class=generator_class
                    )
                    progress_bar.progress(100)
                    
                    # Update session state  # UPDATED: Set state vars here
                    st.session_state.labels_generated = success_count
                    st.session_state.downloads = 1
                    
                    st.success(f"🎉 Complete! Generated {success_count} labels ({fail_count} failed out of {total_rows}).")
                    
                    # Download ZIP
                    with open(zip_path, "rb") as f:
                        btn = st.download_button(
                            label="📥 Download Labels ZIP",
                            data=f.read(),
                            file_name=zip_path,
                            mime="application/zip",
                            use_container_width=True
                        )
                    if btn:
                        os.unlink(zip_path)  # Cleanup after download
                        
                except Exception as e:
                    st.error(f"❌ Generation error: {str(e)}")
                    progress_bar.empty()
                    status_text.empty()
    else:
        if uploaded_file is not None:
            st.error("❌ File too large! Max 10MB per file.")
        # Empty state upload box
        st.markdown('<div class="upload-area">Drag & drop Excel here or click to browse<br><small>Supports XLS/XLSX up to 10MB</small></div>', unsafe_allow_html=True)

with col_right:
    st.markdown("### 🚀 Features")
    st.markdown('<div class="feature-box">⚡ Lightning Fast<br><small>Process thousands of labels in seconds</small></div>', unsafe_allow_html=True)
    st.markdown('<div class="feature-box">🛡️ Secure & Private<br><small>Your data never leaves your browser</small></div>', unsafe_allow_html=True)
    st.markdown('<div class="feature-box">📱 Fully Responsive<br><small>Works on all devices</small></div>', unsafe_allow_html=True)

# Sidebar: Format & Tips (yellow/orange boxes like screenshot)
with st.sidebar:
    st.markdown("### 🟡 Required Excel Format")
    st.markdown("""
    - **Column A**: Product Name (نام محصول)
    - **Column B**: Price in Tomans (قیمت به تومان) – Numeric only
    - **Optional Column C**: Barcode
    - **Optional Column D**: Category
    """)
    
    st.markdown("### 🔵 Tips")
    st.markdown("""
    - Remove merged cells before upload
    - Ensure prices are numeric (no text/commas)
    - Limit to 10,000 rows per file
    """)

# Footer
st.markdown("---")
st.markdown("<p style='text-align: center; color: #6b46c1;'><small>Built with ❤️ using Streamlit</small></p>", unsafe_allow_html=True)