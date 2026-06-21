import os
import sys

# Add app directory to path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from app.core.db import init_db, engine
from app.services.pdf_generator import generate_pdf_from_markdown
from app.services.mineru import MinerUService
from app.core.config import settings

def run_tests():
    print("=== STARTING BACKEND PIPELINE VERIFICATION ===")
    
    # 1. Database Init Test
    print("\n1. Testing Database Initialization...")
    try:
        init_db()
        print("[OK] Database tables initialized successfully!")
    except Exception as e:
        print(f"[FAIL] Database initialization failed: {str(e)}")
        return

    # 2. PDF Generator Test
    print("\n2. Testing Markdown-to-PDF compilation...")
    sample_markdown = """# Tech Pack Test Spec
    
## Garment Details
* **Category**: Jacket
* **Fabric**: 100% Cotton Canvas
* **Weight**: 340gsm

## Size Chart Table
| Size | Chest (cm) | Waist (cm) | Length (cm) |
|------|------------|------------|-------------|
| S    | 104        | 96         | 68          |
| M    | 108        | 100        | 70          |
| L    | 112        | 104        | 72          |
"""
    output_path = "test_output.pdf"
    base_dir = os.path.dirname(__file__)
    
    try:
        generate_pdf_from_markdown(sample_markdown, output_path, base_dir)
        if os.path.exists(output_path):
            print(f"[OK] PDF generated successfully at {output_path} (size: {os.path.getsize(output_path)} bytes)!")
            # Clean up
            os.remove(output_path)
        else:
            print("[FAIL] PDF file was not created.")
    except Exception as e:
        print(f"[FAIL] PDF generation failed: {str(e)}")

    # 3. MinerU configuration check
    print("\n3. Checking MinerU Setup...")
    try:
        mineru = MinerUService()
        print("[OK] MinerU service initialized successfully!")
        print(f"  API Key configured: {settings.MINERU_KEY[:10]}... (len: {len(settings.MINERU_KEY)})")
    except Exception as e:
        print(f"[FAIL] MinerU initialization failed: {str(e)}")

    # 4. SiliconFlow configuration check
    print("\n4. Checking SiliconFlow LLM Setup...")
    print(f"  URL: {settings.LLM_URL}")
    print(f"  Model: {settings.LLM_MODEL}")
    if settings.API_KEY:
        print(f"  API Key configured: {settings.API_KEY[:10]}... (len: {len(settings.API_KEY)})")
    else:
        print("[FAIL] SiliconFlow API Key is missing in environment variables.")

    print("\n=== VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    run_tests()
