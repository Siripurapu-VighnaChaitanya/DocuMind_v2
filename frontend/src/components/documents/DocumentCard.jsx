import { Trash2, CheckCircle2, Loader2, AlertCircle } from 'lucide-react';
import { formatFileSize } from '../../services/api';

const TYPE_STYLES = {
  pdf: { label: 'PDF', color: '#f43f5e', bg: 'rgba(244, 63, 94, 0.14)' },
  docx: { label: 'DOC', color: '#818cf8', bg: 'rgba(129, 140, 248, 0.14)' },
  pptx: { label: 'PPT', color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.14)' },
  txt: { label: 'TXT', color: '#10b981', bg: 'rgba(16, 185, 129, 0.14)' },
  image: { label: 'IMG', color: '#22d3ee', bg: 'rgba(34, 211, 238, 0.14)' },
};

export default function DocumentCard({ doc, selected, onSelect, onDelete }) {
  const badge = TYPE_STYLES[doc.file_type] || {
    label: (doc.file_type || 'DOC').slice(0, 3).toUpperCase(),
    color: 'var(--accent-primary)',
    bg: 'var(--accent-light)',
  };

  const statusIcon = () => {
    if (doc.status === 'ready') return <CheckCircle2 size={12} style={{ color: 'var(--success)' }} />;
    if (doc.status === 'error') return <AlertCircle size={12} style={{ color: 'var(--danger)' }} />;
    return <Loader2 size={12} className="anim-spin" style={{ color: 'var(--warning)' }} />;
  };

  return (
    <div
      onClick={() => onSelect(doc.id)}
      title={doc.error_message || doc.original_name || doc.filename}
      className={`doc-card ${selected ? 'selected' : ''}`}
    >
      <div
        className="doc-type-badge"
        style={{ color: badge.color, background: badge.bg }}
      >
        {badge.label}
      </div>

      <div className="doc-info">
        <div className="doc-name">{doc.original_name || doc.filename}</div>
        <div className="doc-meta">
          {statusIcon()}
          <span>{doc.status === 'processing' ? 'Indexing...' : formatFileSize(doc.file_size || 0)}</span>
        </div>
      </div>

      <button
        onClick={(e) => {
          e.stopPropagation();
          onDelete(doc.id);
        }}
        className="doc-del-btn"
        title="Delete document"
      >
        <Trash2 size={13} />
      </button>
    </div>
  );
}
