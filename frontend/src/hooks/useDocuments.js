import { useState, useEffect, useCallback, useRef } from 'react';
import { documentsApi } from '../services/api';

export function useDocuments() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState([]);
  const pollRef = useRef(null);

  const fetchDocuments = useCallback(async () => {
    try {
      const data = await documentsApi.list();
      setDocuments(data.documents || []);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  useEffect(() => {
    const hasProcessing = documents.some(
      (d) => d.status === 'pending' || d.status === 'processing'
    );

    if (hasProcessing && !pollRef.current) {
      pollRef.current = setInterval(fetchDocuments, 3000);
    } else if (!hasProcessing && pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }

    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [documents, fetchDocuments]);

  const uploadFiles = useCallback(async (files) => {
    setLoading(true);
    setUploadProgress(
      files.map((file) => ({
        file,
        progress: 0,
        status: 'uploading',
      }))
    );

    try {
      const result = await documentsApi.upload(files, (progress) => {
        setUploadProgress((prev) =>
          prev.map((p) => ({ ...p, progress, status: 'uploading' }))
        );
      });

      setUploadProgress((prev) =>
        prev.map((p) => ({ ...p, progress: 100, status: 'done' }))
      );

      await fetchDocuments();
      setTimeout(() => setUploadProgress([]), 3000);
      return result;
    } catch (error) {
      setUploadProgress((prev) =>
        prev.map((p) => ({
          ...p,
          status: 'error',
          error: error.response?.data?.detail || error.message || 'Upload failed',
        }))
      );
      throw error;
    } finally {
      setLoading(false);
    }
  }, [fetchDocuments]);

  const deleteDocument = useCallback(async (id) => {
    try {
      await documentsApi.delete(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
    } catch (error) {
      console.error('Failed to delete document:', error);
    }
  }, []);

  const readyDocuments = documents.filter((d) => d.status === 'ready');

  return {
    documents,
    readyDocuments,
    loading,
    uploadProgress,
    uploadFiles,
    deleteDocument,
    refreshDocuments: fetchDocuments,
  };
}
