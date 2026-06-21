'use client';

import React, { useState, useMemo } from 'react';
import { Loader2, ZoomIn, ZoomOut, ChevronLeft, ChevronRight } from 'lucide-react';
import { Document, Page, pdfjs } from 'react-pdf';
import { getPdfViewUrl } from '@/services/api';

// Import react-pdf default styles
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';

// Configure the PDF.js worker
pdfjs.GlobalWorkerOptions.workerSrc = `//unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;

interface PDFViewerProps {
  taskId: string;
  token: string;
  title: string;
  filename?: string;
}

export const PDFViewer: React.FC<PDFViewerProps> = ({ taskId, token, title, filename }) => {
  const [numPages, setNumPages] = useState<number | null>(null);
  const [pageNumber, setPageNumber] = useState<number>(1);
  const [scale, setScale] = useState(1.0);

  // Configure PDF fetch with Supabase Authorization headers
  const fileSource = useMemo(() => ({
    url: getPdfViewUrl(taskId),
    httpHeaders: { 'Authorization': `Bearer ${token}` }
  }), [taskId, token]);

  const onDocumentLoadSuccess = ({ numPages }: { numPages: number }) => {
    setNumPages(numPages);
    setPageNumber(1);
  };

  return (
    <div className="h-full flex flex-col bg-slate-100 border border-slate-200/80 rounded-2xl overflow-hidden shadow-md">
      {/* Viewer Header / Toolbar */}
      <div className="bg-white border-b border-slate-200 p-4 flex flex-col sm:flex-row justify-between items-center gap-3 z-10 px-6">
        <div className="flex items-center gap-3 overflow-hidden w-full sm:w-auto">
          <div className="h-2.5 w-2.5 rounded-full bg-emerald-500 flex-shrink-0 animate-pulse" />
          <h4 className="font-bold text-slate-800 text-sm truncate" title={title}>
            {title}
          </h4>
          {filename && (
            <span className="text-xs text-slate-400 truncate hidden md:inline font-medium">
              ({filename})
            </span>
          )}
        </div>

        <div className="flex items-center gap-3 flex-shrink-0">
          {/* Zoom Controls */}
          <div className="flex items-center bg-slate-50 border border-slate-250/60 rounded-xl p-1">
            <button
              onClick={() => setScale((s) => Math.max(0.5, s - 0.2))}
              className="p-1.5 hover:bg-white hover:shadow-sm rounded-lg text-slate-500 hover:text-slate-800 transition-all cursor-pointer"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <span className="text-xs text-slate-600 w-12 text-center font-bold font-mono">
              {Math.round(scale * 100)}%
            </span>
            <button
              onClick={() => setScale((s) => Math.min(2.5, s + 0.2))}
              className="p-1.5 hover:bg-white hover:shadow-sm rounded-lg text-slate-500 hover:text-slate-800 transition-all cursor-pointer"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
          </div>

          {/* Page Navigation */}
          <div className="flex items-center bg-slate-50 border border-slate-250/60 rounded-xl p-1 gap-1">
            <button
              onClick={() => setPageNumber((p) => Math.max(1, p - 1))}
              disabled={pageNumber <= 1}
              className="p-1.5 hover:bg-white hover:shadow-sm rounded-lg text-slate-500 hover:text-slate-800 disabled:opacity-30 transition-all cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-xs text-slate-600 w-16 text-center font-bold font-mono">
              {pageNumber} / {numPages || '-'}
            </span>
            <button
              onClick={() => setPageNumber((p) => Math.min(numPages || 1, p + 1))}
              disabled={pageNumber >= (numPages || 1)}
              className="p-1.5 hover:bg-white hover:shadow-sm rounded-lg text-slate-500 hover:text-slate-800 disabled:opacity-30 transition-all cursor-pointer"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Canvas Viewport */}
      <div className="flex-1 relative overflow-auto bg-slate-200/40 flex justify-center p-8 min-h-[500px]">
        <Document
          file={fileSource}
          onLoadSuccess={onDocumentLoadSuccess}
          loading={
            <div className="absolute inset-0 flex items-center justify-center bg-slate-550/30 z-20 backdrop-blur-sm">
              <div className="flex flex-col items-center">
                <Loader2 className="w-10 h-10 animate-spin text-blue-600 mb-3" />
                <span className="text-sm font-semibold text-slate-600">加载文档预览中...</span>
              </div>
            </div>
          }
          error={
            <div className="flex flex-col items-center justify-center text-red-500 mt-12 gap-2 text-center p-6">
              <span className="font-bold text-base">无法渲染 PDF 预览</span>
              <span className="text-xs text-slate-400">这可能是由于尚未完全编译完成，或者未授权访问。</span>
            </div>
          }
        >
          {/* Unique key forces Page clean reload on scale/page changes to prevent Ghost canvas overlays */}
          <div className="shadow-lg border border-slate-200 rounded-xl bg-white overflow-hidden" key={`page_${pageNumber}_${scale}`}>
            <Page
              pageNumber={pageNumber}
              scale={scale}
              renderTextLayer={true}
              renderAnnotationLayer={true}
              loading={
                <div className="h-[800px] w-[600px] bg-slate-50 flex items-center justify-center text-slate-400">
                  正在加载页面...
                </div>
              }
            />
          </div>
        </Document>
      </div>
    </div>
  );
};
