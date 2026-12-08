import { useState, useCallback, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  PanelLeft,
  PanelLeftClose,
  BookOpen,
  Sparkles,
  Brain,
  Upload,
} from 'lucide-react';
import Sidebar from '../components/layout/Sidebar.jsx';
import RightPanel from '../components/layout/RightPanel.jsx';
import ChatWindow from '../components/chat/ChatWindow.jsx';
import ChatInput from '../components/chat/ChatInput.jsx';
import ThemeToggle from '../components/common/ThemeToggle.jsx';
import { useTheme } from '../hooks/useTheme';
import { useDocuments } from '../hooks/useDocuments';
import { useChat } from '../hooks/useChat';
import './ChatPage.css';

export default function ChatPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { theme, toggleTheme } = useTheme();
  const {
    documents,
    loading,
    uploadProgress,
    uploadFiles,
    deleteDocument,
  } = useDocuments();

  const {
    messages,
    chatId,
    chatSessions,
    isStreaming,
    currentSources,
    error,
    sendMessage,
    loadChat,
    newChat,
    deleteChat,
    fetchChatSessions,
  } = useChat();

  const [selectedDocIds, setSelectedDocIds] = useState(() => location.state?.selectedDocIds || []);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [rightPanelOpen, setRightPanelOpen] = useState(() => Boolean(location.state?.rightTab));
  const [rightTab, setRightTab] = useState(() => location.state?.rightTab || 'sources');
  const [globalDragging, setGlobalDragging] = useState(false);

  useEffect(() => {
    fetchChatSessions();
  }, [fetchChatSessions]);

  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth < 768) {
        setSidebarOpen(false);
        setRightPanelOpen(false);
      }
    };
    handleResize();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  useEffect(() => {
    if (documents.length === 0) return;
    setSelectedDocIds((prev) => prev.filter((id) => documents.some((d) => d.id === id)));
  }, [documents]);

  const handleSelectDoc = useCallback((id) => {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]
    );
  }, []);

  const handleToggleSelectAll = useCallback(() => {
    const readyIds = documents.filter((d) => d.status === 'ready').map((d) => d.id);
    setSelectedDocIds((prev) => {
      const allSelected = readyIds.length > 0 && readyIds.every((id) => prev.includes(id));
      return allSelected ? [] : readyIds;
    });
  }, [documents]);

  const handleUploadAndSelect = useCallback(
    async (files) => {
      try {
        const uploaded = await uploadFiles(files);
        const ids = (uploaded || []).map((d) => d.id);
        if (ids.length > 0) {
          setSelectedDocIds((prev) => Array.from(new Set([...prev, ...ids])));
        }
      } catch {
        // Error surfaced in uploadProgress
      }
    },
    [uploadFiles]
  );

  const handleSend = useCallback(
    (content) => {
      sendMessage(content, selectedDocIds);
    },
    [sendMessage, selectedDocIds]
  );

  const handleLoadChat = useCallback(
    async (id) => {
      const chat = await loadChat(id);
      if (chat?.document_ids) {
        setSelectedDocIds(chat.document_ids.filter((docId) => documents.some((d) => d.id === docId)));
      }
    },
    [loadChat, documents]
  );

  const openRightTab = (tab) => {
    if (rightPanelOpen && rightTab === tab) {
      setRightPanelOpen(false);
    } else {
      setRightTab(tab);
      setRightPanelOpen(true);
    }
  };

  const selectedDocs = documents.filter((d) => selectedDocIds.includes(d.id));
  const selectedDocument = selectedDocs[0] || null;

  return (
    <div
      className="chat-layout"
      onDragOver={(e) => {
        if (e.dataTransfer?.types?.includes('Files')) {
          e.preventDefault();
          setGlobalDragging(true);
        }
      }}
      onDragLeave={(e) => {
        if (e.currentTarget === e.target) setGlobalDragging(false);
      }}
      onDrop={(e) => {
        if (e.dataTransfer?.files?.length > 0) {
          e.preventDefault();
          setGlobalDragging(false);
          handleUploadAndSelect(Array.from(e.dataTransfer.files));
        } else {
          setGlobalDragging(false);
        }
      }}
    >
      {globalDragging && (
        <div className="global-drop-overlay">
          <div className="global-drop-ring">
            <Upload size={30} />
          </div>
          <h3>Drop Files To Analyze</h3>
        </div>
      )}

      <div className="chat-ambient-glow" />

      <header className="chat-header">
        <div className="chat-header-group">
          <button
            onClick={() => setSidebarOpen((o) => !o)}
            className="icon-btn btn-press"
            title="Toggle sidebar"
          >
            {sidebarOpen ? <PanelLeftClose size={17} /> : <PanelLeft size={17} />}
          </button>

          <button
            onClick={() => navigate('/')}
            className="chat-brand"
            title="Back to Home"
          >
            <div className="chat-brand-badge">
              <Brain size={15} />
            </div>
            <span>DocuMind</span>
          </button>

          {selectedDocs.length > 0 && (
            <span className="chat-doc-counter">
              {selectedDocs.length} selected
            </span>
          )}
        </div>

        <div className="chat-header-group">
          <button
            onClick={() => openRightTab('sources')}
            className={`panel-toggle-btn btn-press ${rightPanelOpen && rightTab === 'sources' ? 'active' : ''}`}
          >
            <BookOpen size={14} />
            <span>Sources</span>
          </button>

          <button
            onClick={() => openRightTab('study')}
            className={`panel-toggle-btn btn-press ${rightPanelOpen && rightTab === 'study' ? 'active' : ''}`}
          >
            <Sparkles size={14} />
            <span>Study AI</span>
          </button>

          <ThemeToggle theme={theme} onToggle={toggleTheme} />
        </div>
      </header>

      <div className="chat-body">
        <Sidebar
          open={sidebarOpen}
          documents={documents}
          selectedDocIds={selectedDocIds}
          onSelectDoc={handleSelectDoc}
          onToggleSelectAll={handleToggleSelectAll}
          onUpload={handleUploadAndSelect}
          onDeleteDoc={deleteDocument}
          loading={loading}
          uploadProgress={uploadProgress}
          chatSessions={chatSessions}
          activeChatId={chatId}
          onLoadChat={handleLoadChat}
          onNewChat={newChat}
          onDeleteChat={deleteChat}
        />

        <main className="chat-main">
          {error && <div className="chat-error-banner">{error}</div>}
          <ChatWindow
            messages={messages}
            onSuggestionClick={handleSend}
            onOpenSources={() => {
              setRightTab('sources');
              setRightPanelOpen(true);
            }}
            onUploadFiles={handleUploadAndSelect}
            hasDocuments={documents.length > 0}
            selectedCount={selectedDocs.length}
          />
          <ChatInput
            onSend={handleSend}
            onUploadFiles={handleUploadAndSelect}
            onRemoveDoc={handleSelectDoc}
            disabled={isStreaming}
            uploading={loading}
            selectedDocs={selectedDocs}
          />
        </main>

        <RightPanel
          open={rightPanelOpen}
          activeTab={rightTab}
          onTabChange={setRightTab}
          sources={currentSources}
          selectedDocument={selectedDocument}
        />
      </div>
    </div>
  );
}
