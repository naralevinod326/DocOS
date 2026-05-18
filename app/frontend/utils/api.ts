/** DocOS - API Client Utilities */

import axios from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || '';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 120000, // 2 minutes for large PDF processing
});

// Document APIs
export async function uploadDocument(file: File) {
  const formData = new FormData();
  formData.append('file', file);
  const res = await api.post('/api/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
}

export async function listDocuments() {
  const res = await api.get('/api/documents/list');
  return res.data;
}

export async function getDocument(documentId: string) {
  const res = await api.get(`/api/documents/${documentId}`);
  return res.data;
}

export async function getProcessingStatus(documentId: string) {
  const res = await api.get(`/api/documents/${documentId}/status`);
  return res.data;
}

export async function getPageImage(documentId: string, pageIndex: number) {
  const res = await api.get(`/api/documents/${documentId}/page/${pageIndex}/image`);
  return res.data;
}

export async function updateElement(
  documentId: string, pageIndex: number, elementId: string,
  updates: Record<string, any>
) {
  const res = await api.put(
    `/api/documents/${documentId}/page/${pageIndex}/element/${elementId}`,
    updates
  );
  return res.data;
}

export async function deleteElement(documentId: string, pageIndex: number, elementId: string) {
  const res = await api.delete(`/api/documents/${documentId}/page/${pageIndex}/element/${elementId}`);
  return res.data;
}

export async function deleteDocument(documentId: string) {
  const res = await api.delete(`/api/documents/${documentId}`);
  return res.data;
}

export async function correctOcr(
  documentId: string, pageIndex: number, elementId: string,
  originalText: string, correctedText: string, modelUsed: string = ''
) {
  const res = await api.post(
    `/api/documents/${documentId}/page/${pageIndex}/element/${elementId}/correct`,
    {
      document_id: documentId,
      page_index: pageIndex,
      element_id: elementId,
      original_text: originalText,
      corrected_text: correctedText,
      model_used: modelUsed,
    }
  );
  return res.data;
}

export async function reprocessPage(documentId: string, pageIndex: number) {
  const res = await api.post(`/api/documents/${documentId}/reprocess/${pageIndex}`);
  return res.data;
}

// AI APIs
export async function executeAiAction(
  documentId: string, pageIndex: number,
  elementIds: string[], command: string
) {
  const res = await api.post('/api/ai/action', {
    document_id: documentId,
    page_index: pageIndex,
    element_ids: elementIds,
    command,
  });
  return res.data;
}

// Export APIs
export async function exportDocument(documentId: string, format: string, pages?: number[]) {
  const res = await api.post('/api/export/', {
    document_id: documentId,
    format,
    pages: pages || null,
  }, {
    responseType: 'blob',
  });

  // Trigger download
  const contentDisposition = res.headers['content-disposition'];
  let filename = `export.${format}`;
  if (contentDisposition) {
    const match = contentDisposition.match(/filename="?([^"]+)"?/);
    if (match) filename = match[1];
  }

  const url = window.URL.createObjectURL(new Blob([res.data]));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);

  return { success: true, filename };
}

// Health
export async function checkHealth() {
  try {
    const res = await api.get('/api/health');
    return res.data;
  } catch {
    return { status: 'error', gemini_available: false };
  }
}
