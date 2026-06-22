import os
import logging
import markdown
import subprocess
import tempfile
import glob
import json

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

def convert_markdown_to_html_via_pandoc(markdown_content: str) -> str:
    """
    Converts a single block of markdown content into HTML using Pandoc.
    """
    # Write markdown to a temporary file
    with tempfile.NamedTemporaryFile(suffix=".md", delete=False, mode="w", encoding="utf-8") as f_in:
        f_in.write(markdown_content)
        f_in_name = f_in.name
        
    f_out_name = f_in_name + ".html"
    try:
        # Run pandoc
        subprocess.run(
            ["pandoc", f_in_name, "-f", "markdown", "-t", "html", "-o", f_out_name],
            check=True,
            capture_output=True
        )
        with open(f_out_name, "r", encoding="utf-8") as f_out:
            html_content = f_out.read()
        return html_content
    except Exception as e:
        logger.error(f"Pandoc conversion failed: {str(e)}. Falling back to standard markdown package.")
        # Fallback to standard Python markdown module if pandoc fails
        return markdown.markdown(markdown_content, extensions=['tables', 'fenced_code', 'nl2br'])
    finally:
        # Clean up temporary files
        try:
            if os.path.exists(f_in_name):
                os.remove(f_in_name)
            if os.path.exists(f_out_name):
                os.remove(f_out_name)
        except Exception:
            pass

def render_html_to_pdf_via_chrome(html_content: str, output_pdf_path: str, base_dir: str):
    """
    Renders HTML content to a PDF file using headless Google Chrome.
    """
    # Write HTML content to a temporary file in base_dir so relative image paths work!
    html_temp_path = os.path.join(base_dir, "temp_print_layout.html")
    with open(html_temp_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    chrome_path = r"C:\tools\ChromePortable\ChromePortable\App\Google Chrome\chrome.exe"
    
    # Check if Chrome exists, otherwise try standard paths
    if not os.path.exists(chrome_path):
        common_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"
        ]
        for path in common_paths:
            if os.path.exists(path):
                chrome_path = path
                break
                
    logger.info(f"Using browser for PDF rendering: {chrome_path}")
    
    try:
        # Convert local file path to file URL
        file_url = f"file:///{os.path.abspath(html_temp_path).replace(os.sep, '/')}"
        
        args = [
            chrome_path,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            f"--print-to-pdf={os.path.abspath(output_pdf_path)}",
            file_url
        ]
        
        logger.info(f"Running command: {' '.join(args)}")
        result = subprocess.run(args, capture_output=True, check=True, timeout=60)
        logger.info("PDF generated successfully via headless browser!")
    except Exception as e:
        logger.error(f"Browser PDF rendering failed: {str(e)}")
        raise
    finally:
        # Clean up temporary HTML file
        if os.path.exists(html_temp_path):
            try:
                os.remove(html_temp_path)
            except Exception:
                pass

def parse_image_translation_markdown(block_md: str) -> list:
    """
    Parses the details block of image markdown to extract translated text lines.
    """
    if not block_md:
        return []
    lines = []
    in_details = False
    for line in block_md.split('\n'):
        l = line.strip()
        if "<details>" in l:
            in_details = True
            continue
        if "</details>" in l:
            in_details = False
            continue
        if in_details:
            if "<summary>" in l or not l:
                continue
            # Strip markdown markup like ' * ' or ' - ' or trailing '\' or ';'
            clean = l.lstrip('-').lstrip('*').lstrip('•').strip().rstrip('\\').rstrip().rstrip(';').strip()
            if clean:
                lines.append(clean)
    return lines

