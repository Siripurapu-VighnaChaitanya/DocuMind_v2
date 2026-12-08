import { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Brain,
  ArrowRight,
  Upload,
  FileText,
  Image,
  MessageSquare,
  GraduationCap,
  Loader2,
} from 'lucide-react';
import { useTheme } from '../hooks/useTheme';
import { documentsApi } from '../services/api';
import ThemeToggle from '../components/common/ThemeToggle.jsx';
import NeuralCircuitBrain from '../components/hero/NeuralCircuitBrain.jsx';
import './HomePage.css';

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

      <header className="hero-header">
        <div className="hero-logo">
          <div className="hero-logo-mark">
            <Brain size={19} />
          </div>
          <span>DocuMind</span>
        </div>

        <div className="hero-nav-pills">
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="hero-nav-pill glass-panel btn-press"
          >
            <Upload size={14} style={{ color: 'var(--accent-primary)' }} />
            <span>Upload</span>
          </button>

          <button
            onClick={() => navigate('/chat')}
            className="hero-nav-pill glass-panel btn-press"
          >
            <MessageSquare size={14} style={{ color: 'var(--accent-secondary)' }} />
            <span>Chat</span>
          </button>

          <ThemeToggle theme={theme} onToggle={toggleTheme} />
        </div>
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

            <button
              onClick={() => fileInputRef.current?.click()}
              className="orbit-node orbit-node-1 glass-panel btn-press"
              title="Upload PDF / Docs"
            >
              <FileText size={15} style={{ color: '#10b981' }} />
              <span>UPLOAD</span>
            </button>

            <button
              onClick={() => navigate('/chat', { state: { rightTab: 'sources' } })}
              className="orbit-node orbit-node-2 glass-panel btn-press"
              title="Open Sources & Vision"
            >
              <Image size={15} style={{ color: '#22d3ee' }} />
              <span>VISION</span>
            </button>

            <button
              onClick={() => navigate('/chat')}
              className="orbit-node orbit-node-3 glass-panel btn-press"
              title="Open AI Chat"
            >
              <MessageSquare size={15} style={{ color: '#818cf8' }} />
              <span>CHAT</span>
            </button>

            <button
              onClick={() => navigate('/chat', { state: { rightTab: 'study' } })}
              className="orbit-node orbit-node-4 glass-panel btn-press"
              title="Open Study AI Studio"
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
