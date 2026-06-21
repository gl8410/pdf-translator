'use client';

import React, { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import { getTask, Task } from '@/services/api';
import { PDFViewer } from '@/components/PDFViewer';
import { Loader2, ArrowLeft, AlertCircle } from 'lucide-react';

export default function ViewerPage() {
  const { taskId } = useParams() as { taskId: string };
  const { user, sessionToken, loading } = useAuth();
  const router = useRouter();

  const [task, setTask] = useState<Task | null>(null);
  const [taskLoading, setTaskLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Auth protection redirection
  useEffect(() => {
    if (!loading && !user) {
      router.push('/login');
    }
  }, [user, loading, router]);

  // Fetch task metadata details
  useEffect(() => {
    if (!sessionToken || !taskId) return;

    getTask(taskId, sessionToken)
      .then((data) => {
        if (data.status !== 'COMPLETED') {
          setErrorMsg('该文档仍在处理中，请稍后刷新重试。');
        } else {
          setTask(data);
        }
      })
      .catch((err) => {
        setErrorMsg(err.message || '获取文档数据失败。');
      })
      .finally(() => {
        setTaskLoading(false);
      });
  }, [taskId, sessionToken]);

  if (loading || taskLoading) {
    return (
      <div className="flex-1 flex items-center justify-center bg-slate-50 min-h-screen">
        <div className="flex flex-col items-center">
          <Loader2 className="w-10 h-10 animate-spin text-blue-600 mb-3" />
          <span className="text-sm font-semibold text-slate-500">正在获取文档元数据...</span>
        </div>
      </div>
    );
  }

  if (errorMsg) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center bg-slate-50 min-h-screen p-6 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mb-4" />
        <h3 className="text-lg font-bold text-slate-800 mb-2">获取失败</h3>
        <p className="text-sm text-slate-500 max-w-md mb-6">{errorMsg}</p>
        <button
          onClick={() => router.push('/')}
          className="inline-flex items-center gap-2 px-4 py-2 bg-white border border-slate-200 hover:bg-slate-50 rounded-xl text-sm font-semibold text-slate-700 transition-all cursor-pointer shadow-sm"
        >
          <ArrowLeft className="w-4 h-4" />
          返回文档仓库
        </button>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-slate-50 text-slate-800">
      {/* Viewer Header Nav */}
      <header className="bg-white border-b border-slate-200 h-16 flex items-center px-6 sticky top-0 z-30 shadow-sm shadow-slate-100">
        <button
          onClick={() => router.push('/')}
          className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-600 hover:text-slate-800 text-xs font-bold transition-all cursor-pointer mr-6"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          文档仓库
        </button>
        <div className="h-4 w-[1px] bg-slate-200 mr-6" />
        <div className="flex items-center gap-2 truncate">
          <span className="text-sm font-bold text-slate-800 truncate max-w-[200px] sm:max-w-[400px]">
            {task?.filename}
          </span>
          <span className="text-[10px] py-0.5 px-2 bg-blue-50 text-blue-600 border border-blue-100 rounded-full font-bold">
            翻译目标: {task?.target_lang}
          </span>
        </div>
      </header>

      {/* Main viewer container */}
      <main className="flex-1 p-6 flex flex-col max-w-7xl mx-auto w-full">
        {task && sessionToken && (
          <PDFViewer
            taskId={task.id}
            token={sessionToken}
            title={`翻译译文预览 - ${task.filename}`}
            filename={task.filename}
          />
        )}
      </main>
    </div>
  );
}
