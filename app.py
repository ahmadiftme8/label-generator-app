import streamlit as st
import pandas as pd
import os
from io import BytesIO
from datetime import datetime
from merged_generator import process_excel, SmallLabelGenerator, LargeLabelGenerator

# Session state for metrics (initialize if not set)
if 'files_uploaded' not in st.session_state:
    st.session_state.files_uploaded = 0
if 'labels_generated' not in st.session_state:
    st.session_state.labels_generated = 0
if 'downloads' not in st.session_state:
    st.session_state.downloads = 0
if 'data_processed' not in st.session_state:
    st.session_state.data_processed = "0 KB"

# Page config
st.set_page_config(page_title="Label Studio Pro", layout="wide", initial_sidebar_state="collapsed")

# Enhanced Notion/Google-inspired CSS with overrides
st.markdown("""
<style>
    /* Import Inter Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    
    /* Global text color override to dark for high contrast */
    .stApp, .stApp *, .stApp p, .stApp span, .stApp div, .stApp label, .stApp button, .stApp input, .stApp select {
        color: #fffff !important;
    }
    
    /* Clean, Light Background */
    body, html, .stApp {
        background: linear-gradient(135deg, #f8f9ff 0%, #fafbff 100%) !important;
        color: #1f1f23 !important;
    }
    
    /* Centered Container - 1000px for modern feel */
    .main .block-container {
        max-width: 1000px !important;
        padding: 4rem 2rem !important;
        margin: 0 auto !important;
    }
    
    /* Header with subtle shadow */
    .header-section {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(10px);
        border-radius: 12px;
        padding: 2rem;
        margin-bottom: 3rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    
    .header-title {
        font-size: 2.75rem;
        font-weight: 700;
        color: #1f1f23;
        margin-bottom: 0.25rem;
        letter-spacing: -0.02em;
        background: linear-gradient(90deg, #ed7d7d, #e76363);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        
    }
    
    .header-subtitle {
        font-size: 1.1rem;
        color: #6b7280;
        font-weight: 400;
        margin-bottom: 0;
        line-height: 1.5;
            text-align: center;
    }
    
    /* Section Spacing */
    .section-space {
        margin-top: 3.5rem;
        margin-bottom: 1.5rem;
    }
    
    /* Section Headers */
    h3 {
        color: #1f1f23 !important;
        font-weight: 600 !important;
        font-size: 1.5rem !important;
        margin-bottom: 1rem !important;
        letter-spacing: -0.01em;
    }
    
    .subtext {
        color: #6b7280;
        font-size: 0.95rem;
        margin-bottom: 1.75rem;
        line-height: 1.5;
    }
            
    .st-emotion-cache-1k9kca4{
    background: linear-gradient(90deg,  #e76363, #ed7d7d) !important;
    }
            

            .st-bm {
                color: black !important;
            }
            .st-ee{
            background-color: white !important;
            }

            .st-emotion-cache-5djvkm{
            
            }

            
    
    /* Upload Area - Modern dashed with shadow and forced dark text */
    [data-testid="stFileUploader"] {
        background: rgba(255, 255, 255, 0.7) !important;
        backdrop-filter: blur(10px);
        border: 2px dashed #d1d5db !important;
        border-radius: 12px;
        padding: 3rem 2.5rem;
        transition: all 0.3s ease;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        color: #1f1f23 !important;
    }
    
    [data-testid="stFileUploader"]:hover {
        border-color: #4285f4 !important;
        background: rgba(255, 255, 255, 0.9) !important;
        box-shadow: 0 4px 12px rgba(66, 133, 244, 0.15);
    }
    
    [data-testid="stFileUploader"] label {
        font-size: 1rem !important;
        color: #1f1f23 !important;
        font-weight: 500 !important;
        text-align: center;
    }
    
    /* Override uploader button to light theme */
    [data-testid="stFileUploader"] button,
    [data-testid="stFileUploader"] [data-testid="baseButton"] {
        background-color: #f9fafb !important;
        color: #1f1f23 !important;
        border: 1px solid #d1d5db !important;
        border-radius: 6px !important;
    }
    
    [data-testid="stFileUploader"] button:hover {
        background-color: #e5e7eb !important;
    }
    
    /* File name after upload - force dark text */
    [data-testid="stFileUploader"] .st-emotion-cache-1fi65ho,
    [data-testid="stFileUploader"] div[class*="emotion-cache"] {
        color: #1f1f23 !important;
    }
    
    /* Dataframe - Clean with borders */
    .stDataFrame {
        background: rgba(255, 255, 255, 0.9);
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
    }
    
    /* Controls - Selectbox and Checkbox overrides */
    [data-testid="stSelectbox"] > div > div,
    [data-testid="stSelectbox"] label,
    [data-testid="stSelectbox"] div[role="combobox"],
    [data-testid="stSelectbox"] .css-1in9ljl,
    [data-testid="stSelectbox"] .st-emotion-cache-1j90q2q {
        background: rgba(255, 255, 255, 0.9) !important;
        border-radius: 8px !important;
        border: 1px solid #e5e7eb !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
        color: #1f1f23 !important;
    }
    
    [data-testid="stSelectbox"] option,
    [data-testid="stSelectbox"] div[class*="virtual"] {
        color: #1f1f23 !important;
        background: white !important;
    }
    
    [data-testid="stCheckbox"] > div,
    [data-testid="stCheckbox"] label {
        background: rgba(255, 255, 255, 0.9) !important;
        border-radius: 8px !important;
        border: 1px solid #e5e7eb !important;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
        color: #1f1f23 !important;
    }
    
    [data-testid="stCheckbox"] {
        padding: 0.75rem 0;
    }
    
    /* Buttons - Modern Notion/Google Style with overrides */
    [data-testid="baseButton"] > button,
    .stButton > button {
        background: rgba(255, 255, 255, 0.9) !important;
        color: #1f1f23 !important;
        border: 1px solid #e5e7eb !important;
        border-radius: 8px !important;
        padding: 0.75rem 1.5rem !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05) !important;
    }
    
    [data-testid="baseButton"] > button:hover,
    .stButton > button:hover {
        background: #f9fafb !important;
        border-color: #d1d5db !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1) !important;
        transform: translateY(-1px) !important;
    }
    
    /* Primary Button */
    [data-testid="baseButton-primary"] > button,
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #ed7d7d, #e76363) !important;
        color: #ffffff !important;
        border: none !important;
        box-shadow: 0 4px 6px -1px rgba(66, 133, 244, 0.3) !important;
    }
    
    [data-testid="baseButton-primary"] > button:hover,
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #3367d6, #2d7d32) !important;
        box-shadow: 0 6px 12px -2px rgba(66, 133, 244, 0.4) !important;
    }
    
    /* Messages */
    .stSuccess, .stError, .stInfo {
        border-radius: 8px;
        border-left: 4px solid;
        padding: 1rem 1.25rem;
        font-size: 0.95rem;
        background: rgba(255, 255, 255, 0.9);
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        color: #1f1f23 !important;
    }
    
    .stSuccess { border-left-color: #10b981; }
    .stError { border-left-color: #ef4444; }
    .stInfo { border-left-color: #3b82f6; }
    
    /* Progress Bar */
    .stProgress > div > div {
        background: linear-gradient(90deg, #4285f4, #34a853);
        border-radius: 6px;
    }
    
    /* Sidebar - Light and clean */
    section[data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        border-right: 1px solid #e5e7eb;
    }
    
    section[data-testid="stSidebar"] h3 {
        color: #1f1f23 !important;
        font-size: 1.1rem !important;
        font-weight: 600 !important;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    
    section[data-testid="stSidebar"] p, 
    section[data-testid="stSidebar"] li {
        color: #6b7280 !important;
        font-size: 0.9rem !important;
        line-height: 1.6;
    }
    
    /* Footer */
    .footer {
        text-align: center;
        padding: 3rem 0 2rem 0;
        color: #9ca3af;
        font-size: 0.9rem;
        border-top: 1px solid #e5e7eb;
        margin-top: 5rem;
        font-weight: 400;
    }
    
    /* Remove Streamlit Branding */
    #MainMenu, footer, header {
        visibility: hidden;
    }
    
    /* Responsive */
    @media (max-width: 768px) {
        .main .block-container {
            padding: 2rem 1rem !important;
        }
        .header-title {
            font-size: 2.25rem;
        }
        .header-section {
            padding: 1.5rem;
        }
    }
    
    /* Additional overrides for any remaining light text on light bg */
    .st-emotion-cache-efbu8t { color: #1f1f23 !important; }
    .st-emotion-cache-1fi65ho { color: #1f1f23 !important; }
    .st-emotion-cache-1j90q2q { color: #1f1f23 !important; }
    .st-emotion-cache-zh4rd8 { 
        background-color: #f9fafb !important; 
        color: #1f1f23 !important; 
        border: 1px solid #d1d5db !important; 
    }
            


             [data-testid="stSelectbox"] label{
            border: none !important;
            background-color: transparent !important;
            box-shadow: none !important;
            margin-left: 6px !important;
            }


        [data-testid="stCheckbox"] > div, [data-testid="stCheckbox"] label{
                
            border: none !important;
            box-shadow: none !important;
            background-color: none !important;
            background: none !important;
        }
            

            .st-emotion-cache-mo6sqg{
                border: 1px solid #d1d5db !important;
                padding: 12px 16px !important;
            border-radius: 8px !important;
            }
            
        .st-dm{
            background-color: #d1d5db !important;
            }

        .st-emotion-cache-1wflvds{
            width:50px !important;
            height:50px !important;
            }


            [data-testid="stSelectbox"] > div > div{
            cursor: pointer;
            
            }


            .st-emotion-cache-6rlrad{
            color: #ffffff !important;
            fill: #ffffff !important;
            }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="header-section">
    <h1 class="header-title">Label Studio Pro</h1>
    <p class="header-subtitle">Transform The Excel files into professional shelf labels </p>
</div>
""", unsafe_allow_html=True)

