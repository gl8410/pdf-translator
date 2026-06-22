import json
import logging
from typing import List, Dict
from app.core.llm import translate_text

logger = logging.getLogger(__name__)

class MarkdownTranslator:
    """Service to split, translate, and re-compile markdown files using LLM."""
    
    def __init__(self, max_chunk_size: int = 2000):
        self.max_chunk_size = max_chunk_size

    def split_markdown(self, markdown_content: str) -> List[str]:
        """
        Splits markdown text into chunks without breaking tables or paragraphs.
        """
        paragraphs = markdown_content.split("\n\n")
        chunks = []
        current_chunk = []
        current_size = 0
        
        for p in paragraphs:
            p_len = len(p)
            # If a paragraph is extremely long, it becomes its own chunk
            if current_size + p_len > self.max_chunk_size and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = [p]
                current_size = p_len
            else:
                current_chunk.append(p)
                current_size += p_len + 2
                
        if current_chunk:
            chunks.append("\n\n".join(current_chunk))
            
        return chunks

    def translate_markdown(self, markdown_content: str, source_lang: str, target_lang: str, on_progress = None) -> str:
        """
        Splits, translates and reassembles markdown file content.
        """
        chunks = self.split_markdown(markdown_content)
        translated_chunks = []
        total_chunks = len(chunks)
        
        for idx, chunk in enumerate(chunks):
            logger.info(f"Translating chunk {idx + 1}/{total_chunks}")
            if on_progress:
                try:
                    on_progress(idx, total_chunks)
                except Exception as pe:
                    logger.error(f"Error in translation progress callback: {str(pe)}")
            try:
                translated_chunk = translate_text(chunk, source_lang, target_lang)
                translated_chunks.append(translated_chunk)
            except Exception as e:
                logger.error(f"Error translating chunk {idx}: {str(e)}")
                # Fallback to original chunk to prevent loss of content
                translated_chunks.append(chunk)
                
        if on_progress:
            try:
                on_progress(total_chunks, total_chunks)
            except Exception as pe:
                logger.error(f"Error in translation progress callback: {str(pe)}")
                
        return "\n\n".join(translated_chunks)

    def create_structured_json(
        self, 
        original_md: str, 
        translated_md: str, 
        source_lang: str, 
        target_lang: str,
        filename: str
    ) -> Dict:
        """
        Generates a structured JSON representations of the tech pack translation
        containing side-by-side blocks for easy database integration or downstream usage.
        """
        orig_blocks = original_md.split("\n\n")
        trans_blocks = translated_md.split("\n\n")
        
        blocks_data = []
        # Zip blocks together (best effort alignment)
        for idx in range(max(len(orig_blocks), len(trans_blocks))):
            orig = orig_blocks[idx] if idx < len(orig_blocks) else ""
            trans = trans_blocks[idx] if idx < len(trans_blocks) else ""
            
            # Simple heuristic to identify block types (e.g. Table, Heading, Paragraph)
            block_type = "paragraph"
            if orig.startswith("#"):
                block_type = "heading"
            elif "|" in orig and "-" in orig:
                block_type = "table"
            elif orig.strip().startswith("-") or orig.strip().startswith("*"):
                block_type = "list"
            elif orig.strip().startswith("!"):
                block_type = "image"
                
            blocks_data.append({
                "block_index": idx,
                "type": block_type,
                "original": orig,
                "translated": trans
            })
            
        return {
            "filename": filename,
            "source_language": source_lang,
            "target_language": target_lang,
            "translated_markdown": translated_md,
            "blocks": blocks_data
        }

    def translate_images_in_markdown(
        self,
        markdown_content: str,
        extracted_assets_dir: str,
        source_lang: str,
        target_lang: str
    ) -> str:
        """
        Finds all image links in the markdown content, extracts their text using VLM,
        translates the text, and appends a <details> block to each image block.
        """
        import re
        import os
        import base64
        import json
        from app.core.llm import translate_image_text
        
        # Regex to find markdown images like ![](images/image_0.png) or similar
        image_pattern = re.compile(r'(!\[.*?\]\((.*?)\))')
        
        matches = image_pattern.findall(markdown_content)
        if not matches:
            logger.info("No images found in markdown content to translate.")
            return markdown_content
            
        modified_markdown = markdown_content
        
        for full_match, img_path in matches:
            # Resolve image path
            abs_img_path = os.path.join(extracted_assets_dir, img_path)
            if not os.path.exists(abs_img_path):
                logger.warning(f"Image file not found: {abs_img_path}")
                continue
                
            # Process only valid image formats
            ext = os.path.splitext(img_path)[1].lower()
            if ext not in ['.png', '.jpg', '.jpeg', '.webp']:
                continue
                
            try:
                logger.info(f"Extracting and translating text from image: {img_path}")
                with open(abs_img_path, "rb") as img_file:
                    image_base64 = base64.b64encode(img_file.read()).decode('utf-8')
                    
                raw_json = translate_image_text(image_base64, source_lang, target_lang)
                
                # Parse JSON output
                # Strip markdown code blocks if any
                clean_json = raw_json.strip()
                if clean_json.startswith("```"):
                    # Find the first [ and last ]
                    start_idx = clean_json.find("[")
                    end_idx = clean_json.rfind("]")
                    if start_idx != -1 and end_idx != -1:
                        clean_json = clean_json[start_idx:end_idx+1]
                
                translations = json.loads(clean_json)
                if not isinstance(translations, list):
                    logger.warning(f"VLM response is not a JSON list: {raw_json}")
                    continue
                    
                # Format translations into <details> block
                # Only include lines where the translation actually changes something or if it's non-empty
                valid_lines = []
                has_actual_translation = False
                for item in translations:
                    orig = item.get("original", "").strip()
                    trans = item.get("translated", "").strip()
                    if orig:
                        valid_lines.append(f"* {orig}: {trans}")
                        if orig.lower() != trans.lower():
                            has_actual_translation = True
                            
                # If there is no text or no translation difference, we can skip
                if not valid_lines or not has_actual_translation:
                    logger.info(f"No translated text needed for image: {img_path}")
                    continue
                    
                # Build <details> block
                # Note: Separated by a single newline \n to keep it inside the same block
                details_block = "\n<details>\n<summary>图内文字翻译 / Image Translation</summary>\n"
                details_block += "\n".join(valid_lines)
                details_block += "\n</details>"
                
                # Replace the original image match with the image + details
                modified_markdown = modified_markdown.replace(full_match, f"{full_match}{details_block}")
                logger.info(f"Successfully added image translation to markdown for {img_path}")
                
            except Exception as e:
                logger.error(f"Failed to translate image {img_path}: {str(e)}")
                # Just continue to next image
                
        return modified_markdown

