from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import io
import logging

# Uncomment if you want to use Google Document AI
# from google.cloud import documentai

import google.generativeai as genai

# File processing libraries
from PyPDF2 import PdfReader
from docx import Document
from PIL import Image
import pytesseract

from deep_translator import GoogleTranslator

# -----------------------------------------------------------------------------
# App + Config
# -----------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


class Config:
    GOOGLE_APPLICATION_CREDENTIALS = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    GOOGLE_PROJECT_ID = os.getenv('GOOGLE_PROJECT_ID')
    DOCUMENT_AI_PROCESSOR_ID = os.getenv('DOCUMENT_AI_PROCESSOR_ID')
    DOCUMENT_AI_LOCATION = os.getenv('DOCUMENT_AI_LOCATION', 'us')
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')


# -----------------------------------------------------------------------------
# Google services initialization
# -----------------------------------------------------------------------------
def initialize_google_services():
    try:
        if Config.GEMINI_API_KEY:
            genai.configure(api_key=Config.GEMINI_API_KEY)

        # Uncomment and initialize if you want Document AI support
        # if Config.GOOGLE_APPLICATION_CREDENTIALS and Config.GOOGLE_PROJECT_ID:
        #     global document_ai_client
        #     document_ai_client = documentai.DocumentProcessorServiceClient()
        #     logger.info("✅ Google services initialized successfully")
        #     return True

        logger.warning("⚠️ Missing Google credentials or project ID. Some features may not work.")
        return False
    except Exception as e:
        logger.error(f"❌ Error initializing Google services: {e}")
        return False


# -----------------------------------------------------------------------------
# Text extraction helpers
# -----------------------------------------------------------------------------
def extract_text_from_pdf(file_content):
    try:
        pdf_file = io.BytesIO(file_content)
        pdf_reader = PdfReader(pdf_file)
        text = "".join([page.extract_text() + "\n" for page in pdf_reader.pages])
        return text.strip()
    except Exception as e:
        return f"Error extracting PDF text: {str(e)}"


def extract_text_from_docx(file_content):
    try:
        doc_file = io.BytesIO(file_content)
        doc = Document(doc_file)
        text = "\n".join([p.text for p in doc.paragraphs])
        return text.strip()
    except Exception as e:
        return f"Error extracting DOCX text: {str(e)}"


def extract_text_from_image(file_content):
    try:
        image = Image.open(io.BytesIO(file_content))
        return pytesseract.image_to_string(image).strip()
    except Exception as e:
        return f"Error extracting image text: {str(e)}"


def extract_with_document_ai(file_content, mime_type):
    try:
        # Check if document_ai_client initialized
        if not ('document_ai_client' in globals()):
            logger.warning("Document AI client not initialized, skipping Document AI extraction")
            return None
        if not all([Config.GOOGLE_PROJECT_ID, Config.DOCUMENT_AI_PROCESSOR_ID]):
            return None
        name = f"projects/{Config.GOOGLE_PROJECT_ID}/locations/{Config.DOCUMENT_AI_LOCATION}/processors/{Config.DOCUMENT_AI_PROCESSOR_ID}"
        raw_document = documentai.RawDocument(content=file_content, mime_type=mime_type)
        request_doc = documentai.ProcessRequest(name=name, raw_document=raw_document)
        result = document_ai_client.process_document(request=request_doc)
        return result.document.text
    except Exception as e:
        logger.error(f"Document AI error: {e}")
        return None


# -----------------------------------------------------------------------------
# AI helpers
# -----------------------------------------------------------------------------
def generate_summary_with_gemini(text):
    try:
        if not Config.GEMINI_API_KEY:
            return text[:500] + ("..." if len(text) > 500 else "")
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""
        Please provide a concise summary of the following legal document. 
        Focus on key points, important clauses, and main conclusions:
        
        {text[:4000]}
        """
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        return text[:500] + ("..." if len(text) > 500 else "")


# -----------------------------------------------------------------------------
# Routes
# -----------------------------------------------------------------------------
@app.route('/api/health', methods=['GET'])
def health_check():
    logger.info("Health check called")
    return jsonify({"status": "healthy", "message": "Legal Assistant Backend is running"})


@app.route('/api/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        file_content = file.read()
        filename = file.filename.lower()
        text = ""
        if filename.endswith('.pdf'):
            ai_text = extract_with_document_ai(file_content, 'application/pdf')
            text = ai_text if ai_text else extract_text_from_pdf(file_content)
        elif filename.endswith('.docx'):
            ai_text = extract_with_document_ai(file_content, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            text = ai_text if ai_text else extract_text_from_docx(file_content)
        elif filename.endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')):
            mime_type = f"image/{filename.split('.')[-1]}"
            if mime_type == "image/jpg":
                mime_type = "image/jpeg"
            ai_text = extract_with_document_ai(file_content, mime_type)
            text = ai_text if ai_text else extract_text_from_image(file_content)
        elif filename.endswith('.txt'):
            text = file_content.decode('utf-8')
        else:
            return jsonify({"error": "Unsupported file type"}), 400
        if not text or text.startswith("Error"):
            return jsonify({"error": "Could not extract text from file"}), 400
        logger.info(f"File processed successfully: {file.filename}")
        return jsonify({"success": True, "filename": file.filename, "text": text, "message": "File processed successfully"})
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({"error": f"Server error: {str(e)}"}), 500


@app.route('/api/summarize', methods=['POST'])
def summarize_text():
    try:
        data = request.get_json()
        text = data.get('text', '')
        if not text:
            return jsonify({"error": "No text provided"}), 400
        summary = generate_summary_with_gemini(text)
        logger.info("Summary generated")
        return jsonify({"success": True, "summary": summary})
    except Exception as e:
        logger.error(f"Summarize error: {e}")
        return jsonify({"error": f"Server error: {str(e)}"}), 500


@app.route('/api/translate', methods=['POST'])
def translate_summary():
    try:
        data = request.get_json()
        text = data.get('text', '')
        target_language = data.get('language', 'en')
        if not text:
            return jsonify({"error": "No text provided"}), 400
        translated_text = GoogleTranslator(source='auto', target=target_language).translate(text)
        logger.info(f"Text translated to {target_language}")
        return jsonify({"success": True, "translated_text": translated_text})
    except Exception as e:
        logger.error(f"Translate error: {e}")
        return jsonify({"error": str(e)}), 500


#  -----------------------------------------------------------------------------
#  Main
# -----------------------------------------------------------------------------
if __name__ == '__main__':
    services_initialized = initialize_google_services()
    if not services_initialized:
        logger.warning("Some Google services may not be available. Check your API keys and credentials.")
    logger.info("🚀 Legal Assistant Backend starting...")
    logger.info("Available endpoints:")
    logger.info("  GET  /api/health          - Health check")
    logger.info("  POST /api/upload          - Upload and process files")
    logger.info("  POST /api/summarize       - Generate text summary")
    logger.info("  POST /api/translate       - Translate text")
    app.run(debug=True, host='0.0.0.0', port=5000)
