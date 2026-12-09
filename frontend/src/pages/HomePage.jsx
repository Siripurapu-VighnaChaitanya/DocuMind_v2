import { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Brain,
  ArrowRight,
  Upload,
  Eye,
  StickyNote,
  GraduationCap,
  ScanText,
  Loader2,
} from 'lucide-react';
import { useTheme } from '../hooks/useTheme';
import { documentsApi } from '../services/api';
import ThemeToggle from '../components/common/ThemeToggle.jsx';
import NeuralCircuitBrain from '../components/hero/NeuralCircuitBrain.jsx';
import './HomePage.css';

const PARTICLES = [
  { top: '18%', left: '12%', delay: '0s', color: '#10b981' },
  { top: '72%', left: '16%', delay: '1.4s', color: '#22d3ee' },
  { top: '28%', left: '46%', delay: '2.6s', color: '#818cf8' },
  { top: '82%', left: '42%', delay: '0.8s', color: '#22d3ee' },
  { top: '16%', left: '88%', delay: '1.9s', color: '#818cf8' },
  { top: '76%', left: '84%', delay: '3.1s', color: '#ec4899' },
];

export default function HomePage() {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const fileInputRef = useRef(null);

  const [tilt, setTilt] = useState({ rx: 0, ry: 0 });
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');

  const handleMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ rx: -y * 18, ry: x * 18 });
  };

  const handleQuickUpload = async (fileList) => {
    const files = Array.from(fileList || []);
    if (files.length === 0 || uploading) return;

    setUploading(true);
    setUploadError('');
    try {
      const uploaded = await documentsApi.upload(files);
      const uploadedIds = (uploaded || []).map((d) => d.id);
      navigate('/chat', { state: { selectedDocIds: uploadedIds } });
    } catch (err) {
      setUploadError(err.response?.data?.detail || err.message || 'Upload failed');
      setUploading(false);
    }
  };

  return (
    <div
      className="hero-shell"
      onMouseMove={handleMove}
      onMouseLeave={() => setTilt({ rx: 0, ry: 0 })}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={(e) => {
        if (e.currentTarget === e.target) setDragging(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        handleQuickUpload(e.dataTransfer.files);
      }}
    >
      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept=".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg"
        style={{ display: 'none' }}
        onChange={(e) => {
          handleQuickUpload(e.target.files);
          e.target.value = '';
        }}
      />

      {dragging && (
        <div className="hero-drop-overlay">
          <div className="hero-drop-ring">
            <Upload size={32} />
          </div>
          <h2>Drop To Analyze</h2>
        </div>
      )}

      <div className="hero-mesh" />
      <div className="hero-grid" />
      <div className="hero-particles">
        {PARTICLES.map((p, idx) => (
          <span
            key={idx}
            className="hero-particle"
            style={{
              top: p.top,
              left: p.left,
              animationDelay: p.delay,
              background: p.color,
              boxShadow: `0 0 12px ${p.color}`,
            }}
          />
        ))}
      </div>

      {/* Clean Minimal Header — No Duplicate Upload/Chat Buttons */}
      <header className="hero-header">
        <div className="hero-logo">
          <div className="hero-logo-mark">
            <Brain size={19} />
          </div>
          <span>DocuMind</span>
        </div>

        <ThemeToggle theme={theme} onToggle={toggleTheme} />
      </header>

      <main className="hero-stage">
        <div className="hero-copy">
          <div className="hero-tag glass-panel anim-fade-up" style={{ animationDelay: '0.05s' }}>
            <span className="hero-tag-dot" />
            <span>Document Intelligence</span>
          </div>

          <h1 className="hero-headline anim-fade-up" style={{ animationDelay: '0.12s' }}>
            Understand
            <span>Every File.</span>
          </h1>

          <p className="hero-sub anim-fade-up" style={{ animationDelay: '0.18s' }}>
            Drop any file. Ask anything. Master faster.
          </p>

          <div className="hero-actions anim-fade-up" style={{ animationDelay: '0.24s' }}>
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="hero-cta-primary btn-press btn-shimmer"
              id="hero-upload-btn"
            >
              {uploading ? <Loader2 size={18} className="anim-spin" /> : <Upload size={18} />}
              <span>{uploading ? 'Uploading...' : 'Upload & Start'}</span>
            </button>

            <button
              onClick={() => navigate('/chat')}
              className="hero-cta-secondary glass-panel btn-press"
              id="get-started-btn"
            >
              <span>Open Chat</span>
              <ArrowRight size={17} />
            </button>
          </div>

          {uploadError && <div className="hero-error">{uploadError}</div>}
        </div>

        <div className="hero-visual-wrap anim-fade-up" style={{ animationDelay: '0.2s' }}>
          <div
            className="hero-orbit-stage"
            style={{
              transform: `rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg)`,
            }}
          >
            <div className="orbit-ring orbit-ring-1">
              <span className="orbit-satellite" />
            </div>
            <div className="orbit-ring orbit-ring-2">
              <span className="orbit-satellite" />
            </div>
            <div className="orbit-ring orbit-ring-3" />

            <NeuralCircuitBrain
              onClick={() => fileInputRef.current?.click()}
              uploading={uploading}
            />

            {/* Unique Feature Badges (Zero Duplicate Labels) */}
            <button
              onClick={() => navigate('/chat', { state: { rightTab: 'sources' } })}
              className="orbit-node orbit-node-1 glass-panel btn-press"
              title="OCR & Document Parsing"
            >
              <ScanText size={15} style={{ color: '#10b981' }} />
              <span>OCR</span>
            </button>

            <button
              onClick={() => navigate('/chat', { state: { rightTab: 'sources' } })}
              className="orbit-node orbit-node-2 glass-panel btn-press"
              title="Open Sources & Vision"
            >
              <Eye size={15} style={{ color: '#22d3ee' }} />
              <span>VISION</span>
            </button>

            <button
              onClick={() => navigate('/chat', { state: { rightTab: 'study', studyTool: 'notes' } })}
              className="orbit-node orbit-node-3 glass-panel btn-press"
              title="Generate Study Notes"
            >
              <StickyNote size={15} style={{ color: '#818cf8' }} />
              <span>NOTES</span>
            </button>

            <button
              onClick={() => navigate('/chat', { state: { rightTab: 'study', studyTool: 'mcq' } })}
              className="orbit-node orbit-node-4 glass-panel btn-press"
              title="Generate Interactive Quiz"
            >
              <GraduationCap size={15} style={{ color: '#ec4899' }} />
              <span>QUIZ</span>
            </button>
          </div>
        </div>
      </main>

      <div className="hero-spacer" />
    </div>
  );
}
