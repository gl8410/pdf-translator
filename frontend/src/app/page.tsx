'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import { 
  uploadDocument, 
  listTasks, 
  downloadTaskFile, 
  deleteTask,
  Task 
} from '@/services/api';
import { 
  Loader2, 
  Upload, 
  FileText, 
  LogOut, 
  Languages, 
  Download, 
  Eye, 
  AlertCircle,
  RefreshCw,
  Info,
  Trash2,
  X
} from 'lucide-react';

const LANGUAGES = [
  { code: 'Chinese', name: '中文 (Chinese)' },
  { code: 'English', name: 'English (English)' },
  { code: 'Vietnamese', name: 'Tiếng Việt (Vietnamese)' },
  { code: 'Thai', name: 'ไทย (Thai)' },
  { code: 'Japanese', name: '日本語 (Japanese)' }
];

const STAGES = [
  { key: 'file uploaded', label: '上传文件' },
  { key: 'file parsed', label: '排版解析' },
  { key: 'file translated', label: '智能翻译' },
  { key: 'file re-render', label: '合成渲染' },
  { key: 'file completed', label: '翻译完成' }
];

const NAVIGATION_ITEMS = [
  { name: '文档仓库', active: true }
];

export default function Dashboard() {
  const { user, sessionToken, loading, signOut } = useAuth();
  const router = useRouter();

  const [tasks, setTasks] = useState<Task[]>([]);
  const [tasksLoading, setTasksLoading] = useState(true);
  
  // Modal & Form states
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [targetLang, setTargetLang] = useState('Chinese');
  const [sourceLang, setSourceLang] = useState('auto');
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!loading && !user) {
      router.push('/login');
    }
  }, [user, loading, router]);

  // Fetch tasks helper
  const fetchTasksList = useCallback(async () => {
    if (!sessionToken) return;
    try {
      const data = await listTasks(sessionToken);
      setTasks(data);
    } catch (err) {
      console.error('Failed to list tasks:', err);
    } finally {
      setTasksLoading(false);
    }
  }, [sessionToken]);

  // Initial load
  useEffect(() => {
    if (sessionToken) {
      fetchTasksList();
    }
  }, [sessionToken, fetchTasksList]);

  // Poll tasks if there are active tasks in progress
  useEffect(() => {
    if (!sessionToken) return;
    
    const hasRunningTasks = tasks.some(task => 
      !['COMPLETED', 'FAILED'].includes(task.status)
    );

    if (!hasRunningTasks) return;

    const interval = setInterval(async () => {
      try {
        const data = await listTasks(sessionToken);
        setTasks(data);
      } catch (err) {
        console.error('Polling tasks failed:', err);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [tasks, sessionToken]);

  if (loading || !user) {
    return (
      <div className="flex-1 flex items-center justify-center bg-slate-50 min-h-screen">
        <Loader2 className="w-10 h-10 animate-spin text-blue-600" />
      </div>
    );
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setSelectedFile(e.target.files[0]);
      setUploadError(null);
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      const ext = file.name.split('.').pop()?.toLowerCase();
      if (['pdf', 'png', 'jpg', 'jpeg'].includes(ext || '')) {
        setSelectedFile(file);
        setUploadError(null);
      } else {
        setUploadError('不支持该格式，请拖拽 PDF 或图片文件。');
      }
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || !sessionToken) return;

    setUploading(true);
    setUploadError(null);

    try {
      await uploadDocument(selectedFile, targetLang, sourceLang, sessionToken);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      setIsUploadOpen(false);
      await fetchTasksList();
    } catch (err: any) {
      setUploadError(err.message || '启动文档翻译任务失败。');
    } finally {
      setUploading(false);
    }
  };

  const handleDownload = async (task: Task, type: string) => {
    if (!sessionToken) return;
    try {
      let suffix = type;
      if (type === 'markdown') suffix = 'md';
      const baseName = task.filename.substring(0, task.filename.lastIndexOf('.')) || task.filename;
      const downloadFilename = `translated_${baseName}.${suffix}`;
      await downloadTaskFile(task.id, type, sessionToken, downloadFilename);
    } catch (err: any) {
      alert(`下载失败: ${err.message}`);
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    if (!sessionToken) return;
    if (!confirm('确定要删除该翻译任务吗？此操作将同时清理存储文件。')) return;

    try {
      await deleteTask(taskId, sessionToken);
      await fetchTasksList();
    } catch (err: any) {
      alert(`删除失败: ${err.message}`);
    }
  };

  const getStatusBadge = (status: string, progress: number) => {
    switch (status) {
      case 'PENDING':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-600 border border-slate-200">
            <span className="h-1.5 w-1.5 rounded-full bg-slate-400" />
            排队中
          </span>
        );
      case 'CONVERTING':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-blue-50 text-blue-600 border border-blue-100">
            <span className="h-1.5 w-1.5 rounded-full bg-blue-500 animate-pulse" />
            图片转换中 ({Math.round(progress)}%)
          </span>
        );
      case 'MINERU_SUBMITTED':
      case 'MINERU_PARSING':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-600 border border-indigo-100">
            <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-pulse" />
            文档解析中 ({Math.round(progress)}%)
          </span>
        );
      case 'TRANSLATING':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-600 border border-amber-100">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-500 animate-pulse" />
            智能翻译中 ({Math.round(progress)}%)
          </span>
        );
      case 'GENERATING_PDF':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-cyan-50 text-cyan-600 border border-cyan-100">
            <span className="h-1.5 w-1.5 rounded-full bg-cyan-500 animate-pulse" />
            渲染PDF ({Math.round(progress)}%)
          </span>
        );
      case 'COMPLETED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-600 border border-emerald-100">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            已完成
          </span>
        );
      case 'FAILED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-red-50 text-red-600 border border-red-100">
            <span className="h-1.5 w-1.5 rounded-full bg-red-500" />
            已失败
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-600">
            {status}
          </span>
        );
    }
  };

  const formatDate = (dateStr: string) => {
    try {
      const d = new Date(dateStr);
      // Format as YYYY/M/D HH:mm:ss to match Chinese system mockup
      const pad = (num: number) => String(num).padStart(2, '0');
      return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    } catch (e) {
      return dateStr;
    }
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen bg-slate-50 text-slate-800 font-sans">
      {/* Top Navbar */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm shadow-slate-100">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          
          {/* Brand Logo Header */}
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-blue-600 flex items-center justify-center shadow-md">
              <Languages className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-slate-900 tracking-tight flex flex-col leading-tight">
                <span>通用文档翻译平台</span>
                <span className="text-[9px] text-slate-400 font-medium tracking-normal">Automated Translation Platform</span>
              </h1>
            </div>
          </div>

          {/* Nav Items */}
          <nav className="hidden lg:flex items-center gap-1">
            {NAVIGATION_ITEMS.map((item) => (
              <button
                key={item.name}
                className={`px-4 py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                  item.active 
                    ? 'bg-blue-50 text-blue-600 border border-blue-200/60' 
                    : 'text-slate-500 hover:text-slate-800 hover:bg-slate-50'
                }`}
              >
                {item.name}
              </button>
            ))}
          </nav>
          
          {/* User Section */}
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-400 font-semibold hidden sm:inline max-w-[150px] truncate" title={user.email}>
              {user.email}
            </span>
            <button
              onClick={signOut}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-500 hover:text-slate-800 text-xs font-semibold transition-all cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>退出</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Workspace */}
      <main className="max-w-7xl mx-auto px-6 py-10 flex-1 flex flex-col w-full">
        
        {/* Page Title Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">文档仓库</h2>
            <p className="text-xs text-slate-400 mt-1 max-w-2xl leading-relaxed">
              上传待翻译的工程报告文档，支持 PDF、PNG、JPG 格式（最大200MB）。文档需完成处理后才能用于翻译。
            </p>
          </div>
          
          <div className="flex items-center gap-2 self-stretch sm:self-auto justify-end">
            <button 
              onClick={fetchTasksList}
              className="p-2 border border-slate-200 hover:bg-slate-100 rounded-xl text-slate-500 hover:text-slate-800 transition-all cursor-pointer shadow-sm bg-white"
              title="刷新列表"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
            <button
              onClick={() => setIsUploadOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2 border border-transparent rounded-xl text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 shadow-md shadow-blue-500/10 transition-all cursor-pointer"
            >
              <Upload className="w-3.5 h-3.5" />
              <span>上传文档</span>
            </button>
          </div>
        </div>

        {/* Informative Workflow Banner */}
        <section className="bg-blue-50/40 border border-blue-100/60 rounded-xl p-5 mb-8 flex gap-4">
          <Info className="w-5 h-5 text-blue-500 flex-shrink-0 mt-0.5" />
          <div className="flex-1">
            <h4 className="text-xs font-bold text-blue-700 mb-2">文档处理流程</h4>
            <ol className="text-xs text-blue-600/90 space-y-1.5 list-decimal pl-4 leading-relaxed font-medium">
              <li>上传文档 (PDF/PNG/JPG, 最大200MB)</li>
              <li>使用 MinerU API 自动提取文本和图片内容为 Markdown</li>
              <li>AI 智能翻译 Markdown 文本（支持 5 种语言）</li>
              <li>状态变为“已完成”后，可在线预览或下载</li>
              <li>支持下载翻译后的 .md、.json 和布局保持的 .pdf 文件</li>
            </ol>
          </div>
        </section>

        {/* Task List Table */}
        <section className="bg-white border border-slate-200/80 rounded-2xl shadow-sm overflow-hidden flex-1 flex flex-col">
          {tasksLoading ? (
            <div className="flex-1 flex items-center justify-center py-24">
              <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
            </div>
          ) : tasks.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center py-24 text-center text-slate-400">
              <FileText className="w-12 h-12 mb-4 text-slate-200" />
              <span className="text-xs font-semibold text-slate-500">文档仓库为空</span>
              <span className="text-[11px] text-slate-400 mt-1">点击“上传文档”开始翻译您的第一个文件。</span>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-100 text-[11px] font-bold text-slate-400 bg-slate-50/50">
                    <th className="py-4 px-6">文件名</th>
                    <th className="py-4 px-4 w-44">处理状态</th>
                    <th className="py-4 px-4 w-44">上传时间</th>
                    <th className="py-4 px-6 w-56 text-right">操作</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-xs">
                  {tasks.map((task) => (
                    <tr key={task.id} className="hover:bg-slate-50/40 transition-all">
                      {/* Filename with Circle Icon */}
                      <td className="py-4 px-6 font-medium text-slate-800">
                        <div className="flex items-start gap-3">
                          <div className="h-9 w-9 rounded-lg bg-blue-50 border border-blue-100/50 flex items-center justify-center flex-shrink-0 text-blue-500 mt-1">
                            <FileText className="w-4.5 h-4.5" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-2">
                              <p className="font-bold text-slate-800 truncate max-w-xs md:max-w-md lg:max-w-lg" title={task.filename}>
                                {task.filename}
                              </p>
                              <span className="text-[10px] text-slate-400 font-mono">
                                (ID: {task.id.slice(0, 8)}... | 目标语种: {LANGUAGES.find(l => l.code === task.target_lang)?.name || task.target_lang})
                              </span>
                            </div>

                            {/* Stepper for 5-stage progress pipeline */}
                            {task.status !== 'COMPLETED' && task.status !== 'FAILED' && (
                              <div className="mt-3 bg-slate-50 border border-slate-200/60 rounded-xl p-3.5 max-w-3xl shadow-sm">
                                <div className="flex items-center justify-between gap-1 mb-3">
                                  {STAGES.map((s, idx) => {
                                    const currentIdx = STAGES.findIndex(stage => stage.key === (task.stage || 'file uploaded'));
                                    const isDone = idx < currentIdx;
                                    const isActive = idx === currentIdx;

                                    return (
                                      <React.Fragment key={s.key}>
                                        <div className="flex items-center gap-1.5 shrink-0">
                                          <div className={`h-4.5 w-4.5 rounded-full flex items-center justify-center text-[9px] font-bold transition-all ${
                                            isDone ? 'bg-blue-600 text-white' :
                                            isActive ? 'bg-amber-500 text-white animate-pulse' :
                                            'bg-slate-200 text-slate-400'
                                          }`}>
                                            {isDone ? '✓' : idx + 1}
                                          </div>
                                          <span className={`text-[10px] font-semibold transition-all ${
                                            isDone ? 'text-blue-600' :
                                            isActive ? 'text-amber-600 font-bold' :
                                            'text-slate-400'
                                          }`}>
                                            {s.label}
                                          </span>
                                        </div>
                                        {idx < STAGES.length - 1 && (
                                          <div className={`flex-1 h-0.5 mx-2 min-w-[12px] transition-all ${
                                            idx < currentIdx ? 'bg-blue-600' : 'bg-slate-200'
                                          }`} />
                                        )}
                                      </React.Fragment>
                                    );
                                  })}
                                </div>

                                <div className="flex flex-col sm:flex-row sm:items-center justify-between text-[11px] text-slate-500 font-medium gap-2 pt-1.5 border-t border-slate-100">
                                  <div className="flex items-center gap-1.5 text-slate-600 truncate max-w-full">
                                    <span className="h-1.5 w-1.5 rounded-full bg-blue-500 animate-ping flex-shrink-0" />
                                    <span className="truncate"><strong>当前执行:</strong> {task.status_detail || '等待引擎调度...'}</span>
                                  </div>
                                  {task.estimated_time_remaining && task.estimated_time_remaining !== '0s' && (
                                    <span className="text-amber-600 font-semibold shrink-0 bg-amber-50 px-2 py-0.5 rounded border border-amber-100 text-[10px]">
                                      预计剩余: {task.estimated_time_remaining}
                                    </span>
                                  )}
                                </div>
                              </div>
                            )}

                            {/* Show detailed error log if failed */}
                            {task.status === 'FAILED' && (
                              <div className="mt-2 text-[11px] text-red-600 bg-red-50 px-3 py-1.5 rounded-lg border border-red-100 max-w-2xl font-mono leading-relaxed">
                                <strong>解析失败日志:</strong> {task.status_detail || task.error_message || '未知异常，请检查后端/引擎日志'}
                              </div>
                            )}
                          </div>
                        </div>
                      </td>

                      {/* Status */}
                      <td className="py-4 px-4 whitespace-nowrap">
                        {getStatusBadge(task.status, task.progress)}
                      </td>

                      {/* Upload Time */}
                      <td className="py-4 px-4 text-slate-400 font-mono whitespace-nowrap">
                        {formatDate(task.created_at)}
                      </td>

                      {/* Operations */}
                      <td className="py-4 px-6 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-2">
                          {task.status === 'COMPLETED' ? (
                            <>
                              {/* Download PDF */}
                              <button
                                onClick={() => handleDownload(task, 'pdf')}
                                className="p-1.5 hover:bg-blue-50 rounded-lg text-blue-600 transition-all cursor-pointer border border-transparent hover:border-blue-100"
                                title="下载 PDF 文件"
                              >
                                <Download className="w-4 h-4" />
                              </button>

                              {/* Download Markdown */}
                              <button
                                onClick={() => handleDownload(task, 'markdown')}
                                className="p-1.5 hover:bg-emerald-50 rounded-lg text-emerald-600 transition-all cursor-pointer border border-transparent hover:border-emerald-100"
                                title="下载 Markdown 内容"
                              >
                                <FileText className="w-4 h-4" />
                              </button>

                              {/* View PDF Online */}
                              <button
                                onClick={() => window.open(`/viewer/${task.id}`, '_blank')}
                                className="p-1.5 hover:bg-indigo-50 rounded-lg text-indigo-600 transition-all cursor-pointer border border-transparent hover:border-indigo-100"
                                title="在线预览排版"
                              >
                                <Eye className="w-4 h-4" />
                              </button>
                            </>
                          ) : (
                            <div className="w-20" /> /* empty spacing */
                          )}

                          {/* Delete Task */}
                          <button
                            onClick={() => handleDeleteTask(task.id)}
                            className="p-1.5 hover:bg-red-50 rounded-lg text-red-500 hover:text-red-600 transition-all cursor-pointer border border-transparent hover:border-red-100"
                            title="删除任务"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>

      {/* Floating Upload Modal */}
      {isUploadOpen && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-slate-200 shadow-2xl rounded-2xl w-full max-w-md p-6 relative animate-in fade-in zoom-in-95 duration-150">
            
            {/* Close Button */}
            <button
              onClick={() => setIsUploadOpen(false)}
              className="absolute top-4 right-4 p-1 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-all cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>

            {/* Modal Title */}
            <h3 className="text-base font-bold text-slate-800 mb-4 flex items-center gap-2">
              <Upload className="w-4.5 h-4.5 text-blue-600" />
              上传翻译文档
            </h3>

            {/* Form */}
            <form onSubmit={handleUpload} className="flex flex-col gap-4">
              
              {/* Drag and Drop Box */}
              <div
                onDragOver={(e) => e.preventDefault()}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all flex flex-col items-center justify-center min-h-[140px] ${
                  selectedFile 
                    ? 'border-blue-500/50 bg-blue-50/20' 
                    : 'border-slate-200 hover:border-slate-300 bg-slate-50/50 hover:bg-slate-50'
                }`}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  accept=".pdf,.png,.jpg,.jpeg"
                  className="hidden"
                />
                
                {selectedFile ? (
                  <div className="flex flex-col items-center gap-2">
                    <FileText className="w-8 h-8 text-blue-500" />
                    <span className="text-xs font-semibold text-slate-800 truncate max-w-[240px]" title={selectedFile.name}>
                      {selectedFile.name}
                    </span>
                    <span className="text-[10px] text-slate-400 font-mono">
                      {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                    </span>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-2">
                    <div className="h-8 w-8 rounded-full bg-slate-100 flex items-center justify-center text-slate-500">
                      <Upload className="w-4 h-4" />
                    </div>
                    <div className="text-xs text-slate-600">
                      <span className="font-semibold text-blue-600">点击上传文件</span> 或拖拽到这里
                    </div>
                    <span className="text-[9px] text-slate-400">PDF、PNG、JPG 文件，最高支持 200MB</span>
                  </div>
                )}
              </div>

              {uploadError && (
                <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-600 flex items-start gap-1.5">
                  <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  <span>{uploadError}</span>
                </div>
              )}

              {/* Source Lang Selection */}
              <div>
                <label className="block text-[11px] font-bold text-slate-500 mb-1">源语言</label>
                <select
                  value={sourceLang}
                  onChange={(e) => setSourceLang(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 text-xs focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all font-medium"
                >
                  <option value="auto">自动识别源语种</option>
                  {LANGUAGES.map(lang => (
                    <option key={`src_${lang.code}`} value={lang.code}>{lang.name}</option>
                  ))}
                </select>
              </div>

              {/* Target Lang Selection */}
              <div>
                <label className="block text-[11px] font-bold text-slate-500 mb-1">目标语言</label>
                <select
                  value={targetLang}
                  onChange={(e) => setTargetLang(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-slate-700 text-xs focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all font-medium"
                >
                  {LANGUAGES.map(lang => (
                    <option key={`tgt_${lang.code}`} value={lang.code}>{lang.name}</option>
                  ))}
                </select>
              </div>

              {/* Action Buttons */}
              <div className="flex gap-2 justify-end mt-2">
                <button
                  type="button"
                  onClick={() => setIsUploadOpen(false)}
                  className="px-4 py-2 border border-slate-200 hover:bg-slate-50 rounded-xl text-xs font-semibold text-slate-600 transition-all cursor-pointer"
                >
                  取消
                </button>
                <button
                  type="submit"
                  disabled={!selectedFile || uploading}
                  className="px-4 py-2 border border-transparent rounded-xl text-xs font-semibold text-white bg-blue-600 hover:bg-blue-700 shadow-md shadow-blue-500/10 transition-all cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
                >
                  {uploading ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>正在启动...</span>
                    </>
                  ) : (
                    <span>开始翻译</span>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
