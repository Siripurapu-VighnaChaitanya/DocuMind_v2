import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/api`
  : '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const documentsApi = {
  upload: async (files, onProgress) => {
    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));

    const response = await api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (event) => {
        if (event.total && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      },
    });
    return response.data;
  },

  list: async () => {
    const response = await api.get('/documents');
    return response.data;
  },

  get: async (id) => {
    const response = await api.get(`/documents/${id}`);
    return response.data;
  },

  delete: async (id) => {
    await api.delete(`/documents/${id}`);
  },
};

export const chatApi = {
  sendMessage: async (request, onEvent) => {
    const response = await fetch(`${API_BASE_URL}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || 'Chat request failed');
    }

    const chatId = response.headers.get('X-Chat-Id') || '';
    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    if (!reader) throw new Error('No response stream available');

    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const event = JSON.parse(line.slice(6));
            onEvent(event);
          } catch {
            // Skip malformed events
          }
        }
      }
    }

    return chatId;
  },

  list: async () => {
    const response = await api.get('/chats');
    return response.data;
  },

  get: async (id) => {
    const response = await api.get(`/chats/${id}`);
    return response.data;
  },

  delete: async (id) => {
    await api.delete(`/chats/${id}`);
  },
};

export const studyApi = {
  getSummary: async (documentId) => {
    const response = await api.get(`/summary/${documentId}`);
    return response.data;
  },

  generateMCQ: async (documentId, numQuestions = 5, topic) => {
    const response = await api.post(`/mcq/${documentId}`, {
      num_questions: numQuestions,
      topic,
    });
    return response.data;
  },

  getNotes: async (documentId) => {
    const response = await api.get(`/notes/${documentId}`);
    return response.data;
  },

  generateInterview: async (documentId, numQuestions = 5, role) => {
    const response = await api.post(`/interview/${documentId}`, {
      num_questions: numQuestions,
      role,
    });
    return response.data;
  },
};

export const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
};

export const formatRelativeTime = (dateStr) => {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes}m ago`;
  if (hours < 24) return `${hours}h ago`;
  if (days < 7) return `${days}d ago`;
  return date.toLocaleDateString();
};

export default api;
