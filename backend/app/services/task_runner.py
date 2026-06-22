import os
import uuid
import tempfile
import logging
from datetime import datetime
from PIL import Image
import io
import json

from sqlmodel import Session
from app.core.db import engine
from app.models.task import Task
from app.core.minio import get_object_content, upload_file_to_minio
from app.services.mineru import MinerUService
from app.services.translator import MarkdownTranslator
from app.services.pdf_generator import generate_pdf_from_markdown

logger = logging.getLogger(__name__)

def update_task_progress(task_id: uuid.UUID, status: str, progress: float, error_msg: str = None, **kwargs):
    """Utility function to update task status in database."""
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if task:
            task.status = status
            task.progress = round(progress, 1)
            task.updated_at = datetime.utcnow()
            if error_msg:
                task.error_message = error_msg
            for key, val in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, val)
            session.add(task)
            session.commit()
            session.refresh(task)
            return task
    return None

def process_translation_task(task_id: uuid.UUID):
    """
    Background worker function running the end-to-end Tech Pack translation pipeline.
    """
    logger.info(f"Starting translation process for task: {task_id}")
    
    # 1. Fetch task details
    with Session(engine) as session:
        task = session.get(Task, task_id)
        if not task:
            logger.error(f"Task {task_id} not found in DB")
            return
        filename = task.filename
        raw_key = task.raw_file_key
        source_lang = task.source_lang
        target_lang = task.target_lang
        
    try:
        # Create temp folder for downloads and extraction
        with tempfile.TemporaryDirectory() as tmp_dir:
            # 2. Download original file from MinIO
            logger.info(f"Downloading raw file from MinIO: {raw_key}")
            raw_bytes = get_object_content(raw_key)
            
            # Check file type
            file_ext = os.path.splitext(filename)[1].lower()
            upload_filepath = None
            
            # Convert images (.png, .jpg, .jpeg) to PDF
            if file_ext in [".png", ".jpg", ".jpeg"]:
                logger.info("Uploaded file is an image. Converting to PDF...")
                update_task_progress(
                    task_id, 
                    "CONVERTING", 
                    5.0,
                    stage="file uploaed",
                    status_detail="检测到上传文件为图片，正在转换为PDF规格设计图...",
                    estimated_time_remaining="115s"
                )
                
                img = Image.open(io.BytesIO(raw_bytes))
                if img.mode != "RGB":
                    img = img.convert("RGB")
                    
                pdf_bytes_io = io.BytesIO()
                img.save(pdf_bytes_io, format="PDF")
                pdf_bytes = pdf_bytes_io.getvalue()
                
                # Write to temp pdf file
                upload_filepath = os.path.join(tmp_dir, "image_converted.pdf")
                with open(upload_filepath, "wb") as f:
                    f.write(pdf_bytes)
                file_to_parse_name = "converted.pdf"
                file_to_parse_content = pdf_bytes
            else:
                # Standard PDF
                logger.info("Uploaded file is a PDF. Initializing parsing pipeline...")
                update_task_progress(
                    task_id, 
                    "CONVERTING", 
                    5.0,
                    stage="file uploaed",
                    status_detail="检测到上传文件为PDF，正在初始化分析管线...",
                    estimated_time_remaining="115s"
                )
                upload_filepath = os.path.join(tmp_dir, filename)
                with open(upload_filepath, "wb") as f:
                    f.write(raw_bytes)
                file_to_parse_name = filename
                file_to_parse_content = raw_bytes

            # 3. Submit to MinerU
            logger.info("Submitting document to MinerU PDF engine...")
            update_task_progress(
                task_id, 
                "MINERU_SUBMITTED", 
                10.0,
                stage="file uploaed",
                status_detail="已成功提交解析任务至 MinerU 引擎，准备接收数据排版分析...",
                estimated_time_remaining="110s"
            )
            
            mineru = MinerUService()
            files_payload = [{"name": file_to_parse_name}]
            batch_id, file_urls = mineru.request_upload_urls(files_payload)
            
            # Upload to MinerU signed URL
            logger.info("Uploading file to MinerU S3 URL...")
            mineru.upload_file_to_url(file_to_parse_content, file_urls[0])
            
            # Define callback for live progress parsing
            def mineru_progress_callback(state: str, percent: int):
                # MinerU parsing is mapped to 15% - 70% of total progress
                total_progress = 10.0 + (percent * 0.6)
                
                # Dynamic estimated remaining time
                rem_sec = max(10, int((100 - percent) * 0.8))
                
                state_cn = {
                    "running": "正在提取图片与解析表格 layout",
                    "parse": "正在分析 PDF 页面文本和公式",
                    "doing": "OCR 及文本排版并行提取中",
                    "done": "解析排版完成",
                    "failed": "解析失败"
                }.get(state.lower(), f"引擎状态: {state}")
                
                update_task_progress(
                    task_id, 
                    "MINERU_PARSING", 
                    total_progress,
                    stage="file phased",
                    status_detail=f"MinerU 排版解析中: {state_cn} ({percent}%)",
                    estimated_time_remaining=f"{rem_sec}s"
                )
                logger.info(f"MinerU parsing progress for {task_id}: {state} ({percent}%)")

            # Poll for results
            logger.info("Waiting for MinerU to complete extraction...")
            extract_results = mineru.poll_batch_results(batch_id, mineru_progress_callback)
            
            result = extract_results[0]
            if result.get("state") != "done":
                raise ValueError(f"MinerU extraction failed: {result.get('err_msg', 'Unknown extraction error')}")
                
            zip_url = result.get("full_zip_url")
            pages_count = result.get("extract_progress", {}).get("total_pages", 1)
            
            if not zip_url:
                raise ValueError("MinerU response did not return zip download URL")
                
            # 4. Download and Extract ZIP
            logger.info("Downloading and extracting parsed assets zip...")
            update_task_progress(
                task_id, 
                "MINERU_DONE", 
                72.0, 
                pages_count=pages_count,
                stage="file phased",
                status_detail="排版解析已完成，正在解压排版素材及高清切图...",
                estimated_time_remaining="45s"
            )
            
            extracted_assets_dir = os.path.join(tmp_dir, "extracted")
            os.makedirs(extracted_assets_dir, exist_ok=True)
            
            md_file_path, json_file_path = mineru.download_and_extract_zip(zip_url, extracted_assets_dir)
            
            with open(md_file_path, "r", encoding="utf-8") as f:
                original_markdown = f.read()
                
            # 5. Translate via SiliconFlow LLM
            logger.info("Translating document text via SiliconFlow Qwen3-32B...")
            update_task_progress(
                task_id, 
                "TRANSLATING", 
                75.0,
                stage="file translated",
                status_detail="正在初始化 SiliconFlow Qwen3-32B 大模型翻译管线...",
                estimated_time_remaining="35s"
            )
            
            def translate_progress_callback(chunk_idx: int, total_chunks: int):
                percent = int((chunk_idx / total_chunks) * 100) if total_chunks > 0 else 0
                progress_val = 75.0 + (chunk_idx / total_chunks) * 15.0 if total_chunks > 0 else 75.0
                rem_sec = max(5, int((total_chunks - chunk_idx) * 4))
                update_task_progress(
                    task_id,
                    "TRANSLATING",
                    progress_val,
                    stage="file translated",
                    status_detail=f"AI 智能翻译中: 正在翻译第 {chunk_idx + 1}/{total_chunks} 块段落 ({percent}%)",
                    estimated_time_remaining=f"{rem_sec}s"
                )
                logger.info(f"Translation progress for {task_id}: {chunk_idx + 1}/{total_chunks} ({percent}%)")
            
            translator = MarkdownTranslator()
            translated_markdown = translator.translate_markdown(
                original_markdown, 
                source_lang, 
                target_lang, 
                on_progress=translate_progress_callback
            )
            
            update_task_progress(
                task_id, 
                "TRANSLATING", 
                90.0,
                stage="file translated",
                status_detail="行业术语级翻译已全部完成，正在对设计图内标签进行智能识别与翻译...",
                estimated_time_remaining="15s"
            )
            
            try:
                translated_markdown = translator.translate_images_in_markdown(
                    translated_markdown,
                    extracted_assets_dir,
                    source_lang,
                    target_lang
                )
            except Exception as img_err:
                logger.error(f"Image translation failed for task {task_id}: {str(img_err)}", exc_info=True)
                
            update_task_progress(
                task_id, 
                "TRANSLATING", 
                93.0,
                stage="file translated",
                status_detail="设计图翻译完成，准备重组文档布局...",
                estimated_time_remaining="8s"
            )
            
            # 6. Re-generate PDF via WeasyPrint
            logger.info("Re-rendering layout-preserved PDF...")
            update_task_progress(
                task_id, 
                "GENERATING_PDF", 
                95.0,
                stage="file re-render",
                status_detail="正在利用 WeasyPrint 恢复布局，重新渲染并合成 PDF 文档...",
                estimated_time_remaining="10s"
            )
            
            out_pdf_path = os.path.join(tmp_dir, "translated.pdf")
            generate_pdf_from_markdown(translated_markdown, out_pdf_path, extracted_assets_dir)
            
            # Create translated JSON file
            translated_json = translator.create_structured_json(
                original_md=original_markdown,
                translated_md=translated_markdown,
                source_lang=source_lang,
                target_lang=target_lang,
                filename=filename
            )
            
            # Save files to bytes to upload
            with open(out_pdf_path, "rb") as f:
                pdf_output_bytes = f.read()
                
            md_output_bytes = translated_markdown.encode("utf-8")
            json_output_bytes = json.dumps(translated_json, ensure_ascii=False, indent=2).encode("utf-8")
            
            # 7. Upload final outputs to local MinIO
            logger.info("Uploading final files to local MinIO bucket...")
            
            pdf_key = upload_file_to_minio(f"processed/{task_id}/translated.pdf", pdf_output_bytes, "application/pdf")
            md_key = upload_file_to_minio(f"processed/{task_id}/translated.md", md_output_bytes, "text/markdown")
            json_key = upload_file_to_minio(f"processed/{task_id}/translated.json", json_output_bytes, "application/json")
            
            # 8. Complete task
            update_task_progress(
                task_id=task_id,
                status="COMPLETED",
                progress=100.0,
                translated_pdf_key=pdf_key,
                translated_md_key=md_key,
                translated_json_key=json_key,
                stage="file completed",
                status_detail="文档翻译与高保真布局生成已全部完成！",
                estimated_time_remaining="0s"
            )
            logger.info(f"Task {task_id} completed successfully!")
            
    except Exception as e:
        logger.error(f"Error processing task {task_id}: {str(e)}", exc_info=True)
        update_task_progress(
            task_id, 
            "FAILED", 
            100.0, 
            error_msg=str(e),
            status_detail=f"任务处理失败: {str(e)}",
            estimated_time_remaining="0s"
        )
