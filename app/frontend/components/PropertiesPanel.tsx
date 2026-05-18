'use client';

import { useDocumentStore } from '../hooks/useDocumentStore';
import { DocumentElement } from '../types';
import { useState, useEffect } from 'react';
import { FiCheck, FiX, FiActivity } from 'react-icons/fi';

export default function PropertiesPanel() {
  const { document, currentPageIndex, selectedElementIds, updateElement, correctOcr } = useDocumentStore();
  const [editText, setEditText] = useState('');
  const [isEditingText, setIsEditingText] = useState(false);

  const page = document?.pages.find(p => p.page_index === currentPageIndex);
  
  // Get primary selected element
  const element: DocumentElement | undefined = page?.elements.find(e => selectedElementIds.includes(e.id));

  useEffect(() => {
    if (element) {
      setEditText(element.corrected_text || element.text);
      setIsEditingText(false);
    }
  }, [element, selectedElementIds]);

  if (selectedElementIds.length === 0 || !element) {
    return (
      <div className="p-6 text-center text-docos-text-dim">
        <p>Select an element on the canvas or layers panel to view properties.</p>
      </div>
    );
  }

  if (selectedElementIds.length > 1) {
    return (
      <div className="p-6 text-center text-docos-text-dim">
        <p>{selectedElementIds.length} elements selected.</p>
        <p className="text-sm mt-2">AI commands will apply to all selected elements.</p>
      </div>
    );
  }

  const handleSaveText = async () => {
    if (editText !== (element.corrected_text || element.text)) {
      await correctOcr(element.id, editText);
    }
    setIsEditingText(false);
  };

  const isHighConfidence = element.confidence > 0.85;
  const isMediumConfidence = element.confidence > 0.6 && !isHighConfidence;

  return (
    <div className="flex flex-col h-full text-sm">
      <div className="p-4 border-b border-docos-border bg-docos-bg">
        <h3 className="font-medium">Element Properties</h3>
        <p className="text-xs text-docos-text-dim mt-1 uppercase tracking-wider">{element.type}</p>
      </div>
      
      <div className="p-4 space-y-6">
        {/* Confidence Indicator */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <span className="text-docos-text-dim">AI Confidence</span>
            <span className={`flex items-center font-mono ${
              isHighConfidence ? 'text-docos-success' : 
              isMediumConfidence ? 'text-docos-warning' : 'text-docos-error'
            }`}>
              <FiActivity className="mr-1" /> {(element.confidence * 100).toFixed(0)}%
            </span>
          </div>
          <div className="h-1.5 w-full bg-docos-bg rounded-full overflow-hidden">
            <div 
              className={`h-full ${
                isHighConfidence ? 'bg-docos-success' : 
                isMediumConfidence ? 'bg-docos-warning' : 'bg-docos-error'
              }`}
              style={{ width: `${element.confidence * 100}%` }}
            />
          </div>
        </div>

        {/* Content Editor */}
        {element.type === 'text' || element.type === 'formula' ? (
          <div>
            <div className="flex items-center justify-between mb-2">
              <span className="text-docos-text-dim">Extracted Content</span>
              {!isEditingText && (
                <button 
                  onClick={() => setIsEditingText(true)}
                  className="text-docos-primary text-xs hover:underline"
                >
                  Manual Edit
                </button>
              )}
            </div>
            
            {isEditingText ? (
              <div className="space-y-2">
                <textarea 
                  value={editText}
                  onChange={(e) => setEditText(e.target.value)}
                  className="w-full h-32 bg-docos-bg border border-docos-primary rounded-lg p-2 text-docos-text focus:outline-none resize-none font-mono text-xs"
                />
                <div className="flex justify-end space-x-2">
                  <button 
                    onClick={() => {
                      setEditText(element.corrected_text || element.text);
                      setIsEditingText(false);
                    }}
                    className="p-1 text-docos-text-dim hover:text-white"
                  >
                    <FiX />
                  </button>
                  <button 
                    onClick={handleSaveText}
                    className="p-1 text-docos-success hover:text-white bg-docos-success/10 rounded"
                  >
                    <FiCheck />
                  </button>
                </div>
              </div>
            ) : (
              <div className="bg-docos-bg border border-docos-border rounded-lg p-3 max-h-48 overflow-y-auto whitespace-pre-wrap font-mono text-xs text-docos-text">
                {element.corrected_text || element.text || <span className="italic opacity-50">Empty</span>}
              </div>
            )}
            
            {element.correction_history?.length > 0 && (
              <p className="text-xs text-docos-text-dim mt-2">
                • Has manual/AI corrections
              </p>
            )}
          </div>
        ) : null}

        {/* Style Info */}
        {element.style && Object.keys(element.style).length > 0 && (
          <div>
            <span className="text-docos-text-dim mb-2 block">Detected Style</span>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {element.style.font_size && (
                <div className="bg-docos-bg p-2 rounded">Size: {Math.round(element.style.font_size)}px</div>
              )}
              {element.style.font_weight && (
                <div className="bg-docos-bg p-2 rounded">Weight: {element.style.font_weight}</div>
              )}
              {element.style.text_align && (
                <div className="bg-docos-bg p-2 rounded">Align: {element.style.text_align}</div>
              )}
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
