'use client';

import { useEffect, useState, useRef, useMemo } from 'react';
import { Stage, Layer, Image as KonvaImage, Rect, Text, Group } from 'react-konva';
import useImage from 'use-image';
import { useDocumentStore } from '../hooks/useDocumentStore';
import { DocumentElement } from '../types';

export default function PageCanvas() {
  const { 
    document, 
    currentPageIndex, 
    selectedElementIds,
    zoom,
    pageImages,
    selectElement,
    toggleSelectElement,
    clearSelection
  } = useDocumentStore();

  const containerRef = useRef<HTMLDivElement>(null);
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  // Handle container resize
  useEffect(() => {
    const updateSize = () => {
      if (containerRef.current) {
        setContainerSize({
          width: containerRef.current.offsetWidth,
          height: containerRef.current.offsetHeight
        });
      }
    };
    updateSize();
    window.addEventListener('resize', updateSize);
    return () => window.removeEventListener('resize', updateSize);
  }, []);

  const page = document?.pages.find(p => p.page_index === currentPageIndex);
  const b64Image = pageImages[`${document?.document_id}_${currentPageIndex}`];
  
  // Load base image
  const [baseImage] = useImage(b64Image ? `data:image/png;base64,${b64Image}` : '');

  // Calculate scaling to fit page in view while respecting zoom
  const scale = useMemo(() => {
    if (!page || !containerSize.width || page.width === 0) return 1;
    // Fit to height with padding
    const fitScale = (containerSize.height - 40) / page.height;
    return fitScale * zoom;
  }, [page, containerSize, zoom]);

  if (!page) return <div className="flex-1 flex items-center justify-center">Loading page...</div>;

  const handleStageClick = (e: any) => {
    // If clicking on empty canvas, clear selection
    if (e.target === e.target.getStage()) {
      clearSelection();
    }
  };

  const handleElementClick = (e: any, elementId: string) => {
    e.cancelBubble = true; // Prevent stage click
    if (e.evt.shiftKey || e.evt.ctrlKey || e.evt.metaKey) {
      toggleSelectElement(elementId);
    } else {
      selectElement(elementId);
    }
  };

  // Sort elements by z-index for rendering
  const sortedElements = [...(page.elements || [])].sort((a, b) => a.z_index - b.z_index);

  return (
    <div 
      ref={containerRef} 
      className="flex-1 w-full h-full overflow-auto bg-[#0a0a0f] flex items-center justify-center p-8"
      onClick={() => clearSelection()} // fallback clear
    >
      <div 
        className="bg-white shadow-2xl transition-transform origin-center"
        style={{
          width: page.width * scale,
          height: page.height * scale,
        }}
        onClick={(e) => e.stopPropagation()} // Prevent triggering parent clear
      >
        <Stage 
          width={page.width * scale} 
          height={page.height * scale}
          scaleX={scale}
          scaleY={scale}
          onClick={handleStageClick}
        >
          {/* Base Layer */}
          <Layer>
            {baseImage && (
              <KonvaImage 
                image={baseImage} 
                width={page.width} 
                height={page.height} 
              />
            )}
          </Layer>

          {/* Elements Layer */}
          <Layer>
            {sortedElements.map(elem => {
              if (!elem.visible) return null;
              
              const isSelected = selectedElementIds.includes(elem.id);
              const text = elem.corrected_text || elem.text;

              return (
                <Group
                  key={elem.id}
                  x={elem.bbox.x1}
                  y={elem.bbox.y1}
                  onClick={(e) => handleElementClick(e, elem.id)}
                  onTap={(e) => handleElementClick(e, elem.id)}
                >
                  {/* Selection Box */}
                  {isSelected && (
                    <Rect
                      width={elem.bbox.x2 - elem.bbox.x1}
                      height={elem.bbox.y2 - elem.bbox.y1}
                      stroke="#a78bfa"
                      strokeWidth={2 / scale}
                      dash={[5 / scale, 5 / scale]}
                      fill="rgba(167, 139, 250, 0.1)"
                    />
                  )}
                  
                  {/* Hover interaction area (transparent) */}
                  <Rect
                    width={elem.bbox.x2 - elem.bbox.x1}
                    height={elem.bbox.y2 - elem.bbox.y1}
                    fill="transparent"
                    onMouseEnter={(e) => {
                      const container = e.target.getStage()?.container();
                      if (container) container.style.cursor = 'pointer';
                    }}
                    onMouseLeave={(e) => {
                      const container = e.target.getStage()?.container();
                      if (container) container.style.cursor = 'default';
                    }}
                  />

                  {/* Render Visual Indicator based on Type (simplified overlay) */}
                  {!isSelected && elem.type !== 'text' && (
                    <Rect
                      width={elem.bbox.x2 - elem.bbox.x1}
                      height={elem.bbox.y2 - elem.bbox.y1}
                      stroke="rgba(99, 102, 241, 0.2)"
                      strokeWidth={1 / scale}
                    />
                  )}
                </Group>
              );
            })}
          </Layer>
        </Stage>
      </div>
    </div>
  );
}