def get_mapped_index(block, blk_type, content_data):
    """
    Robustly maps layout blocks to corresponding content elements based on image filename,
    bounding box Intersection-over-Union (IoU), or original index as fallback.
    """
    # 1. Try mapping by image path
    img_paths = []
    def search_dict(d):
        if isinstance(d, dict):
            for k, v in d.items():
                if k in ['image_path', 'img_path', 'img_src'] and isinstance(v, str):
                    img_paths.append(os.path.basename(v))
                elif isinstance(v, (dict, list)):
                    search_dict(v)
        elif isinstance(d, list):
            for item in d:
                search_dict(item)
    search_dict(block)
    
    if img_paths:
        for k, c_blk in enumerate(content_data):
            c_img_path = c_blk.get("img_path")
            if c_img_path and isinstance(c_img_path, str):
                c_basename = os.path.basename(c_img_path)
                if any(img_name == c_basename or img_name in c_basename or c_basename in img_name for img_name in img_paths):
                    return k
                    
    # 2. Try mapping by Bounding Box Overlap (IoU)
    bbox = block.get("bbox")
    if bbox and len(bbox) == 4:
        best_iou = -1
        best_idx = -1
        for k, c_blk in enumerate(content_data):
            c_type = c_blk.get("type", "")
            type_matches = False
            if blk_type == c_type:
                type_matches = True
            elif blk_type == "image" and c_type in ["image", "text_image"]:
                type_matches = True
            elif blk_type == "table" and c_type == "table":
                type_matches = True
                
            if not type_matches:
                continue
                
            c_bbox = c_blk.get("bbox")
            if c_bbox and len(c_bbox) == 4:
                x_left = max(bbox[0], c_bbox[0])
                y_top = max(bbox[1], c_bbox[1])
                x_right = min(bbox[2], c_bbox[2])
                y_bottom = min(bbox[3], c_bbox[3])
                
                if x_right > x_left and y_bottom > y_top:
                    intersection_area = (x_right - x_left) * (y_bottom - y_top)
                    bb1_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                    bb2_area = (c_bbox[2] - c_bbox[0]) * (c_bbox[3] - c_bbox[1])
                    union_area = bb1_area + bb2_area - intersection_area
                    iou = intersection_area / union_area if union_area > 0 else 0
                    if iou > best_iou:
                        best_iou = iou
                        best_idx = k
        if best_iou > 0.1:
            return best_idx
            
    # 3. Fallback to original block index
    return block.get("index")

