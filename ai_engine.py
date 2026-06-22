import os
import time
import json
from google import genai
from google.genai import types

# Try to configure the API key
api_key = os.environ.get("GOOGLE_API_KEY")
if api_key:
    client = genai.Client(api_key=api_key)
    API_AVAILABLE = True
else:
    client = None
    API_AVAILABLE = False

def is_api_available():
    return API_AVAILABLE

def get_model_name():
    # gemini-2.0-flash is the latest standard model
    return "gemini-2.0-flash"

def analyze_judgment_text(text: str) -> dict:
    """
    Analyzes legal judgment text and returns a structured dictionary of legal components.
    Uses JSON mode to enforce output structure.
    """
    if not API_AVAILABLE:
        return get_mock_analysis("API Key not found. Please set the GOOGLE_API_KEY environment variable.")
    
    prompt = """
    You are an expert legal research and drafting assistant. Analyze the provided legal judgment and return a JSON object with the following structure.
    
    CRITICAL: Ensure the output is valid JSON and strictly adheres to this structure:
    {
      "case_name": "Official name of the case",
      "court_name": "Name of the court",
      "parties": {
         "petitioners": ["List of petitioners/appellants/plaintiffs"],
         "respondents": ["List of respondents/defendants"]
      },
      "judgment_date": "YYYY-MM-DD or standard date format",
      "legal_citations": ["List of statutes, laws, and prior judgments cited in the case"],
      "facts": ["Key factual background points of the dispute"],
      "legal_issues": ["Core legal issues and questions of law presented to the court"],
      "arguments_petitioner": ["Main arguments raised by the petitioner/appellant"],
      "arguments_respondent": ["Main arguments raised by the respondent"],
      "court_reasoning": ["Detailed reasoning, analysis, and interpretation of the law by the court"],
      "executive_summary": "A concise executive summary of the case and its implications",
      "final_decision": "The final decision/holding (e.g., Allowed, Dismissed, Sentence Commuted, etc.) and a brief explanation of the order."
    }
    
    If any field is not found or not applicable, put an empty list or "Not Specified".
    
    Legal Judgment Text:
    """ + text

    try:
        # Using google-genai Client
        response = client.models.generate_content(
            model=get_model_name(),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        result = json.loads(response.text)
        return result
    except Exception as e:
        # Fallback to standard generation and parsing if JSON mode fails
        try:
            response = client.models.generate_content(
                model=get_model_name(),
                contents=prompt + "\n\n(Make sure to respond ONLY with the JSON block. Do not include markdown formatting like ```json)"
            )
            resp_text = response.text.strip()
            if resp_text.startswith("```json"):
                resp_text = resp_text[7:]
            if resp_text.endswith("```"):
                resp_text = resp_text[:-3]
            resp_text = resp_text.strip()
            result = json.loads(resp_text)
            return result
        except Exception as ex:
            return get_mock_analysis(f"Error calling Gemini API: {str(e)} | Sub-error: {str(ex)}")

def analyze_judgment_pdf(file_path: str) -> dict:
    """
    For scanned PDFs or large documents, upload the PDF directly to Gemini Files API.
    """
    if not API_AVAILABLE:
        return get_mock_analysis("API Key not found. Please set the GOOGLE_API_KEY environment variable.")
        
    try:
        # Upload the file to Gemini Files API using the new Client
        uploaded_file = client.files.upload(file=file_path)
        
        # Wait for file processing to complete
        time.sleep(3)
        
        prompt = """
        You are an expert legal research and drafting assistant. Analyze the uploaded PDF legal judgment and return a JSON object with the following structure.
        
        CRITICAL: Ensure the output is valid JSON and strictly adheres to this structure:
        {
          "case_name": "Official name of the case",
          "court_name": "Name of the court",
          "parties": {
             "petitioners": ["List of petitioners/appellants/plaintiffs"],
             "respondents": ["List of respondents/defendants"]
          },
          "judgment_date": "YYYY-MM-DD or standard date format",
          "legal_citations": ["List of statutes, laws, and prior judgments cited in the case"],
          "facts": ["Key factual background points of the dispute"],
          "legal_issues": ["Core legal issues and questions of law presented to the court"],
          "arguments_petitioner": ["Main arguments raised by the petitioner/appellant"],
          "arguments_respondent": ["Main arguments raised by the respondent"],
          "court_reasoning": ["Detailed reasoning, analysis, and interpretation of the law by the court"],
          "executive_summary": "A concise executive summary of the case and its implications",
          "final_decision": "The final decision/holding (e.g., Allowed, Dismissed, Sentence Commuted, etc.) and a brief explanation of the order."
        }
        
        If any field is not found or not applicable, put an empty list or "Not Specified".
        """
        
        response = client.models.generate_content(
            model=get_model_name(),
            contents=[uploaded_file, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        result = json.loads(response.text)
        
        # Clean up the file from the API after analysis
        try:
            client.files.delete(name=uploaded_file.name)
        except Exception:
            pass
            
        return result
    except Exception as e:
        return get_mock_analysis(f"Error during Gemini PDF API upload/analysis: {str(e)}")

def ask_question_on_judgment(text: str, question: str, chat_history: list = None) -> str:
    """
    Answers a question about the judgment, maintaining conversation history.
    """
    if not API_AVAILABLE:
        return "API Key not found. Please configure the GOOGLE_API_KEY environment variable to use the Q&A engine."
        
    chat_history_str = ""
    if chat_history:
        for msg in chat_history[-6:]:
            role = "User" if msg["role"] == "user" else "Assistant"
            chat_history_str += f"{role}: {msg['content']}\n"
            
    prompt = f"""
    You are an expert legal assistant. You are answering questions about a legal judgment.
    Answer the user's question accurately, citing specific paragraphs or sections of the judgment where possible.
    If the answer is not mentioned in the judgment text, state that the information is not available in this document.
    
    Here is the legal judgment text:
    --- START DOCUMENT ---
    {text}
    --- END DOCUMENT ---
    
    Conversation History:
    {chat_history_str}
    
    Question: {question}
    Answer:
    """
    
    try:
        response = client.models.generate_content(
            model=get_model_name(),
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"Error generating answer: {str(e)}"

def get_mock_analysis(error_msg: str = "") -> dict:
    """
    Returns mock data for fallback when API is unavailable or errors occur.
    """
    return {
        "case_name": "State of Tamil Nadu v. Suhas Katti",
        "court_name": "Court of Metropolitan Magistrate, Chennai",
        "parties": {
            "petitioners": ["State of Tamil Nadu (Cyber Crime Cell)"],
            "respondents": ["Suhas Katti"]
        },
        "judgment_date": "2004-11-05",
        "legal_citations": [
            "Section 67 of the Information Technology Act, 2000",
            "Section 509 of the Indian Penal Code, 1860",
            "Section 469 of the Indian Penal Code, 1860"
        ],
        "facts": [
            "The victim's marriage had broken down, and the accused, a family friend, wanted to marry her.",
            "Upon her refusal, the accused posted obscene, defamatory, and annoying messages about the victim in a Yahoo Group.",
            "The victim received obscene phone calls from strangers who read the postings, causing severe harassment.",
            "A complaint was filed by the victim with the Cyber Crime Cell in March 2004."
        ],
        "legal_issues": [
            "Whether the accused posted the objectionable material under a false name on the internet.",
            "Whether the transmission of obscene material on Yahoo Groups constitutes an offense under Section 67 of the IT Act.",
            "Whether the acts also attract criminal liability for defamation and outraging modesty under the IPC."
        ],
        "arguments_petitioner": [
            "The prosecution argued that Yahoo server logs and IP addresses traced back to the cyber cafe and computer used by the accused.",
            "Witness testimonies from the victim and cyber cafe owner confirmed the identity of the accused.",
            "The messages were highly obscene and explicitly intended to damage the victim's reputation."
        ],
        "arguments_respondent": [
            "The accused claimed he was framed and that the victim's husband or someone else might have created the fake profile.",
            "Argued that the electronic evidence was not handled in compliance with strict digital forensics protocols.",
            "Claimed lack of direct intent to cause harm."
        ],
        "court_reasoning": [
            "The court relied on the Yahoo group logs which showed the posts were made from a specific IP address registered to the accused's workplace/cafe at specific times.",
            "The testimony of the victim was found highly credible and consistent.",
            "The electronic records were verified and found authentic under relevant provisions of the Indian Evidence Act.",
            "The content posted fell squarely within the definition of obscene and defamatory material."
        ],
        "executive_summary": f"This is a landmark case in Indian cyber law. It was the first conviction under Section 67 of the Information Technology Act, 2000, addressing cyberstalking and online defamation against women. {error_msg if error_msg else ''}",
        "final_decision": "CONVICTED. The court sentenced the accused to 2 years rigorous imprisonment and a fine of Rs. 500 under Section 67 IT Act, along with terms under IPC Sections 469 and 509."
    }
