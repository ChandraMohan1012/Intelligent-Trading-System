import PyPDF2
import sys

pdf_path = r"c:\Users\Chandra Mohan\Downloads\alter.pdf"

try:
    with open(pdf_path, 'rb') as pdf_file:
        reader = PyPDF2.PdfReader(pdf_file)
        print(f"Total Pages: {len(reader.pages)}\n")
        
        # Read first 10 pages or all pages if less than 10
        for i in range(min(20, len(reader.pages))):
            print(f"\n{'='*60}")
            print(f"PAGE {i+1}")
            print(f"{'='*60}\n")
            text = reader.pages[i].extract_text()
            print(text)
            
except FileNotFoundError:
    print(f"Error: File not found at {pdf_path}")
except Exception as e:
    print(f"Error reading PDF: {e}")
