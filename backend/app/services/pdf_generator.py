import os
import logging
import markdown

logger = logging.getLogger(__name__)

# Attempt to load WeasyPrint
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except Exception as e:
    WEASYPRINT_AVAILABLE = False
    logger.warning(
        f"WeasyPrint could not be initialized (likely missing system Pango/Cairo libraries). "
        f"A dummy/text-based fallback will be used on this host. Details: {str(e)}"
    )

def generate_pdf_from_markdown(markdown_content: str, output_pdf_path: str, base_dir: str):
    """
    Converts Markdown content with embedded images into a layout-preserved PDF.
    Resolves relative image paths against base_dir.
    """
    # Convert Markdown to HTML
    html_body = markdown.markdown(
        markdown_content,
        extensions=['tables', 'fenced_code', 'nl2br']
    )
    
    # Premium Tech Pack Layout Styling Sheet
    css_style = """
    @page {
        size: A4;
        margin: 20mm;
        @bottom-right {
            content: counter(page) " / " counter(pages);
            font-family: 'Inter', system-ui, sans-serif;
            font-size: 8pt;
            color: #64748b;
        }
        @bottom-left {
            content: "Garment Tech Pack Translation";
            font-family: 'Inter', system-ui, sans-serif;
            font-size: 8pt;
            color: #64748b;
        }
    }
    
    body {
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
        color: #1e293b;
        line-height: 1.6;
        font-size: 10.5pt;
    }
    
    h1 {
        font-size: 22pt;
        color: #0f172a;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 8px;
        margin-top: 0;
        margin-bottom: 20px;
    }
    
    h2 {
        font-size: 15pt;
        color: #1e293b;
        margin-top: 24px;
        margin-bottom: 12px;
        border-bottom: 1px solid #f1f5f9;
        padding-bottom: 4px;
        page-break-after: avoid;
    }
    
    h3 {
        font-size: 12pt;
        color: #334155;
        margin-top: 16px;
        margin-bottom: 8px;
        page-break-after: avoid;
    }
    
    p {
        margin-top: 0;
        margin-bottom: 12px;
    }
    
    table {
        width: 100%;
        border-collapse: collapse;
        margin-top: 16px;
        margin-bottom: 24px;
        font-size: 9pt;
        page-break-inside: avoid;
    }
    
    th {
        background-color: #f8fafc;
        color: #1e293b;
        font-weight: 600;
        text-align: left;
        border: 1px solid #cbd5e1;
        padding: 8px 10px;
    }
    
    td {
        border: 1px solid #e2e8f0;
        padding: 8px 10px;
        color: #334155;
    }
    
    tr:nth-child(even) {
        background-color: #f8fafc;
    }
    
    img {
        max-width: 100%;
        max-height: 120mm;
        display: block;
        margin: 20px auto;
        border-radius: 4px;
        page-break-inside: avoid;
    }
    
    ul, ol {
        margin-top: 0;
        margin-bottom: 16px;
        padding-left: 20px;
    }
    
    li {
        margin-bottom: 6px;
    }
    """
    
    full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Translated Tech Pack</title>
    <style>
        {css_style}
    </style>
</head>
<body>
    {html_body}
</body>
</html>
"""
    
    if WEASYPRINT_AVAILABLE:
        try:
            logger.info("Compiling PDF with WeasyPrint...")
            HTML(string=full_html, base_url=base_dir).write_pdf(output_pdf_path)
            return
        except Exception as e:
            logger.error(f"WeasyPrint rendering failed: {str(e)}. Falling back to dummy generator.")
            
    # Fallback/Dummy PDF file generation
    logger.info("Generating text-based fallback PDF...")
    with open(output_pdf_path, 'wb') as f:
        # Just write a simple PDF-like bytes content or plain text representing the generated page.
        # Since this is a fallback for local dev when WeasyPrint is missing system libraries,
        # we write a valid basic pdf structure containing the translated markdown text.
        dummy_content = (
            f"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            f"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R >>\nendobj\n"
            f"4 0 obj\n<< /Length {len(markdown_content)} >>\nstream\n"
            f"BT\n/F1 12 Tf\n50 800 Td\n(WeasyPrint was not available. Here is the translated Markdown content:) Tj\n"
            f"0 -20 Td\n({markdown_content[:200].replace('(', '\\(').replace(')', '\\)')}) Tj\nET\nendstream\nendobj\n"
            f"xref\n0 5\n0000000000 65535 f\n0000000009 00000 n\n0000000056 00000 n\n0000000111 00000 n\n0000000201 00000 n\ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n320\n%%EOF"
        )
        f.write(dummy_content.encode("utf-8", errors="ignore"))