def generate_pdf_from_markdown(markdown_content: str, output_pdf_path: str, base_dir: str):
    """
    Converts Markdown content with embedded images into a layout-preserved PDF.
    Resolves relative image paths against base_dir.
    """
    # Premium Tech Pack Layout Styling Sheet
    css_style = """
    body {
        margin: 0;
        padding: 0;
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
        color: #1e293b;
        line-height: 1.6;
        font-size: 10.5pt;
    }
    
    .pdf-page {
        position: relative;
        background-color: white;
        overflow: hidden;
        margin: 0 auto;
        page-break-after: always;
        page-break-inside: avoid;
        box-sizing: border-box;
    }
    
    @media print {
        body {
            background-color: white;
        }
        .pdf-page {
            margin: 0;
            border: none;
        }
    }
    
    .pdf-block {
        position: absolute;
        box-sizing: border-box;
        overflow: visible;
    }
    
    .pdf-block table {
        width: 100%;
        height: 100%;
        border-collapse: collapse;
        font-size: 4.5pt;
        line-height: 1.0;
        color: #1e293b;
        margin: 0;
    }
    
    .pdf-block th, .pdf-block td {
        border: 1px solid #cbd5e1;
        padding: 0.5px 1.5px;
    }
    
    .pdf-block th {
        background-color: #f8fafc;
        font-weight: 600;
        text-align: left;
    }
    
    .pdf-block img {
        max-width: 100%;
        max-height: 100%;
        object-fit: contain;
        display: block;
        margin: 0 auto;
    }
    
    .pdf-block p, .pdf-block h1, .pdf-block h2, .pdf-block h3, .pdf-block h4, .pdf-block ul, .pdf-block ol {
        margin: 0 0 4px 0;
        padding: 0;
    }
    
    .pdf-block ul, .pdf-block ol {
        padding-left: 12px;
    }

    /* Premium image translation overlay layout styling */
    .image-container {
        display: flex;
        flex-direction: row;
        width: 100%;
        height: 100%;
        align-items: center;
        justify-content: space-between;
        box-sizing: border-box;
    }
    .image-container.portrait {
        flex-direction: column;
    }
    .pdf-block .image-main {
        max-width: 65% !important;
        max-height: 100% !important;
        object-fit: contain;
        display: block;
        margin: 0 auto;
    }
    .pdf-block .image-container.portrait .image-main {
        max-width: 100% !important;
        max-height: 65% !important;
    }
    .image-legend-card {
        width: 33%;
        height: 100%;
        box-sizing: border-box;
        border: 1px solid #cbd5e1;
        background: #f8fafc;
        border-radius: 4px;
        padding: 6px;
        font-size: 7.2pt;
        color: #334155;
        overflow-y: auto;
    }
    .image-container.portrait .image-legend-card {
        width: 100%;
        height: 32%;
        margin-top: 2%;
    }
    .image-legend-title {
        font-weight: 700;
        color: #0f172a;
        border-bottom: 1px solid #cbd5e1;
        padding-bottom: 3px;
        margin-bottom: 4px;
    }
    .image-legend-list {
        margin: 0;
        padding-left: 10px;
    }
    .image-legend-item {
        margin-bottom: 2px;
        line-height: 1.25;
    }
    """

    # Check if MinerU layout metadata files are present in base_dir
    layout_path = os.path.join(base_dir, "layout.json")
    content_list_files = glob.glob(os.path.join(base_dir, "*_content_list.json"))
    md_files = glob.glob(os.path.join(base_dir, "*.md"))
    
    if os.path.exists(layout_path) and content_list_files and md_files:
        content_path = content_list_files[0]
        original_md_path = md_files[0]
        
        try:
            logger.info("MinerU layout metadata found. Reconstructing layout-preserved HTML...")
            with open(layout_path, "r", encoding="utf-8") as f:
                layout_data = json.load(f)
            with open(content_path, "r", encoding="utf-8") as f:
                content_data = json.load(f)
            with open(original_md_path, "r", encoding="utf-8") as f:
                original_markdown = f.read()
                
            orig_blocks = [b.strip() for b in original_markdown.split("\n\n") if b.strip()]
            trans_blocks = [b.strip() for b in markdown_content.split("\n\n") if b.strip()]
            
            # Align each layout content block to the original & translated markdown blocks
            match_indices = []
            last_match = 0
            for c_idx, c_blk in enumerate(content_data):
                blk_type = c_blk.get("type", "")
                img_path = c_blk.get("img_path", "")
                
                found_idx = -1
                for m_idx in range(last_match, len(orig_blocks)):
                    ob = orig_blocks[m_idx]
                    if blk_type == "table" and ("<table" in ob or "|" in ob):
                        found_idx = m_idx
                        break
                    elif blk_type == "image" and img_path and (img_path in ob):
                        found_idx = m_idx
                        break
                    elif blk_type in ["text", "paragraph", "heading"] and c_blk.get("content") and (c_blk.get("content")[:50] in ob or ob[:50] in c_blk.get("content")):
                        found_idx = m_idx
                        break
                        
                if found_idx == -1:
                    for m_idx in range(len(orig_blocks)):
                        ob = orig_blocks[m_idx]
                        if blk_type == "table" and ("<table" in ob or "|" in ob):
                            found_idx = m_idx
                            break
                        elif blk_type == "image" and img_path and (img_path in ob):
                            found_idx = m_idx
                            break
                            
                if found_idx != -1:
                    match_indices.append(found_idx)
                    last_match = found_idx + 1
                else:
                    match_indices.append(last_match)
                    
            # Map translated markdown to content blocks
            translated_blocks_content = []
            for i in range(len(content_data)):
                start = match_indices[i]
                end = match_indices[i+1] if i + 1 < len(content_data) else len(orig_blocks)
                
                start = min(max(0, start), len(trans_blocks))
                end = min(max(start, end), len(trans_blocks))
                
                if i == 0:
                    blk_md = "\n\n".join(trans_blocks[0:end])
                else:
                    blk_md = "\n\n".join(trans_blocks[start:end])
                    
                if not blk_md.strip() and start < len(trans_blocks):
                    blk_md = trans_blocks[start]
                    
                translated_blocks_content.append(blk_md)
                
            # Reconstruct HTML pages
            html_pages = []
            for page in layout_data.get("pdf_info", []):
                p_width, p_height = page.get("page_size", [595, 842])
                page_style = f"width: {p_width}px; height: {p_height}px;"
                page_html = f'<div class="pdf-page" style="{page_style}">'
                
                para_blocks = page.get("para_blocks", [])
                for block in para_blocks:
                    bbox = block.get("bbox")
                    blk_type = block.get("type", "")
                    
                    if not bbox or len(bbox) != 4:
                        continue
                        
                    # Map the block using our new robust mapping logic!
                    idx = get_mapped_index(block, blk_type, content_data)
                    
                    x0, y0, x1, y1 = bbox
                    left = x0
                    top = y0
                    w = x1 - x0
                    h = y1 - y0
                    
                    block_md = ""
                    if idx is not None and idx < len(translated_blocks_content):
                        block_md = translated_blocks_content[idx]
                    else:
                        if idx is not None and idx < len(content_data):
                            block_md = content_data[idx].get("content") or content_data[idx].get("table_body") or ""
                            
                    block_html = convert_markdown_to_html_via_pandoc(block_md)
                    
                    if blk_type == "image":
                        img_src = ""
                        if idx is not None and idx < len(content_data):
                            img_src = content_data[idx].get("img_path", "")
                        if img_src:
                            # Parse translated text details if present in block_md
                            translation_lines = parse_image_translation_markdown(block_md)
                            if translation_lines:
                                # Determine layout orientation based on aspect ratio of the bounding box
                                aspect_class = "landscape" if w > h else "portrait"
                                
                                # Render the image alongside its translation legend card
                                legend_items = "".join(f'<li class="image-legend-item">{line}</li>' for line in translation_lines)
                                block_html = f"""
                                <div class="image-container {aspect_class}">
                                    <img src="{img_src}" class="image-main" alt="design image" />
                                    <div class="image-legend-card">
                                        <div class="image-legend-title">图内文字翻译 / Annotation</div>
                                        <ul class="image-legend-list">
                                            {legend_items}
                                        </ul>
                                    </div>
                                </div>
                                """
                            else:
                                block_html = f'<img src="{img_src}" class="image-main" style="max-width:100%; max-height:100%; width:auto; height:auto;" alt="design image" />'
                            
                    page_html += f'\n    <div class="pdf-block {blk_type}" style="left: {left}px; top: {top}px; width: {w}px; height: {h}px;">'
                    page_html += f'\n        {block_html}'
                    page_html += f'\n    </div>'
                    
                page_html += '\n</div>'
                html_pages.append(page_html)
                
            # Prepare print CSS
            first_page = layout_data.get("pdf_info", [{}])[0]
            first_size = first_page.get("page_size", [595, 842])
            page_w, page_h = first_size
            print_css = f"""
            @page {{
                size: {page_w}px {page_h}px;
                margin: 0;
            }}
            """
            
            full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Translated Tech Pack</title>
    <style>
        {print_css}
        {css_style}
    </style>
