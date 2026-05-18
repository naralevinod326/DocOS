'use client';

import { useDocumentStore } from '../hooks/useDocumentStore';
import { FiEye, FiEyeOff, FiLock, FiUnlock, FiType, FiImage, FiGrid, FiFeather, FiLayers } from 'react-icons/fi';
import { ElementType, DocumentElement } from '../types';

const IconMap: Record<ElementType, any> = {
  text: FiType,
  image: FiImage,
  diagram: FiImage,
  table: FiGrid,
  formula: FiFeather,
  shape: FiLayers,
  handwriting: FiFeather,
  stamp: FiImage,
  unknown: FiLayers,
};

export default function LayerSidebar() {
  const { 
    document, 
    currentPageIndex, 
    selectedElementIds, 
    selectElement, 
    toggleSelectElement,
    updateElement
  } = useDocumentStore();

  const page = document?.pages.find(p => p.page_index === currentPageIndex);
  if (!page) return null;

  // Render elements in reverse z-index (top layers first)
  const sortedElements = [...page.elements].sort((a, b) => b.z_index - a.z_index);

  const handleToggleVisible = (e: React.MouseEvent, elem: DocumentElement) => {
    e.stopPropagation();
    updateElement(currentPageIndex, elem.id, { visible: !elem.visible });
  };

  const handleToggleLock = (e: React.MouseEvent, elem: DocumentElement) => {
    e.stopPropagation();
    updateElement(currentPageIndex, elem.id, { locked: !elem.locked });
  };

  return (
    <div className="flex flex-col h-full overflow-hidden text-sm">
      <div className="p-4 border-b border-docos-border bg-docos-surface">
        <h3 className="font-medium flex items-center">
          <FiLayers className="mr-2 text-docos-primary" /> Magic Layers
        </h3>
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {/* Base Layer */}
        <div className="flex items-center px-3 py-2 rounded bg-docos-surface/50 border border-transparent text-docos-text-dim">
          <FiImage className="mr-3" />
          <span className="flex-1 truncate">Background Page</span>
          <FiLock className="ml-2 text-docos-text-dim/50" />
        </div>

        {/* Extracted Layers */}
        {sortedElements.map(elem => {
          const isSelected = selectedElementIds.includes(elem.id);
          const Icon = IconMap[elem.type] || FiLayers;
          const label = elem.text 
            ? elem.text.substring(0, 20) + (elem.text.length > 20 ? '...' : '') 
            : `${elem.type.charAt(0).toUpperCase() + elem.type.slice(1)}`;

          return (
            <div 
              key={elem.id}
              onClick={(e) => {
                if (e.shiftKey || e.metaKey || e.ctrlKey) {
                  toggleSelectElement(elem.id);
                } else {
                  selectElement(elem.id);
                }
              }}
              className={`
                flex items-center px-3 py-2 rounded cursor-pointer transition-colors
                ${isSelected 
                  ? 'bg-docos-primary/20 border border-docos-primary/50 text-white' 
                  : 'bg-docos-surface border border-transparent hover:border-docos-border text-docos-text-dim hover:text-docos-text'}
                ${!elem.visible ? 'opacity-50' : ''}
              `}
            >
              <Icon className={`mr-3 ${isSelected ? 'text-docos-primary' : ''}`} />
              <span className="flex-1 truncate">{label}</span>
              
              <div className="flex items-center space-x-2 opacity-50 hover:opacity-100">
                <button onClick={(e) => handleToggleLock(e, elem)}>
                  {elem.locked ? <FiLock /> : <FiUnlock />}
                </button>
                <button onClick={(e) => handleToggleVisible(e, elem)}>
                  {elem.visible ? <FiEye /> : <FiEyeOff />}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
