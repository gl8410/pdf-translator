import requests
from app.core.config import settings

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
        "1. Absolutely preserve all markdown structure, formatting tags, lists, tables, and spacing.\n"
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
    
    response = requests.post(settings.LLM_URL, headers=headers, json=payload, timeout=90)
    if response.status_code != 200:
        raise ValueError(f"SiliconFlow API error: HTTP {response.status_code} - {response.text}")
        
    result_json = response.json()
    try:
        content = result_json["choices"][0]["message"]["content"]
        return content.strip()
    except (KeyError, IndexError):
        raise ValueError(f"Unexpected response structure from SiliconFlow API: {result_json}")
