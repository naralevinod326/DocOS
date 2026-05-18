'use client';

import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { FiUploadCloud, FiFileText, FiClock } from 'react-icons/fi';
import { useDocumentStore } from '../hooks/useDocumentStore';

export default function DocumentUpload() {
  const { uploadDocument, isUploading, documents, loadDocument, health } = useDocumentStore();

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      uploadDocument(acceptedFiles[0]);
    }
  }, [uploadDocument]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
    disabled: isUploading
  });

  return (
    <div className="flex-1 flex flex-col items-center justify-center p-8">
      <div className="max-w-3xl w-full">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold mb-4 bg-gradient-to-r from-docos-primary to-docos-accent bg-clip-text text-transparent">
            DocOS Magic Layers
          </h1>
          <p className="text-docos-text-dim text-lg">
            Upload a PDF to instantly convert it into a fully editable, AI-powered layered workspace.
          </p>
          
          {health && !health.gemini_available && (
            <div className="mt-4 inline-block bg-docos-warning/10 text-docos-warning border border-docos-warning/20 px-4 py-2 rounded-lg text-sm">
              Running in local mode. Add Gemini API keys in .env for advanced AI editing.
            </div>
          )}
        </div>

        {/* Upload Zone */}
        <div 
          {...getRootProps()} 
          className={`
            border-2 border-dashed rounded-2xl p-16 text-center cursor-pointer transition-all
            ${isDragActive ? 'border-docos-primary bg-docos-primary/5' : 'border-docos-border hover:border-docos-primary/50 hover:bg-docos-surface'}
            ${isUploading ? 'opacity-50 pointer-events-none' : ''}
          `}
        >
          <input {...getInputProps()} />
          <FiUploadCloud className={`mx-auto h-16 w-16 mb-6 ${isDragActive ? 'text-docos-primary' : 'text-docos-text-dim'}`} />
          {isUploading ? (
            <div className="animate-pulse">
              <p className="text-xl font-medium mb-2">Uploading and Processing...</p>
              <p className="text-docos-text-dim">This might take a moment.</p>
            </div>
          ) : (
            <>
              <p className="text-xl font-medium mb-2">Drag & drop your PDF here</p>
              <p className="text-docos-text-dim mb-6">or click to browse from your computer</p>
              <div className="inline-flex items-center justify-center px-6 py-3 bg-docos-primary hover:bg-docos-primary-hover text-white rounded-lg font-medium transition-colors">
                Select PDF File
              </div>
            </>
          )}
        </div>

        {/* Recent Documents */}
        {documents.length > 0 && (
          <div className="mt-16">
            <h3 className="text-lg font-medium mb-6 text-docos-text-dim flex items-center">
              <FiClock className="mr-2" /> Recent Documents
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {documents.map((doc) => (
                <div 
                  key={doc.document_id}
                  onClick={() => loadDocument(doc.document_id)}
                  className="bg-docos-surface border border-docos-border rounded-xl p-4 hover:border-docos-primary/50 cursor-pointer transition-colors flex items-start"
                >
                  <div className="bg-docos-bg p-3 rounded-lg mr-4">
                    <FiFileText className="h-6 w-6 text-docos-primary" />
                  </div>
                  <div>
                    <h4 className="font-medium truncate max-w-[200px]" title={doc.filename}>
                      {doc.filename}
                    </h4>
                    <p className="text-sm text-docos-text-dim mt-1">
                      {doc.total_pages} pages • {new Date(doc.created_at * 1000).toLocaleDateString()}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
