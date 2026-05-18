/** DocOS - Keyboard Shortcuts Hook */

import { useEffect } from 'react';
import { useDocumentStore } from '../state/documentStore';

export function useKeyboardShortcuts() {
  const {
    selectedElementIds, currentPageIndex, document: doc,
    deleteElement, clearSelection, selectAll, setZoom, zoom,
    setCurrentPage,
  } = useDocumentStore();

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      // Don't capture when typing in inputs
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;

      // Delete selected elements
      if ((e.key === 'Delete' || e.key === 'Backspace') && selectedElementIds.length > 0) {
        e.preventDefault();
        selectedElementIds.forEach(id => deleteElement(currentPageIndex, id));
      }

      // Escape - clear selection
      if (e.key === 'Escape') {
        clearSelection();
      }

      // Ctrl+A - select all
      if (e.key === 'a' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        selectAll();
      }

      // Zoom
      if (e.key === '+' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        setZoom(zoom + 0.1);
      }
      if (e.key === '-' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        setZoom(zoom - 0.1);
      }
      if (e.key === '0' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        setZoom(1);
      }

      // Page navigation
      if (e.key === 'ArrowLeft' && e.altKey && doc) {
        e.preventDefault();
        if (currentPageIndex > 0) setCurrentPage(currentPageIndex - 1);
      }
      if (e.key === 'ArrowRight' && e.altKey && doc) {
        e.preventDefault();
        if (currentPageIndex < doc.total_pages - 1) setCurrentPage(currentPageIndex + 1);
      }
    };

    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [selectedElementIds, currentPageIndex, doc, zoom, deleteElement, clearSelection, selectAll, setZoom, setCurrentPage]);
}
