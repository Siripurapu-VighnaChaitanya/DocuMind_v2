import { MessageSquare, Trash2, Plus, FolderOpen } from 'lucide-react';
import UploadZone from '../documents/UploadZone.jsx';
import DocumentCard from '../documents/DocumentCard.jsx';
import { formatRelativeTime } from '../../services/api';

export default function Sidebar({
  open,
  documents,
  selectedDocIds,
  onSelectDoc,
  onToggleSelectAll,
  onUpload,
  onDeleteDoc,
  loading,
  uploadProgress,
  chatSessions,
  activeChatId,
  onLoadChat,
  onNewChat,
  onDeleteChat,
}) {
  if (!open) return null;

  const readyIds = documents.filter((d) => d.status === 'ready').map((d) => d.id);
  const allSelected = readyIds.length > 0 && readyIds.every((id) => selectedDocIds.includes(id));

  return (
    <aside className="chat-sidebar custom-scrollbar">
      <div className="sidebar-section">
        <button onClick={onNewChat} className="sidebar-new-chat btn-press btn-shimmer">
          <Plus size={16} />
          <span>New Chat</span>
        </button>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-label-row">
          <div className="sidebar-label">
            <FolderOpen size={13} />
            <span>Files ({documents.length})</span>
          </div>
          {readyIds.length > 1 && (
            <button onClick={onToggleSelectAll} className="sidebar-select-all">
              {allSelected ? 'Clear' : 'Select all'}
            </button>
          )}
        </div>

        <UploadZone
          onUpload={onUpload}
          loading={loading}
          uploadProgress={uploadProgress}
        />

        <div className="sidebar-list">
          {documents.map((doc) => (
            <DocumentCard
              key={doc.id}
              doc={doc}
              selected={selectedDocIds.includes(doc.id)}
              onSelect={onSelectDoc}
              onDelete={onDeleteDoc}
            />
          ))}
        </div>
      </div>

      <div className="sidebar-section">
        <div className="sidebar-label">
          <MessageSquare size={13} />
          <span>History</span>
        </div>
        <div className="sidebar-list">
          {chatSessions.map((chat) => (
            <div
              key={chat.id}
              onClick={() => onLoadChat(chat.id)}
              className={`sidebar-chat-item ${activeChatId === chat.id ? 'active' : ''}`}
            >
              <div className="sidebar-chat-title">{chat.title || 'Untitled Chat'}</div>
              <div className="sidebar-chat-meta">
                <span>{formatRelativeTime(chat.updated_at || chat.created_at)}</span>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteChat(chat.id);
                  }}
                  title="Delete chat"
                  className="sidebar-chat-del"
                >
                  <Trash2 size={12} />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </aside>
  );
}
