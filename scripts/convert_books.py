import os
import sys
import argparse
import time
import logging
from pathlib import Path

# Load environment variables from .env file if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Setup paths and environment
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(BASE_DIR, "logs", "conversion.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("pdf_converter")

def get_pdf_files(input_dir: Path) -> list[Path]:
    """Recursively find all PDF files in the input directory."""
    pdf_files = []
    # Using glob pattern for case-insensitive search
    for p in input_dir.rglob("*"):
        if p.is_file() and p.suffix.lower() == ".pdf":
            pdf_files.append(p)
    return sorted(pdf_files)

def convert_single_pdf(converter, pdf_path: Path, output_path: Path) -> bool:
    """Convert a single PDF file to Markdown using Docling."""
    try:
        logger.info(f"Converting: {pdf_path}")
        start_time = time.time()
        
        # Run docling conversion
        result = converter.convert(pdf_path)
        markdown_content = result.document.export_to_markdown()
        
        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write to file
        output_path.write_text(markdown_content, encoding="utf-8")
        
        elapsed = time.time() - start_time
        logger.info(f"Successfully converted {pdf_path.name} in {elapsed:.2f} seconds.")
        return True
        
    except Exception as e:
        logger.error(f"Failed to convert {pdf_path.name}: {e}", exc_info=True)
        return False

def main():
    parser = argparse.ArgumentParser(description="Convert PDF books to Markdown using Docling.")
    parser.add_argument(
        "--input-dir", 
        type=str, 
        default=os.path.join(BASE_DIR, "data", "dataset"), 
        help="Directory containing the source PDF files"
    )
    parser.add_argument(
        "--output-dir", 
        type=str, 
        default=os.path.join(BASE_DIR, "data", "dataset_markdown"), 
        help="Directory to save the converted Markdown files"
    )
    parser.add_argument(
        "--force", 
        action="store_true", 
        help="Re-convert files even if they already exist in the output directory"
    )
    parser.add_argument(
        "--single-file", 
        type=str, 
        default=None, 
        help="Path to a single PDF file to convert (ignores input-dir/output-dir recursive crawl)"
    )
    parser.add_argument(
        "--do-ocr", 
        action="store_true", 
        help="Enable OCR (optical character recognition) for scanned PDFs (default: False)"
    )
    parser.add_argument(
        "--use-pdfium-backend", 
        action="store_true", 
        help="Use PyPdfiumDocumentBackend to avoid memory allocation errors (std::bad_alloc) on large PDFs"
    )
    
    args = parser.parse_args()
    
    # Import docling here so that the script can start and print help/arguments 
    # even if docling isn't fully installed yet.
    try:
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.datamodel.base_models import InputFormat
        from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend
    except ImportError:
        logger.error("Docling library is not installed. Please install it with 'pip install docling' first.")
        sys.exit(1)
        
    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = args.do_ocr
    
    # Configure backend
    pdf_backend = PyPdfiumDocumentBackend if args.use_pdfium_backend else None
    
    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_options=pipeline_options,
                backend=pdf_backend
            )
        }
    )
    
    if args.single_file:
        pdf_path = Path(args.single_file)
        if not pdf_path.exists():
            logger.error(f"Specified single file does not exist: {pdf_path}")
            sys.exit(1)
        
        # Output single file to the same directory structure or output-dir
        output_dir = Path(args.output_dir)
        output_path = output_dir / f"{pdf_path.stem}1.md"
        convert_single_pdf(converter, pdf_path, output_path)
        return

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    
    if not input_dir.exists():
        logger.error(f"Input directory does not exist: {input_dir}")
        sys.exit(1)
        
    pdf_files = get_pdf_files(input_dir)
    total_files = len(pdf_files)
    
    if total_files == 0:
        logger.info(f"No PDF files found in {input_dir}")
        return
        
    logger.info(f"Found {total_files} PDF files in {input_dir}")
    logger.info(f"Converting PDFs and saving to {output_dir}")
    
    success_count = 0
    skipped_count = 0
    failed_count = 0
    
    for i, pdf_path in enumerate(pdf_files, 1):
        # Calculate relative path to preserve folder structure
        relative_path = pdf_path.relative_to(input_dir)
        output_path = output_dir / relative_path.parent / f"{relative_path.stem}1.md"
        
        # Check if already processed
        if output_path.exists() and output_path.stat().st_size > 0 and not args.force:
            logger.info(f"[{i}/{total_files}] Skipping {pdf_path.name} (already converted)")
            skipped_count += 1
            continue
            
        logger.info(f"[{i}/{total_files}] Processing {pdf_path.name}...")
        success = convert_single_pdf(converter, pdf_path, output_path)
        if success:
            success_count += 1
        else:
            failed_count += 1
            
    logger.info("Conversion Summary:")
    logger.info(f"Total: {total_files}, Succeeded: {success_count}, Skipped: {skipped_count}, Failed: {failed_count}")

if __name__ == "__main__":
    main()
