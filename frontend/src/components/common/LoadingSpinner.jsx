import { Loader2 } from 'lucide-react';

export default function LoadingSpinner({ size = 18, label }) {
  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-secondary)' }}>
      <Loader2 size={size} className="anim-spin" style={{ color: 'var(--accent-primary)' }} />
      {label && <span style={{ fontSize: '0.85rem' }}>{label}</span>}
    </div>
  );
}
