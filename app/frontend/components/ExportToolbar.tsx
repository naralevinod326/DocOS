'use client';

import { useDocumentStore } from '../hooks/useDocumentStore';
import { FiDownload, FiFileText, FiCode, FiLayout, FiDatabase, FiZoomIn, FiZoomOut, FiArrowLeft, FiTrash2 } from 'react-icons/fi';
import toast from 'react-hot-toast';

export default function ExportToolbar() {
  const { document, exportDocument, isExporting, zoom, setZoom, deleteDocument } = useDocumentStore();

  if (!document) return null;

  const handleExport = async (format: string, name: string) => {
    const toastId = toast.loading(`Exporting ${name}...`);
    try {
      await exportDocument(format);
      toast.success(`${name} Exported`, { id: toastId });
    } catch {
      toast.error('Export failed', { id: toastId });
    }
  };

  const handleClose = () => {
    // Just refresh to go back to upload screen for MVP
    window.location.reload();
  };

  const handleDelete = async () => {
    if (window.confirm('Are you sure you want to delete this document?')) {
      const toastId = toast.loading('Deleting...');
      try {
        await deleteDocument(document.document_id);
        toast.success('Deleted', { id: toastId });
        window.location.reload();
      } catch {
        toast.error('Failed to delete', { id: toastId });
      }
    }
  };

  return (
    <div className="h-14 bg-docos-surface border-b border-docos-border flex items-center justify-between px-4">
      {/* Left */}
      <div className="flex items-center space-x-4">
        <button 
          onClick={handleClose}
          className="p-2 text-docos-text-dim hover:text-white rounded transition-colors"
          title="Back to Upload"
        >
          <FiArrowLeft />
        </button>
        <div className="flex items-center">
          <span className="font-semibold text-white tracking-wide mr-2">DocOS</span>
          <span className="text-sm text-docos-text-dim truncate max-w-[200px]" title={document.filename}>
            / {document.filename}
          </span>
        </div>
      </div>

      {/* Center - Zoom */}
      <div className="flex items-center space-x-2 bg-docos-bg rounded-lg p-1 border border-docos-border">
        <button 
          onClick={() => setZoom(zoom - 0.1)}
          className="p-1.5 text-docos-text-dim hover:text-white rounded hover:bg-docos-surface transition-colors"
        >
          <FiZoomOut size={14} />
        </button>
        <span className="text-xs font-mono w-12 text-center select-none text-docos-text-dim">
          {Math.round(zoom * 100)}%
        </span>
        <button 
          onClick={() => setZoom(zoom + 0.1)}
          className="p-1.5 text-docos-text-dim hover:text-white rounded hover:bg-docos-surface transition-colors"
        >
          <FiZoomIn size={14} />
        </button>
      </div>

      {/* Right - Exports */}
      <div className="flex items-center space-x-2">
        <div className="flex items-center bg-docos-bg rounded-lg p-1 border border-docos-border mr-2">
          <button
            onClick={() => handleExport('docx', 'Word Document')}
            disabled={isExporting}
            className="flex items-center space-x-1 px-3 py-1.5 text-xs text-docos-text hover:text-white hover:bg-docos-surface rounded transition-colors disabled:opacity-50"
            title="Export to Word (DOCX)"
          >
            <FiFileText className="text-[#2b579a]" /> <span>DOCX</span>
          </button>
          
          <div className="w-px h-4 bg-docos-border mx-1" />
          
          <button
            onClick={() => handleExport('html', 'HTML File')}
            disabled={isExporting}
            className="flex items-center space-x-1 px-3 py-1.5 text-xs text-docos-text hover:text-white hover:bg-docos-surface rounded transition-colors disabled:opacity-50"
            title="Export as styled HTML"
          >
            <FiCode className="text-[#e34f26]" /> <span>HTML</span>
          </button>

          <div className="w-px h-4 bg-docos-border mx-1" />

          <button
            onClick={() => handleExport('pdf', 'PDF File')}
            disabled={isExporting}
            className="flex items-center space-x-1 px-3 py-1.5 text-xs text-docos-text hover:text-white hover:bg-docos-surface rounded transition-colors disabled:opacity-50"
            title="Export layered PDF"
          >
            <FiLayout className="text-[#f40f02]" /> <span>PDF</span>
          </button>
          
          <div className="w-px h-4 bg-docos-border mx-1" />
          
          <button
            onClick={() => handleExport('json', 'Scene Graph')}
            disabled={isExporting}
            className="flex items-center space-x-1 px-3 py-1.5 text-xs text-docos-text hover:text-white hover:bg-docos-surface rounded transition-colors disabled:opacity-50"
            title="Download Scene Graph JSON"
          >
            <FiDatabase className="text-docos-accent" />
          </button>
        </div>

        <button 
          onClick={handleDelete}
          className="p-2 text-docos-text-dim hover:text-docos-error rounded transition-colors"
          title="Delete Project"
        >
          <FiTrash2 />
        </button>
      </div>
    </div>
  );
}
