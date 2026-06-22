import os
import pypdf
import re

def validate_pdf(file_path: str) -> tuple[bool, str]:
    """
    Validates if a file is a valid PDF by checking its existence, extension, magic bytes, and loading it.
    Returns (is_valid, error_message).
    """
    if not os.path.exists(file_path):
        return False, "File does not exist."
    
    if not file_path.lower().endswith('.pdf'):
        return False, "Unsupported file format. Please upload a PDF."
    
    try:
        # Check PDF magic number (%PDF-)
        with open(file_path, 'rb') as f:
            header = f.read(5)
            if header != b'%PDF-':
                return False, "Invalid PDF file structure (missing PDF magic bytes)."
        
        # Try loading with pypdf
        reader = pypdf.PdfReader(file_path)
        if len(reader.pages) == 0:
            return False, "PDF document is empty (0 pages)."
            
        return True, ""
    except Exception as e:
        return False, f"Corrupted or invalid PDF file: {str(e)}"

def inspect_document(file_path: str) -> dict:
    """
    Inspects document structure and extracts metadata.
    Returns a dictionary of document properties.
    """
    try:
        reader = pypdf.PdfReader(file_path)
        total_pages = len(reader.pages)
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        
        # Extract metadata
        meta = reader.metadata
        metadata_dict = {}
        if meta:
            for key, val in meta.items():
                clean_key = key.lstrip('/')
                metadata_dict[clean_key] = str(val) if val else "Unknown"
        
        # Detect if scanned by extracting text from up to 5 pages
        total_char_count = 0
        pages_to_check = min(total_pages, 5)
        chars_checked = 0
        
        for i in range(pages_to_check):
            try:
                page_text = reader.pages[i].extract_text() or ""
                chars_checked += len(page_text.strip())
            except Exception:
                pass
                
        avg_chars_per_page = chars_checked / pages_to_check if pages_to_check > 0 else 0
        
        # If average characters extracted per page is very low, it's likely scanned
        is_scanned = avg_chars_per_page < 100
        
        # Readability check
        if is_scanned:
            readability = "Scanned PDF / OCR Required (low or no text content extracted directly)"
        elif avg_chars_per_page < 500:
            readability = "Medium (text is searchable but may contain formatting issues)"
        else:
            readability = "High (fully searchable digital text)"
            
        # Get total character count (approximate by summing up to first 50 pages to be fast)
        total_chars = 0
        pages_to_sum = min(total_pages, 50)
        for i in range(pages_to_sum):
            try:
                total_chars += len(reader.pages[i].extract_text() or "")
            except Exception:
                pass
        
        # Project total chars if it was truncated
        if total_pages > pages_to_sum and pages_to_sum > 0:
            total_chars = int((total_chars / pages_to_sum) * total_pages)
        
        return {
            "total_pages": total_pages,
            "file_size_mb": round(file_size_mb, 2),
            "metadata": metadata_dict,
            "is_scanned": is_scanned,
            "total_characters": total_chars,
            "readability_score": readability,
            "avg_chars_per_page": round(avg_chars_per_page, 2)
        }
    except Exception as e:
        return {
            "error": f"Failed to inspect PDF: {str(e)}",
            "total_pages": 0,
            "file_size_mb": 0.0,
            "metadata": {},
            "is_scanned": True,
            "total_characters": 0,
            "readability_score": "Error during inspection",
            "avg_chars_per_page": 0
        }

def extract_text_page_wise(file_path: str) -> list[str]:
    """
    Extracts text page-by-page from the PDF.
    """
    page_texts = []
    try:
        reader = pypdf.PdfReader(file_path)
        for page_idx, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
                page_texts.append(text)
            except Exception as e:
                page_texts.append(f"[Error extracting text from page {page_idx + 1}: {str(e)}]")
    except Exception as e:
        page_texts = [f"[Error reading PDF: {str(e)}]"]
    return page_texts

def preprocess_text(text: str) -> str:
    """
    Preprocesses and cleans extracted legal text.
    """
    if not text:
        return ""
    
    # Replace multiple spaces/tabs with a single space
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Standardize newlines
    text = text.replace('\r\n', '\n')
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Strip leading/trailing spaces
    text = text.strip()
    
    return text
