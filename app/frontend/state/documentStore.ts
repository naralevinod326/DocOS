/** DocOS - Zustand Document Store */

import { create } from 'zustand';
import { DocumentSceneGraph, DocumentElement, PageScene, ProcessingStatus, HealthStatus } from '../types';
import * as api from '../utils/api';

interface DocumentState {
  // Document data
  document: DocumentSceneGraph | null;
  documents: Array<{ document_id: string; filename: string; total_pages: number; created_at: number }>;
  processingStatus: ProcessingStatus | null;
  health: HealthStatus | null;

  // UI state
  currentPageIndex: number;
  selectedElementIds: string[];
  zoom: number;
  isUploading: boolean;
  isProcessing: boolean;
  isExporting: boolean;
  error: string | null;

  // Page images cache
  pageImages: Record<string, string>; // `${docId}_${pageIndex}` -> base64

  // Actions
  checkHealth: () => Promise<void>;
  loadDocuments: () => Promise<void>;
  uploadDocument: (file: File) => Promise<void>;
  loadDocument: (documentId: string) => Promise<void>;
  deleteDocument: (documentId: string) => Promise<void>;
  setCurrentPage: (index: number) => void;
  selectElement: (id: string) => void;
  toggleSelectElement: (id: string) => void;
  clearSelection: () => void;
  selectAll: () => void;
  setZoom: (zoom: number) => void;
  loadPageImage: (documentId: string, pageIndex: number) => Promise<void>;
  updateElement: (pageIndex: number, elementId: string, updates: Record<string, any>) => Promise<void>;
  deleteElement: (pageIndex: number, elementId: string) => Promise<void>;
  executeAiCommand: (command: string) => Promise<void>;
  correctOcr: (elementId: string, correctedText: string) => Promise<void>;
  exportDocument: (format: string) => Promise<void>;
  pollProcessingStatus: (documentId: string) => Promise<void>;
  setError: (error: string | null) => void;
}

export const useDocumentStore = create<DocumentState>((set, get) => ({
  document: null,
  documents: [],
  processingStatus: null,
  health: null,
  currentPageIndex: 0,
  selectedElementIds: [],
  zoom: 1,
  isUploading: false,
  isProcessing: false,
  isExporting: false,
  error: null,
  pageImages: {},

  checkHealth: async () => {
    const health = await api.checkHealth();
    set({ health });
  },

  loadDocuments: async () => {
    try {
      const docs = await api.listDocuments();
      set({ documents: docs });
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  uploadDocument: async (file: File) => {
    set({ isUploading: true, error: null });
    try {
      const result = await api.uploadDocument(file);
      set({ isUploading: false, isProcessing: true });

      // Start polling for processing status
      get().pollProcessingStatus(result.document_id);

      // Load the document
      await get().loadDocument(result.document_id);
      await get().loadDocuments();
    } catch (e: any) {
      set({ isUploading: false, error: e.response?.data?.detail || e.message });
    }
  },

  loadDocument: async (documentId: string) => {
    try {
      const doc = await api.getDocument(documentId);
      set({ document: doc, currentPageIndex: 0, selectedElementIds: [] });

      // Load first page image
      if (doc.total_pages > 0) {
        get().loadPageImage(documentId, 0);
      }
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  deleteDocument: async (documentId: string) => {
    try {
      await api.deleteDocument(documentId);
      const state = get();
      if (state.document?.document_id === documentId) {
        set({ document: null, currentPageIndex: 0, selectedElementIds: [] });
      }
      await get().loadDocuments();
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  setCurrentPage: (index: number) => {
    set({ currentPageIndex: index, selectedElementIds: [] });
    const doc = get().document;
    if (doc) {
      get().loadPageImage(doc.document_id, index);
    }
  },

  selectElement: (id: string) => {
    set({ selectedElementIds: [id] });
  },

  toggleSelectElement: (id: string) => {
    const current = get().selectedElementIds;
    if (current.includes(id)) {
      set({ selectedElementIds: current.filter(i => i !== id) });
    } else {
      set({ selectedElementIds: [...current, id] });
    }
  },

  clearSelection: () => {
    set({ selectedElementIds: [] });
  },

  selectAll: () => {
    const doc = get().document;
    const pageIdx = get().currentPageIndex;
    if (!doc) return;
    const page = doc.pages.find(p => p.page_index === pageIdx);
    if (!page) return;
    set({ selectedElementIds: page.elements.filter(e => e.visible).map(e => e.id) });
  },

  setZoom: (zoom: number) => {
    set({ zoom: Math.max(0.25, Math.min(3, zoom)) });
  },

  loadPageImage: async (documentId: string, pageIndex: number) => {
    const key = `${documentId}_${pageIndex}`;
    if (get().pageImages[key]) return;
    try {
      const data = await api.getPageImage(documentId, pageIndex);
      set(state => ({
        pageImages: { ...state.pageImages, [key]: data.image }
      }));
    } catch {
      // Image not ready yet
    }
  },

  updateElement: async (pageIndex: number, elementId: string, updates: Record<string, any>) => {
    const doc = get().document;
    if (!doc) return;
    try {
      await api.updateElement(doc.document_id, pageIndex, elementId, updates);
      // Reload document to get fresh state
      await get().loadDocument(doc.document_id);
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  deleteElement: async (pageIndex: number, elementId: string) => {
    const doc = get().document;
    if (!doc) return;
    try {
      await api.deleteElement(doc.document_id, pageIndex, elementId);
      set(state => ({
        selectedElementIds: state.selectedElementIds.filter(id => id !== elementId)
      }));
      await get().loadDocument(doc.document_id);
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  executeAiCommand: async (command: string) => {
    const { document: doc, currentPageIndex, selectedElementIds } = get();
    if (!doc || selectedElementIds.length === 0) return;
    try {
      const result = await api.executeAiAction(
        doc.document_id, currentPageIndex, selectedElementIds, command
      );
      if (result.success) {
        await get().loadDocument(doc.document_id);
      } else {
        set({ error: result.message || 'AI action failed' });
      }
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  correctOcr: async (elementId: string, correctedText: string) => {
    const { document: doc, currentPageIndex } = get();
    if (!doc) return;
    const page = doc.pages.find(p => p.page_index === currentPageIndex);
    const elem = page?.elements.find(e => e.id === elementId);
    if (!elem) return;
    try {
      await api.correctOcr(
        doc.document_id, currentPageIndex, elementId,
        elem.text, correctedText
      );
      await get().loadDocument(doc.document_id);
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  exportDocument: async (format: string) => {
    const doc = get().document;
    if (!doc) return;
    set({ isExporting: true });
    try {
      await api.exportDocument(doc.document_id, format);
      set({ isExporting: false });
    } catch (e: any) {
      set({ isExporting: false, error: e.message });
    }
  },

  pollProcessingStatus: async (documentId: string) => {
    const poll = async () => {
      try {
        const status = await api.getProcessingStatus(documentId);
        set({ processingStatus: status });

        if (status.status === 'done') {
          set({ isProcessing: false });
          await get().loadDocument(documentId);
          return;
        }
        if (status.status === 'error') {
          set({ isProcessing: false, error: status.error || 'Processing failed' });
          return;
        }
        // Continue polling
        setTimeout(poll, 2000);
      } catch {
        setTimeout(poll, 3000);
      }
    };
    poll();
  },

  setError: (error: string | null) => set({ error }),
}));
