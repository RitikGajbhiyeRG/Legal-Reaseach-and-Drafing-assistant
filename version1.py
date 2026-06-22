import streamlit as st
import os
import tempfile
import pdf_processor as pdf_proc
import ai_engine as ai

# Set page config
st.set_page_config(
    page_title="Legal Research & Drafting Assistant V1",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for Premium Design
st.markdown("""
<style>
    /* Dark theme primary colors and fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Main container styling */
    .stApp {
        background-color: #0d1117;
        color: #c9d1d9;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid #30363d;
    }
    
    /* Card/Block container styling */
    .legal-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .legal-card:hover {
        transform: translateY(-2px);
        border-color: #58a6ff;
    }
    
    /* Section Headings */
    .section-title {
        color: #58a6ff;
        font-size: 1.4rem;
        font-weight: 600;
        margin-bottom: 15px;
        border-bottom: 1px solid #30363d;
        padding-bottom: 8px;
    }
    
    /* Badge styling */
    .status-badge {
        display: inline-block;
        padding: 4px 8px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 500;
        margin-right: 5px;
        margin-bottom: 5px;
    }
    .badge-primary { background-color: rgba(56, 139, 253, 0.15); color: #58a6ff; border: 1px solid rgba(56, 139, 253, 0.4); }
    .badge-success { background-color: rgba(46, 160, 67, 0.15); color: #3fb950; border: 1px solid rgba(46, 160, 67, 0.4); }
    .badge-warning { background-color: rgba(210, 153, 34, 0.15); color: #d29922; border: 1px solid rgba(210, 153, 34, 0.4); }
    .badge-danger { background-color: rgba(240, 107, 107, 0.15); color: #ff7b72; border: 1px solid rgba(240, 107, 107, 0.4); }
    
    /* Title text styling */
    .app-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 5px;
        background: linear-gradient(90deg, #58a6ff 0%, #bc8cff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .app-subtitle {
        font-size: 1.1rem;
        color: #8b949e;
        margin-bottom: 30px;
    }
    
    /* Tabs custom styling */
    div[data-testid="stTabBar"] button {
        font-size: 1.05rem;
        font-weight: 500;
        color: #8b949e;
        transition: color 0.2s ease;
    }
    div[data-testid="stTabBar"] button[aria-selected="true"] {
        color: #58a6ff;
        font-weight: 600;
    }
    
    /* Decision box styling */
    .decision-box {
        background-color: rgba(56, 139, 253, 0.1);
        border-left: 5px solid #58a6ff;
        border-radius: 4px;
        padding: 15px;
        margin: 15px 0;
    }
    
    /* Table headers styling */
    .legal-table {
        width: 100%;
        border-collapse: collapse;
        margin-top: 10px;
    }
    .legal-table th {
        background-color: #161b22;
        color: #8b949e;
        font-weight: 600;
        text-align: left;
        padding: 10px;
        border-bottom: 2px solid #30363d;
    }
    .legal-table td {
        padding: 10px;
        border-bottom: 1px solid #21262d;
    }
</style>
""", unsafe_allow_html=True)

# App Title Banner
st.markdown("<div class='app-title'>⚖️ Legal Research & Drafting Assistant</div>", unsafe_allow_html=True)
st.markdown("<div class='app-subtitle'>Version 1 MVP - AI-Powered Case Analysis, Summarization, and Intelligent Q&A</div>", unsafe_allow_html=True)

# Initialize Session State variables
if 'processed' not in st.session_state:
    st.session_state.processed = False
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = None
if 'pdf_info' not in st.session_state:
    st.session_state.pdf_info = None
if 'extracted_text' not in st.session_state:
    st.session_state.extracted_text = ""
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'temp_file_path' not in st.session_state:
    st.session_state.temp_file_path = None

# Sidebar Content
with st.sidebar:
    st.markdown("### 📥 Judgment Input")
    uploaded_file = st.file_uploader("Upload Judgment PDF", type="pdf")
    
    # Save the file and inspect it
    if uploaded_file is not None:
        # Save uploaded file to workspace directory to inspect
        if st.session_state.temp_file_path is None or uploaded_file.name not in st.session_state.temp_file_path:
            uploads_dir = os.path.join(os.getcwd(), "uploaded_documents")
            os.makedirs(uploads_dir, exist_ok=True)
            
            temp_path = os.path.join(uploads_dir, uploaded_file.name)
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            st.session_state.temp_file_path = temp_path
            
            # Validate PDF
            is_valid, err = pdf_proc.validate_pdf(temp_path)
            if not is_valid:
                st.error(f"Validation Error: {err}")
                st.session_state.pdf_info = None
            else:
                # Inspect Document
                info = pdf_proc.inspect_document(temp_path)
                st.session_state.pdf_info = info
                st.session_state.processed = False # Reset processed flag on new upload
                st.session_state.chat_history = [] # Reset chat history
                
                # Extract text
                page_texts = pdf_proc.extract_text_page_wise(temp_path)
                full_text = "\n\n--- PAGE BREAK ---\n\n".join(page_texts)
                st.session_state.extracted_text = pdf_proc.preprocess_text(full_text)
        
        # Display Inspection Details in Sidebar
        if st.session_state.pdf_info:
            info = st.session_state.pdf_info
            st.markdown("---")
            st.markdown("### 🔍 Document Inspection")
            
            # Readability & Scan Status Badges
            st.markdown("**Status:**")
            if info["is_scanned"]:
                st.markdown("<span class='status-badge badge-warning'>Scanned / Image PDF</span>", unsafe_allow_html=True)
            else:
                st.markdown("<span class='status-badge badge-success'>Digital Text PDF</span>", unsafe_allow_html=True)
            
            # Metadata
            st.markdown(f"**Pages:** {info['total_pages']}")
            st.markdown(f"**File Size:** {info['file_size_mb']} MB")
            st.markdown(f"**Readability:** {info['readability_score']}")
            
            meta = info.get("metadata", {})
            if meta:
                with st.expander("PDF Metadata Details"):
                    for k, v in meta.items():
                        if v and v != "Unknown":
                            st.write(f"**{k}:** {v}")
            
            st.markdown("---")
            
            # Action Button
            if not st.session_state.processed:
                if st.button("🚀 Process & Analyze Judgment", use_container_width=True):
                    with st.spinner("Analyzing document structure & extracting legal context..."):
                        if info["is_scanned"]:
                            st.info("Scanned PDF detected. Triggering AI-native OCR & extraction...")
                            analysis = ai.analyze_judgment_pdf(st.session_state.temp_file_path)
                        else:
                            analysis = ai.analyze_judgment_text(st.session_state.extracted_text)
                        
                        st.session_state.analysis_results = analysis
                        st.session_state.processed = True
                        st.success("Analysis complete!")
                        st.rerun()
            else:
                if st.button("🔄 Re-Analyze Judgment", use_container_width=True):
                    st.session_state.processed = False
                    st.rerun()
                    
    else:
        st.info("Upload a legal judgment PDF to begin inspection and analysis.")
        
    st.markdown("---")
    # API Indicator
    if ai.is_api_available():
        st.markdown("<div style='text-align: center; color: #3fb950; font-size: 0.85rem;'>● Gemini API Connected</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='text-align: center; color: #ff7b72; font-size: 0.85rem;'>○ API Disconnected (Using Mock Analyzer)</div>", unsafe_allow_html=True)

# Main Panel Dashboard
if st.session_state.processed and st.session_state.analysis_results:
    results = st.session_state.analysis_results
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Overview & Summary", 
        "🧠 Legal Content Analysis", 
        "🏷️ Legal Entities & Citations", 
        "📄 Judgment Text", 
        "💬 Legal Q&A Assistant"
    ])
    
    # Tab 1: Overview & Summary
    with tab1:
        st.markdown("<div class='section-title'>Executive Judgment Summary</div>", unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        with col1:
            st.markdown(f"### {results.get('case_name', 'Not Specified')}")
            st.markdown(f"**Court:** {results.get('court_name', 'Not Specified')}")
            st.markdown(f"**Judgment Date:** {results.get('judgment_date', 'Not Specified')}")
            
            st.markdown("#### Parties Involved")
            parties = results.get("parties", {})
            col_p1, col_p2 = st.columns(2)
            with col_p1:
                st.markdown("**Petitioner(s) / Appellant(s)**")
                for p in parties.get("petitioners", []):
                    st.markdown(f"- {p}")
                if not parties.get("petitioners"):
                    st.markdown("- Not Specified")
            with col_p2:
                st.markdown("**Respondent(s)**")
                for r in parties.get("respondents", []):
                    st.markdown(f"- {r}")
                if not parties.get("respondents"):
                    st.markdown("- Not Specified")
                    
        with col2:
            st.markdown("<div class='legal-card'>", unsafe_allow_html=True)
            st.markdown("#### Final Decision / Holding")
            decision = results.get("final_decision", "Not Specified")
            
            dec_lower = decision.lower()
            if "dismiss" in dec_lower or "reject" in dec_lower:
                dec_class = "badge-danger"
            elif "allow" in dec_lower or "convict" in dec_lower or "sentence" in dec_lower or "guilty" in dec_lower:
                dec_class = "badge-success"
            else:
                dec_class = "badge-primary"
                
            st.markdown(f"<span class='status-badge {dec_class}' style='font-size:1.1rem; padding: 6px 12px;'>{decision.split('.')[0]}</span>", unsafe_allow_html=True)
            st.markdown(f"<div style='margin-top:10px; font-size:0.95rem; color:#8b949e;'>{decision}</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        st.markdown("---")
        st.markdown("#### Case Summary")
        st.markdown(results.get("executive_summary", "No executive summary generated."))

    # Tab 2: Legal Content Analysis
    with tab2:
        st.markdown("<div class='section-title'>Legal Content Analysis</div>", unsafe_allow_html=True)
        
        col_la, col_ra = st.columns(2)
        with col_la:
            st.markdown("### 📌 Facts of the Case")
            facts = results.get("facts", [])
            for fact in facts:
                st.markdown(f"- {fact}")
            if not facts:
                st.markdown("- Not Specified")
                
            st.markdown("### ⚖️ Legal Issues raised")
            issues = results.get("legal_issues", [])
            for issue in issues:
                st.markdown(f"- {issue}")
            if not issues:
                st.markdown("- Not Specified")
                
        with col_ra:
            st.markdown("### 🗣️ Arguments Raised")
            tab_arg1, tab_arg2 = st.tabs(["Appellant / Petitioner Arguments", "Respondent Arguments"])
            with tab_arg1:
                args_pet = results.get("arguments_petitioner", [])
                for arg in args_pet:
                    st.markdown(f"- {arg}")
                if not args_pet:
                    st.markdown("- Not Specified")
            with tab_arg2:
                args_res = results.get("arguments_respondent", [])
                for arg in args_res:
                    st.markdown(f"- {arg}")
                if not args_res:
                    st.markdown("- Not Specified")
                    
            st.markdown("### 🔍 Court's Reasoning & Observations")
            reasoning = results.get("court_reasoning", [])
            for r in reasoning:
                st.markdown(f"- {r}")
            if not reasoning:
                st.markdown("- Not Specified")

    # Tab 3: Legal Entities & Citations
    with tab3:
        st.markdown("<div class='section-title'>Extracted Legal Entities & Citations</div>", unsafe_allow_html=True)
        
        st.markdown("### 📚 Citations & Statutes Mentioned")
        citations = results.get("legal_citations", [])
        if citations:
            st.markdown("The following legal citations, codes, precedents, and acts were referenced in this judgment:")
            for cite in citations:
                st.markdown(f"- ` {cite} `")
        else:
            st.info("No citations detected in this judgment.")

    # Tab 4: Judgment Text
    with tab4:
        st.markdown("<div class='section-title'>Extracted Document Text</div>", unsafe_allow_html=True)
        if st.session_state.extracted_text:
            st.text_area("Full Judgment text (Read-Only)", st.session_state.extracted_text, height=600, disabled=True)
        else:
            st.info("Text could not be extracted directly from this document (likely a scanned PDF). The AI processed it directly using OCR.")

    # Tab 5: Legal Q&A Assistant
    with tab5:
        st.markdown("<div class='section-title'>Intelligent Legal Assistant</div>", unsafe_allow_html=True)
        st.markdown("Ask specific questions about the judgment's holding, facts, arguments, or citations.")
        
        # Chat container
        chat_container = st.container()
        
        # Render historical chat messages
        with chat_container:
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
        
        # User input query
        if prompt := st.chat_input("Ask a question about this judgment..."):
            with chat_container:
                with st.chat_message("user"):
                    st.write(prompt)
                    
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            
            # Generate assistant response
            # Pass full text or message "Scanned PDF analysis" if text is empty
            context_text = st.session_state.extracted_text if st.session_state.extracted_text else f"Case name: {results.get('case_name')}. Summary: {results.get('executive_summary')}."
            with st.spinner("Retrieving answer from judgment context..."):
                ans = ai.ask_question_on_judgment(context_text, prompt, st.session_state.chat_history[:-1])
                
            with chat_container:
                with st.chat_message("assistant"):
                    st.write(ans)
                    
            st.session_state.chat_history.append({"role": "assistant", "content": ans})
            st.rerun()

else:
    # Landing layout when no file is uploaded or analyzed
    st.markdown("<div class='legal-card' style='text-align: center; padding: 40px; margin-top: 50px;'>", unsafe_allow_html=True)
    st.markdown("## Welcome to the Legal Research & Drafting Assistant V1")
    st.markdown("""
        To get started:
        1. **Upload a PDF judgment** in the left sidebar panel.
        2. **Inspect the metadata** and read details.
        3. **Click on 'Process & Analyze Judgment'** to run AI-powered classification.
        4. **Interact** with the summarized tabs, and **chat with the document** directly!
    """)
    st.markdown("</div>", unsafe_allow_html=True)
