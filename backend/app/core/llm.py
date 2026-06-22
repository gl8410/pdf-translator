import time
import logging
import requests
from app.core.config import settings

logger = logging.getLogger(__name__)

def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """
    Translates a block of text/markdown using the Qwen3-32B model hosted on SiliconFlow.
    Instructs the LLM to strictly preserve document markup, tables, list structures, and image links.
    """
    if not settings.API_KEY:
        raise ValueError("SiliconFlow API Key (API_KEY) is not set in environment variables.")
        
    headers = {
        "Authorization": f"Bearer {settings.API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Prompt formulation
    system_prompt = (
        "You are an expert translation engine specialized in the clothing and garment industry.\n"
        f"Your task is to translate the provided text/markdown from {source_lang} to {target_lang}.\n"
        "Strictly adhere to the following rules:\n"
        "1. Absolutely preserve all markdown structure, formatting tags, lists, HTML tables, and spacing. "
        "Translate the textual content inside HTML tags, tables, and lists, but keep the tags themselves (such as `<table>`, `<tr>`, `<td>`, `<b>`, etc.) exactly as-is.\n"
        "2. Keep all image syntax (e.g., `![](images/xxx.png)` or HTML images) exactly as-is. DO NOT translate file paths or image filenames.\n"
        "3. Translate garment industry terminology accurately into natural target-language phrasing.\n"
        "4. DO NOT add any conversational introduction, explanation, or notes. Output ONLY the translated content."
    )
    
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        "temperature": 0.1,  # Low temperature for precise translation
    }
    
    max_retries = 3
    retry_delay = 5  # seconds
    
    for attempt in range(max_retries):
        try:
            logger.info(f"Sending LLM translation request (attempt {attempt + 1}/{max_retries})...")
            response = requests.post(settings.LLM_URL, headers=headers, json=payload, timeout=90)
            if response.status_code != 200:
                raise ValueError(f"SiliconFlow API error: HTTP {response.status_code} - {response.text}")
                
            result_json = response.json()
            content = result_json["choices"][0]["message"]["content"]
            return content.strip()
        except Exception as e:
            logger.warning(f"Translation attempt {attempt + 1}/{max_retries} failed: {str(e)}")
            if attempt == max_retries - 1:
                raise e
            time.sleep(retry_delay)


def translate_image_text(image_base64: str, source_lang: str, target_lang: str) -> str:
    """
    Extracts and translates text inside an image using Qwen3-VL-8B-Instruct on SiliconFlow.
    Returns the raw string output (which should be JSON).
    """
    if not settings.API_KEY:
        raise ValueError("SiliconFlow API Key (API_KEY) is not set in environment variables.")
        
    headers = {
        "Authorization": f"Bearer {settings.API_KEY}",
        "Content-Type": "application/json"
    }
    
    system_prompt = (
        "You are an expert translation engine specialized in the clothing and garment industry.\n"
        f"Please extract all text/labels/annotations from this garment tech pack image, and translate them from {source_lang} to {target_lang}.\n"
        "Output the results as a JSON list of objects, each containing 'original' (the text in the image) and 'translated' (its translation) keys.\n"
        "Output ONLY the JSON array, no markdown code block wrapper, no other conversational introduction, explanation, or notes. If there is no text, return []."
    )
    
    payload = {
        "model": "Qwen/Qwen3-VL-8B-Instruct",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": system_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_base64}"
                        }
                    }
                ]
            }
        ],
        "temperature": 0.1,
    }
    
    max_retries = 3
    retry_delay = 5  # seconds
    
    for attempt in range(max_retries):
        try:
            logger.info(f"Sending LLM image translation request (attempt {attempt + 1}/{max_retries})...")
            response = requests.post(settings.LLM_URL, headers=headers, json=payload, timeout=90)
            if response.status_code != 200:
                raise ValueError(f"SiliconFlow API error: HTTP {response.status_code} - {response.text}")
                
            result_json = response.json()
            content = result_json["choices"][0]["message"]["content"]
            return content.strip()
        except Exception as e:
            logger.warning(f"Image translation attempt {attempt + 1}/{max_retries} failed: {str(e)}")
            if attempt == max_retries - 1:
                raise e
            time.sleep(retry_delay)