# Upload Section
st.markdown('<div class="section-space"></div>', unsafe_allow_html=True)
st.markdown("""
### <span style="color: #1f1f23;">Upload Your Product Data</span>
""", unsafe_allow_html=True)
st.markdown('<p class="subtext">Drag and drop your files here or click to browse. Supports XLS, XLSX files up to 10MB each.</p>', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Choose Excel files",
    type=['xlsx', 'xls'],
    label_visibility="collapsed",
    help="Upload your product data in the required format."
)

# File Processing
if uploaded_file is not None and uploaded_file.size <= 10 * 1024 * 1024:
    # Update session state
    file_size_kb = uploaded_file.size / 1024
    st.session_state.files_uploaded = 1
    st.session_state.data_processed = f"{file_size_kb:.0f} KB"
    
    # Preview
    st.markdown('<div class="section-space"></div>', unsafe_allow_html=True)
    st.markdown("### Preview & Edit")
    try:
        df_preview = pd.read_excel(uploaded_file)
        st.dataframe(df_preview.head(), use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"Error reading file: {e}")
    
    # Configuration
    st.markdown('<div class="section-space"></div>', unsafe_allow_html=True)
    st.markdown("### Generate Labels")
    
    col1, col2 = st.columns([1, 1])
    with col1:
        size_map = {
            "Small Label (مهروماه)": SmallLabelGenerator,
            "Large Label (همه شعبه)": LargeLabelGenerator
        }
        selected_size = st.selectbox("Label Size", list(size_map.keys()), index=0)
        generator_class = size_map[selected_size]
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        convert_to_toman = st.checkbox("Convert Rials to Tomans")
    
    # Actions
    st.markdown('<div class="section-space"></div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("✅ Confirm Upload", use_container_width=True):
            st.success("File uploaded successfully!")
    
    with col2:
        if st.button("✏️ Edit Data", use_container_width=True):
            st.info("Edit your data in Excel and re-upload for changes.")
    
    with col3:
        if st.button("🚀 Generate Labels", use_container_width=True, type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                uploaded_file.seek(0)
                excel_bytes = BytesIO(uploaded_file.read())
                
                status_text.text("Processing data...")
                progress_bar.progress(30)
                
                status_text.text("Generating labels...")
                zip_path, success_count, fail_count, total_rows = process_excel(
                    excel_bytes, convert_to_toman=convert_to_toman, generator_class=generator_class
                )
                progress_bar.progress(100)
                
                st.session_state.labels_generated = success_count
                st.session_state.downloads = 1
                
                st.success(f"✅ Generated {success_count} labels ({fail_count} failed out of {total_rows})")
                
                with open(zip_path, "rb") as f:
                    btn = st.download_button(
                        label="💾 Download ZIP",
                        data=f.read(),
                        file_name=zip_path,
                        mime="application/zip",
                        use_container_width=True
                    )
                if btn:
                    os.unlink(zip_path)
                    
            except Exception as e:
                st.error(f"Error: {str(e)}")
                progress_bar.empty()
                status_text.empty()

elif uploaded_file is not None:
    st.error("❌ File exceeds 10MB limit. Please upload a smaller file.")

# Sidebar
with st.sidebar:
    st.markdown("### 📋 Required Excel Format")
    st.markdown("""
    **Required columns:**
    - Column A: Product Name (نام محصول)
    - Column B: Price in Tomans (قیمت به تومان)
    
    **Optional columns:**
    - Column C: Barcode
    - Column D: Category
    """)
    
    st.markdown("### 💡 Tips")
    st.markdown("""
    - Remove any merged cells before upload
    - Ensure price values are numeric
    - Limit to 10,000 rows per file
    - Use UTF-8 encoding for best results
    """)

# Footer
st.markdown('<div class="footer">Built with ❤️ by Fateme · Label Studio Pro © 2025</div>', unsafe_allow_html=True)