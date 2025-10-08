import os
import uuid
from flask import Flask, render_template, request, jsonify, send_file, after_this_request
from werkzeug.utils import secure_filename
import PyPDF2
from pdf2image import convert_from_path
import img2pdf
from pdfminer.high_level import extract_text
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
import io
import tempfile
from PIL import Image

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB limit

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def cleanup_file(filepath):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception as e:
        print(f"Error cleaning up file {filepath}: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/merge', methods=['GET', 'POST'])
def merge_pdf():
    if request.method == 'POST':
        try:
            files = request.files.getlist('files')
            if not files or files[0].filename == '':
                return jsonify({'error': 'No files selected'}), 400
            
            pdf_files = []
            temp_files = []
            
            for file in files:
                if file and allowed_file(file.filename) and file.filename.lower().endswith('.pdf'):
                    filename = secure_filename(file.filename)
                    temp_filename = f"{uuid.uuid4()}_{filename}"
                    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
                    file.save(temp_path)
                    temp_files.append(temp_path)
                    pdf_files.append(temp_path)
            
            if len(pdf_files) < 2:
                return jsonify({'error': 'Please select at least 2 PDF files'}), 400
            
            # Merge PDFs
            merger = PyPDF2.PdfMerger()
            for pdf_file in pdf_files:
                merger.append(pdf_file)
            
            output_filename = f"merged_{uuid.uuid4()}.pdf"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            merger.write(output_path)
            merger.close()
            
            # Cleanup temp files
            for temp_file in temp_files:
                cleanup_file(temp_file)
            
            return jsonify({
                'success': True,
                'download_url': f'/download/{output_filename}',
                'filename': output_filename
            })
            
        except Exception as e:
            # Cleanup on error
            for temp_file in temp_files:
                cleanup_file(temp_file)
            return jsonify({'error': str(e)}), 500
    
    return render_template('merge.html')

@app.route('/split', methods=['GET', 'POST'])
def split_pdf():
    if request.method == 'POST':
        try:
            file = request.files.get('file')
            pages = request.form.get('pages', '')
            
            if not file or not file.filename.endswith('.pdf'):
                return jsonify({'error': 'Please select a PDF file'}), 400
            
            if not pages:
                return jsonify({'error': 'Please specify pages to extract'}), 400
            
            # Save uploaded file
            filename = secure_filename(file.filename)
            temp_filename = f"{uuid.uuid4()}_{filename}"
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
            file.save(temp_path)
            
            # Parse pages
            page_ranges = []
            for part in pages.split(','):
                if '-' in part:
                    start, end = map(int, part.split('-'))
                    page_ranges.extend(range(start, end + 1))
                else:
                    page_ranges.append(int(part))
            
            # Split PDF
            reader = PyPDF2.PdfReader(temp_path)
            writer = PyPDF2.PdfWriter()
            
            for page_num in page_ranges:
                if 1 <= page_num <= len(reader.pages):
                    writer.add_page(reader.pages[page_num - 1])
            
            output_filename = f"split_{uuid.uuid4()}.pdf"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
            # Cleanup
            cleanup_file(temp_path)
            
            return jsonify({
                'success': True,
                'download_url': f'/download/{output_filename}',
                'filename': output_filename
            })
            
        except Exception as e:
            cleanup_file(temp_path)
            return jsonify({'error': str(e)}), 500
    
    return render_template('split.html')

@app.route('/compress', methods=['GET', 'POST'])
def compress_pdf():
    if request.method == 'POST':
        try:
            file = request.files.get('file')
            if not file or not file.filename.endswith('.pdf'):
                return jsonify({'error': 'Please select a PDF file'}), 400
            
            # Save uploaded file
            filename = secure_filename(file.filename)
            temp_filename = f"{uuid.uuid4()}_{filename}"
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
            file.save(temp_path)
            
            # Simple compression by rewriting
            reader = PyPDF2.PdfReader(temp_path)
            writer = PyPDF2.PdfWriter()
            
            for page in reader.pages:
                page.compress_content_streams()
                writer.add_page(page)
            
            output_filename = f"compressed_{uuid.uuid4()}.pdf"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
            # Cleanup
            cleanup_file(temp_path)
            
            return jsonify({
                'success': True,
                'download_url': f'/download/{output_filename}',
                'filename': output_filename,
                'original_size': os.path.getsize(temp_path),
                'compressed_size': os.path.getsize(output_path)
            })
            
        except Exception as e:
            cleanup_file(temp_path)
            return jsonify({'error': str(e)}), 500
    
    return render_template('compress.html')

@app.route('/watermark', methods=['GET', 'POST'])
def watermark_pdf():
    if request.method == 'POST':
        try:
            file = request.files.get('file')
            watermark_text = request.form.get('text', 'CONFIDENTIAL')
            
            if not file or not file.filename.endswith('.pdf'):
                return jsonify({'error': 'Please select a PDF file'}), 400
            
            if not watermark_text:
                return jsonify({'error': 'Please enter watermark text'}), 400
            
            # Save uploaded file
            filename = secure_filename(file.filename)
            temp_filename = f"{uuid.uuid4()}_{filename}"
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
            file.save(temp_path)
            
            # Create watermark PDF
            reader = PyPDF2.PdfReader(temp_path)
            writer = PyPDF2.PdfWriter()
            
            # Create watermark
            packet = io.BytesIO()
            can = canvas.Canvas(packet, pagesize=letter)
            can.setFont("Helvetica", 60)
            can.setFillColorRGB(0.5, 0.5, 0.5, alpha=0.3)  # Gray with transparency
            can.rotate(45)
            can.drawString(200, 100, watermark_text)
            can.save()
            
            packet.seek(0)
            watermark_pdf = PyPDF2.PdfReader(packet)
            watermark_page = watermark_pdf.pages[0]
            
            # Apply watermark to each page
            for page in reader.pages:
                page.merge_page(watermark_page)
                writer.add_page(page)
            
            output_filename = f"watermarked_{uuid.uuid4()}.pdf"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
            
            # Cleanup
            cleanup_file(temp_path)
            
            return jsonify({
                'success': True,
                'download_url': f'/download/{output_filename}',
                'filename': output_filename
            })
            
        except Exception as e:
            cleanup_file(temp_path)
            return jsonify({'error': str(e)}), 500
    
    return render_template('watermark.html')

@app.route('/extract', methods=['GET', 'POST'])
def extract_text():
    if request.method == 'POST':
        try:
            file = request.files.get('file')
            if not file or not file.filename.endswith('.pdf'):
                return jsonify({'error': 'Please select a PDF file'}), 400
            
            # Save uploaded file
            filename = secure_filename(file.filename)
            temp_filename = f"{uuid.uuid4()}_{filename}"
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
            file.save(temp_path)
            
            # Extract text
            text = extract_text(temp_path)
            
            # Create text file
            output_filename = f"extracted_{uuid.uuid4()}.txt"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
            
            with open(output_path, 'w', encoding='utf-8') as output_file:
                output_file.write(text)
            
            # Cleanup
            cleanup_file(temp_path)
            
            return jsonify({
                'success': True,
                'download_url': f'/download/{output_filename}',
                'filename': output_filename,
                'text': text[:1000] + '...' if len(text) > 1000 else text
            })
            
        except Exception as e:
            cleanup_file(temp_path)
            return jsonify({'error': str(e)}), 500
    
    return render_template('extract.html')

@app.route('/convert', methods=['GET', 'POST'])
def convert_pdf():
    if request.method == 'POST':
        try:
            conversion_type = request.form.get('type')
            
            if conversion_type == 'pdf2img':
                file = request.files.get('file')
                if not file or not file.filename.endswith('.pdf'):
                    return jsonify({'error': 'Please select a PDF file'}), 400
                
                # Save uploaded file
                filename = secure_filename(file.filename)
                temp_filename = f"{uuid.uuid4()}_{filename}"
                temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
                file.save(temp_path)
                
                # Convert PDF to images
                images = convert_from_path(temp_path)
                zip_filename = f"converted_{uuid.uuid4()}.zip"
                zip_path = os.path.join(app.config['UPLOAD_FOLDER'], zip_filename)
                
                # For simplicity, we'll just return the first image
                if images:
                    first_image = images[0]
                    output_filename = f"page_1_{uuid.uuid4()}.png"
                    output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
                    first_image.save(output_path, 'PNG')
                    
                    cleanup_file(temp_path)
                    return jsonify({
                        'success': True,
                        'download_url': f'/download/{output_filename}',
                        'filename': output_filename
                    })
                else:
                    cleanup_file(temp_path)
                    return jsonify({'error': 'No pages found in PDF'}), 400
                    
            elif conversion_type == 'img2pdf':
                files = request.files.getlist('files')
                if not files:
                    return jsonify({'error': 'No images selected'}), 400
                
                image_files = []
                temp_files = []
                
                for file in files:
                    if file and allowed_file(file.filename) and file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                        filename = secure_filename(file.filename)
                        temp_filename = f"{uuid.uuid4()}_{filename}"
                        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], temp_filename)
                        file.save(temp_path)
                        temp_files.append(temp_path)
                        image_files.append(temp_path)
                
                if not image_files:
                    return jsonify({'error': 'Please select valid image files'}), 400
                
                # Convert images to PDF
                output_filename = f"converted_{uuid.uuid4()}.pdf"
                output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_filename)
                
                with open(output_path, "wb") as f:
                    f.write(img2pdf.convert(image_files))
                
                # Cleanup
                for temp_file in temp_files:
                    cleanup_file(temp_file)
                
                return jsonify({
                    'success': True,
                    'download_url': f'/download/{output_filename}',
                    'filename': output_filename
                })
            
            else:
                return jsonify({'error': 'Invalid conversion type'}), 400
                
        except Exception as e:
            # Cleanup on error
            if 'temp_files' in locals():
                for temp_file in temp_files:
                    cleanup_file(temp_file)
            if 'temp_path' in locals():
                cleanup_file(temp_path)
            return jsonify({'error': str(e)}), 500
    
    return render_template('convert.html')

@app.route('/download/<filename>')
def download_file(filename):
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    @after_this_request
    def cleanup(response):
        try:
            cleanup_file(file_path)
        except Exception as e:
            print(f"Error cleaning up file: {e}")
        return response
    
    return send_file(file_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)