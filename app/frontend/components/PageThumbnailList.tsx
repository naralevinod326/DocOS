'use client';

import { useEffect } from 'react';
import { useDocumentStore } from '../hooks/useDocumentStore';
import { FiAlertCircle, FiCheckCircle } from 'react-icons/fi';

export default function PageThumbnailList() {
  const { document, currentPageIndex, setCurrentPage, loadPageImage, pageImages } = useDocumentStore();

  useEffect(() => {
    // Load thumbnails for visible pages (simplified here: loading all)
    if (document) {
      document.pages.forEach(p => {
        loadPageImage(document.document_id, p.page_index);
      });
    }
  }, [document, loadPageImage]);

  if (!document) return null;

  return (
    <div className="flex flex-col h-full">
      <div className="p-4 border-b border-docos-border">
        <h3 className="font-medium text-sm">Pages ({document.total_pages})</h3>
      </div>
      
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {document.pages.map((page, idx) => {
          const isSelected = currentPageIndex === idx;
          const b64Image = pageImages[`${document.document_id}_${idx}`];
          const hasError = page.processing_status === 'error';
          
          return (
            <div 
              key={idx}
              onClick={() => setCurrentPage(idx)}
              className={`
                group relative cursor-pointer rounded-lg border-2 transition-all duration-200
                ${isSelected ? 'border-docos-primary shadow-[0_0_15px_rgba(99,102,241,0.2)]' : 'border-transparent hover:border-docos-border'}
              `}
            >
              <div className="aspect-[1/1.4] bg-docos-bg rounded flex items-center justify-center overflow-hidden relative">
                {b64Image ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img 
                    src={`data:image/png;base64,${b64Image}`} 
                    alt={`Page ${idx + 1}`} 
                    className="w-full h-full object-contain"
                  />
                ) : (
                  <div className="text-docos-text-dim text-xs">Loading...</div>
                )}

                {/* Status Indicator overlay */}
                <div className="absolute top-2 right-2 flex flex-col gap-1">
                  {hasError && (
                    <div title={page.error_message || "Error processing page"} className="bg-docos-bg rounded-full p-1 shadow">
                      <FiAlertCircle className="text-docos-error w-3 h-3" />
                    </div>
                  )}
                  {page.processed && !hasError && (
                    <div title="Processed" className="bg-docos-bg rounded-full p-1 shadow">
                      <FiCheckCircle className="text-docos-success w-3 h-3" />
                    </div>
                  )}
                </div>

                {/* Number overlay */}
                <div className={`
                  absolute bottom-2 left-2 bg-docos-bg/80 backdrop-blur text-xs px-2 py-0.5 rounded
                  ${isSelected ? 'text-docos-primary font-medium' : 'text-docos-text-dim'}
                `}>
                  {idx + 1}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