</head>
<body>
    {"".join(html_pages)}
</body>
</html>
"""
            
            # Print HTML to PDF
            if WEASYPRINT_AVAILABLE:
                try:
                    logger.info("Compiling PDF with WeasyPrint...")
                    HTML(string=full_html, base_url=base_dir).write_pdf(output_pdf_path)
                    return
                except Exception as e:
                    logger.error(f"WeasyPrint high-fidelity rendering failed: {str(e)}. Trying browser fallback.")
            
            # Fallback to headless Chrome/Edge
            try:
                render_html_to_pdf_via_chrome(full_html, output_pdf_path, base_dir)
                return
            except Exception as e:
                logger.error(f"Browser rendering failed: {str(e)}. Falling back to standard markdown generator.")
                
        except Exception as e:
            logger.error(f"High-fidelity layout reconstruction failed: {str(e)}. Falling back to standard markdown generator.", exc_info=True)
            
    # Standard fallback logic (non-layout preserved)
    logger.info("Running standard markdown-to-pdf fallback...")
    
    # Convert Markdown to HTML
    html_body = convert_markdown_to_html_via_pandoc(markdown_content)
    
    # Premium Tech Pack Layout Styling Sheet (Standard style)
    standard_css_style = """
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
        {standard_css_style}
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
            logger.error(f"WeasyPrint rendering failed: {str(e)}. Trying browser fallback.")
            
    # Try browser fallback for standard HTML
    try:
        render_html_to_pdf_via_chrome(full_html, output_pdf_path, base_dir)
        return
    except Exception as e:
        logger.error(f"Browser standard rendering failed: {str(e)}. Using dummy generator.")

    # Last resort fallback/Dummy PDF file generation
    logger.info("Generating text-based fallback PDF...")
    with open(output_pdf_path, 'wb') as f:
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
