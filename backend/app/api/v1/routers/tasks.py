import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, Response, status
from sqlmodel import Session, select

from app.core.db import get_session
from app.api.deps import get_current_user
from app.models.task import Task
from app.core.minio import upload_file_to_minio, get_object_content
from app.services.task_runner import process_translation_task

router = APIRouter()

@router.post("/upload", response_model=Task, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_lang: str = Form(...),
    source_lang: str = Form("auto"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """
    Upload a Tech Pack PDF/Image, save it to local MinIO storage, 
    and kick off the translation task in the background.
    """
    file_bytes = await file.read()
    file_size = len(file_bytes)
    
    # File format validation
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".pdf", ".png", ".jpg", ".jpeg"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported format. Only .pdf, .png, .jpg, and .jpeg are allowed."
        )
        
    # MinerU max size validation (200MB)
    if file_size > 200 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the maximum limit of 200MB."
        )
        
    task_id = uuid.uuid4()
    raw_key = f"raw/{task_id}/{file.filename}"
    
    try:
        # Upload original file to local MinIO
        upload_file_to_minio(raw_key, file_bytes, file.content_type)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload document to storage: {str(e)}"
        )
        
    # Save task representation in SQLModel DB
    db_task = Task(
        id=task_id,
        user_id=current_user.id,
        filename=file.filename,
        source_lang=source_lang,
        target_lang=target_lang,
        status="PENDING",
        progress=0.0,
        raw_file_key=raw_key
    )
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    # Run the background process pipeline in FastAPI worker thread
    background_tasks.add_task(process_translation_task, db_task.id)
    
    return db_task

@router.get("/", response_model=List[Task])
def list_tasks(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """List all translation tasks for the logged-in user."""
    statement = select(Task).where(Task.user_id == current_user.id).order_by(Task.created_at.desc())
    tasks = db.exec(statement).all()
    return tasks

@router.get("/{task_id}", response_model=Task)
def get_task_status(
    task_id: uuid.UUID,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """Retrieve the status and parsing progress of a specific task."""
    task = db.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation task not found"
        )
    return task

@router.get("/{task_id}/download/{file_type}")
def download_result_file(
    task_id: uuid.UUID,
    file_type: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """
    Download a translated output file: pdf, markdown, or json.
    File bytes are served directly from the backend.
    """
    task = db.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation task not found"
        )
        
    if task.status != "COMPLETED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task is in state '{task.status}'. File download is only available for completed tasks."
        )
        
    file_type = file_type.lower()
    if file_type == "pdf":
        key = task.translated_pdf_key
        media_type = "application/pdf"
        suffix = "pdf"
    elif file_type in ["md", "markdown"]:
        key = task.translated_md_key
        media_type = "text/markdown"
        suffix = "md"
    elif file_type == "json":
        key = task.translated_json_key
        media_type = "application/json"
        suffix = "json"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported download file type. Choose 'pdf', 'markdown', or 'json'."
        )
        
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested file does not exist in backend storage."
        )
        
    try:
        content = get_object_content(key)
        base_name = os.path.splitext(task.filename)[0]
        download_name = f"translated_{base_name}.{suffix}"
        
        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={download_name}",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve file from local storage: {str(e)}"
        )

@router.get("/{task_id}/view/pdf")
def view_pdf_inline(
    task_id: uuid.UUID,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """
    Serves the translated output PDF file inline.
    Used by the frontend PDF viewer to render layout-preserved PDF pages.
    """
    task = db.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation task not found"
        )
        
    if task.status != "COMPLETED" or not task.translated_pdf_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Output PDF is not available yet"
        )
        
    try:
        content = get_object_content(task.translated_pdf_key)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "inline",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error rendering PDF stream: {str(e)}"
        )

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: uuid.UUID,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """Delete a task and its associated files from local MinIO."""
    task = db.get(Task, task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Translation task not found"
        )
        
    from app.core.minio import delete_file_from_minio
    
    # Clean up MinIO objects
    try:
        delete_file_from_minio(task.raw_file_key)
        if task.translated_pdf_key:
            delete_file_from_minio(task.translated_pdf_key)
        if task.translated_md_key:
            delete_file_from_minio(task.translated_md_key)
        if task.translated_json_key:
            delete_file_from_minio(task.translated_json_key)
    except Exception as e:
        pass
        
    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
