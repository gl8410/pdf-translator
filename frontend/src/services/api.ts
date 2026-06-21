const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:7080';

export interface Task {
  id: string;
  user_id: string;
  filename: string;
  source_lang: string;
  target_lang: string;
  status: string;
  progress: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  raw_file_key: string;
  translated_pdf_key: string | null;
  translated_md_key: string | null;
  translated_json_key: string | null;
  pages_count: number;
  stage: string;
  status_detail: string | null;
  estimated_time_remaining: string | null;
}

export async function uploadDocument(
  file: File,
  targetLang: string,
  sourceLang: string = 'auto',
  token: string
): Promise<Task> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('target_lang', targetLang);
  formData.append('source_lang', sourceLang);

  const response = await fetch(`${BACKEND_URL}/api/v1/tasks/upload`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
    body: formData,
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || 'Failed to upload document');
  }

  return response.json();
}

export async function listTasks(token: string): Promise<Task[]> {
  const response = await fetch(`${BACKEND_URL}/api/v1/tasks/`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to fetch tasks list');
  }

  return response.json();
}

export async function getTask(taskId: string, token: string): Promise<Task> {
  const response = await fetch(`${BACKEND_URL}/api/v1/tasks/${taskId}`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to fetch task details');
  }

  return response.json();
}

export async function downloadTaskFile(
  taskId: string,
  fileType: string,
  token: string,
  filename: string
): Promise<void> {
  const response = await fetch(`${BACKEND_URL}/api/v1/tasks/${taskId}/download/${fileType}`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData.detail || 'Failed to download file');
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  
  // Clean up
  link.parentNode?.removeChild(link);
  window.URL.revokeObjectURL(url);
}

export function getPdfViewUrl(taskId: string): string {
  return `${BACKEND_URL}/api/v1/tasks/${taskId}/view/pdf`;
}

export async function deleteTask(taskId: string, token: string): Promise<void> {
  const response = await fetch(`${BACKEND_URL}/api/v1/tasks/${taskId}`, {
    method: 'DELETE',
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    throw new Error('Failed to delete task');
  }
}
