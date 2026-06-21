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
