'use client';

import { useEffect } from 'react';
import { useDocumentStore } from '../hooks/useDocumentStore';
import { useKeyboardShortcuts } from '../hooks/useKeyboardShortcuts';
import DocumentUpload from '../components/DocumentUpload';
import DocumentViewer from '../components/DocumentViewer';

export default function Home() {
  const { document, checkHealth, loadDocuments } = useDocumentStore();
  
  // Initialize keyboard shortcuts
  useKeyboardShortcuts();

  useEffect(() => {
    checkHealth();
    loadDocuments();
  }, [checkHealth, loadDocuments]);

  return (
    <main className="h-screen w-full flex flex-col bg-docos-bg">
      {!document ? (
        <DocumentUpload />
      ) : (
        <DocumentViewer />
      )}
    </main>
  );
}
