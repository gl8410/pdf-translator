import os
import time
import zipfile
import io
import requests
from typing import List, Dict, Optional, Tuple, Callable
from app.core.config import settings

class MinerUService:
    """Service for interacting with MinerU API (v4)"""
    
    POLL_INTERVAL = 5  # seconds
    MAX_POLL_ATTEMPTS = 180  # 15 minutes max
    
    def __init__(self):
        self.api_key = settings.MINERU_KEY
        self.base_url = settings.MINERU_URL
        if not self.api_key:
            raise ValueError("MinerU API Key (Mineru_KEY) is not set in environment variables")
            
    def _get_headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
    def request_upload_urls(
        self, 
        files: List[Dict[str, str]], 
        model_version: str = "vlm"
    ) -> Tuple[str, List[str]]:
        """
        Request upload URLs for batch processing.
        Returns (batch_id, file_urls).
        """
        url = f"{self.base_url}/file-urls/batch"
        payload = {
            "files": files,
            "model_version": model_version,
            "enable_formula": True,
            "enable_table": True,
            "language": "ch"
        }
        
        response = requests.post(url, headers=self._get_headers(), json=payload, timeout=30)
        if response.status_code != 200:
            raise ValueError(f"MinerU Request URLs failed: HTTP {response.status_code} - {response.text}")
            
        result = response.json()
        if result.get("code") != 0:
            raise ValueError(f"MinerU API Error: {result.get('msg', 'Unknown error')}")
            
        data = result.get("data", {})
        batch_id = data.get("batch_id")
        file_urls = data.get("file_urls", [])
        
        if not batch_id or not file_urls:
            raise ValueError("Failed to retrieve valid batch ID or upload URLs from MinerU")
            
        return batch_id, file_urls
        
    def upload_file_to_url(self, file_content: bytes, upload_url: str):
        """PUT binary payload directly to the pre-signed AWS S3 URL."""
        # Note: Content-Type headers must NOT be present for S3 pre-signed upload
        response = requests.put(upload_url, data=file_content, timeout=300)
        if response.status_code != 200:
            raise ValueError(f"Failed to upload file to S3: HTTP {response.status_code}")
            
    def poll_batch_results(
        self, 
        batch_id: str,
        progress_callback: Optional[Callable[[str, int], None]] = None
    ) -> List[Dict]:
        """
        Poll MinerU API for batch extraction results.
        Runs progress_callback(state, progress_percent) when state updates.
        """
        url = f"{self.base_url}/extract-results/batch/{batch_id}"
        
        for attempt in range(self.MAX_POLL_ATTEMPTS):
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            if response.status_code != 200:
                raise ValueError(f"MinerU Poll failed: HTTP {response.status_code} - {response.text}")
                
            result = response.json()
            if result.get("code") != 0:
                raise ValueError(f"MinerU Poll API Error: {result.get('msg', 'Unknown error')}")
                
            data = result.get("data", {})
            extract_results = data.get("extract_result", [])
            
            if not extract_results:
                time.sleep(self.POLL_INTERVAL)
                continue
                
            # Check execution statuses
            all_complete = True
            for file_result in extract_results:
                state = file_result.get("state", "")
                progress_info = file_result.get("extract_progress", {})
                
                # Report progress if callback is set
                # MinerU progress looks like: {"total_pages": 5, "parsed_pages": 2}
                if progress_callback:
                    total = progress_info.get("total_pages", 1)
                    parsed = progress_info.get("parsed_pages", 0)
                    percent = int((parsed / max(total, 1)) * 100)
                    progress_callback(state, percent)
                    
                if state in ["pending", "running", "converting", "waiting-file"]:
                    all_complete = False
                    break
                    
            if all_complete:
                return extract_results
                
            time.sleep(self.POLL_INTERVAL)
            
        raise TimeoutError("MinerU document parsing timed out after 15 minutes")

    def download_and_extract_zip(self, zip_url: str, extract_to: str) -> Tuple[str, str]:
        """
        Downloads result ZIP file and extracts it to extract_to.
        Returns the absolute paths of the main (.md) file and layout (.json) file.
        """
        response = requests.get(zip_url, timeout=300)
        if response.status_code != 200:
            raise ValueError(f"Failed to download MinerU output ZIP: HTTP {response.status_code}")
            
        zip_content = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_content, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
            
            # Find the markdown and JSON files
            md_files = [f for f in zip_ref.namelist() if f.endswith('.md')]
            json_files = [f for f in zip_ref.namelist() if f.endswith('.json') and 'middle' not in f]
            
            if not md_files:
                raise ValueError("No markdown file found in MinerU output zip")
                
            md_path = os.path.join(extract_to, md_files[0])
            json_path = os.path.join(extract_to, json_files[0]) if json_files else ""
            
            return md_path, json_path
