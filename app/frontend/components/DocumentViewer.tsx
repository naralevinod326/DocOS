'use client';

import { useDocumentStore } from '../hooks/useDocumentStore';
import PageThumbnailList from './PageThumbnailList';
import PageCanvas from './PageCanvas';
import LayerSidebar from './LayerSidebar';
import ExportToolbar from './ExportToolbar';
import PropertiesPanel from './PropertiesPanel';
import AiActionPanel from './AiActionPanel';
import { FiLoader } from 'react-icons/fi';

export default function DocumentViewer() {
  const { document, isProcessing, processingStatus } = useDocumentStore();

  if (!document) return null;

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden">
      {/* Top Toolbar */}
      <ExportToolbar />

      {/* Processing Banner */}
      {isProcessing && processingStatus && (
        <div className="bg-docos-primary/10 border-b border-docos-primary/20 px-4 py-2 flex items-center justify-between text-sm">
          <div className="flex items-center text-docos-primary">
            <FiLoader className="animate-spin mr-2" />
            <span className="font-medium">
              Processing Document: {processingStatus.status}... 
              ({processingStatus.current_page} / {processingStatus.total_pages} pages)
            </span>
          </div>
          <div className="w-64 h-2 bg-docos-bg rounded-full overflow-hidden">
            <div 
              className="h-full bg-docos-primary transition-all duration-300"
              style={{ width: `${processingStatus.progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Main Workspace */}
      <div className="flex-1 flex overflow-hidden">
        
        {/* Left: Thumbnails */}
        <div className="w-64 border-r border-docos-border bg-docos-surface flex flex-col">
          <PageThumbnailList />
        </div>

        {/* Center: Canvas */}
        <div className="flex-1 bg-[#0a0a0f] relative overflow-hidden flex flex-col">
          <PageCanvas />
        </div>

        {/* Right: Properties & AI Actions */}
        <div className="w-80 border-l border-docos-border bg-docos-surface flex flex-col">
          <div className="flex-1 overflow-y-auto">
            <PropertiesPanel />
          </div>
          <div className="border-t border-docos-border">
            <AiActionPanel />
          </div>
        </div>
        
        {/* Far Right: Layers Panel (Optional toggle, showing below for now) */}
        <div className="w-64 border-l border-docos-border bg-docos-bg flex flex-col">
          <LayerSidebar />
        </div>
        
      </div>
    </div>
  );
}
