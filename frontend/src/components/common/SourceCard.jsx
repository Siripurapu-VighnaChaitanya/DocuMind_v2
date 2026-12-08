import { FileText } from 'lucide-react';

function cleanExcerpt(text) {
  return (text || '').replace(/\*\*/g, '').replace(/\s+/g, ' ').trim();
}

export default function SourceCard({ source }) {
  return (
    <div
      className="glass-panel"
      style={{
        padding: '0.68rem 0.8rem',
        borderRadius: 'var(--radius-md)',
        fontSize: '0.8rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.3rem',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontWeight: 600, color: 'var(--text-primary)', minWidth: 0 }}>
        <FileText size={13} style={{ color: 'var(--accent-primary)', flexShrink: 0 }} />
        <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {source.document_name || 'Document'}
        </span>
        {source.page_number != null && (
          <span
            style={{
              flexShrink: 0,
              whiteSpace: 'nowrap',
              fontSize: '0.7rem',
              fontFamily: 'var(--font-mono)',
              color: 'var(--accent-primary)',
              background: 'var(--accent-light)',
              padding: '0.12rem 0.42rem',
              borderRadius: '6px',
            }}
          >
            p.{source.page_number}
          </span>
        )}
      </div>
      {source.section_title && (
        <div style={{ fontSize: '0.72rem', color: 'var(--accent-primary)', fontWeight: 500 }}>
          {source.section_title}
        </div>
      )}
      {source.excerpt && (
        <p style={{ color: 'var(--text-secondary)', fontSize: '0.75rem', lineHeight: 1.48, margin: 0 }}>
          {cleanExcerpt(source.excerpt)}
        </p>
      )}
    </div>
  );
}
