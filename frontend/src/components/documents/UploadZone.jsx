import { useRef, useState } from 'react';
import { Upload, Loader2 } from 'lucide-react';

export default function UploadZone({ onUpload, loading, uploadProgress = [] }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handleFiles = (fileList) => {
    if (!fileList || fileList.length === 0) return;
    onUpload(Array.from(fileList));
  };

  const activeProgress = uploadProgress.length > 0
    ? Math.round(uploadProgress.reduce((sum, p) => sum + (p.progress || 0), 0) / uploadProgress.length)
    : 0;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
      <div
        onClick={() => !loading && inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`upload-drop-pill btn-press ${dragging ? 'dragging' : ''}`}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg"
          style={{ display: 'none' }}
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = '';
          }}
        />
        {loading ? (
          <Loader2 size={15} className="anim-spin" style={{ color: 'var(--accent-primary)' }} />
        ) : (
          <Upload size={15} style={{ color: 'var(--accent-primary)' }} />
        )}
        <span>{loading ? `Uploading ${activeProgress}%` : 'Drop or Browse Files'}</span>
      </div>

      {uploadProgress.length > 0 && (
        <div className="upload-progress-track">
          <div
            className="upload-progress-fill"
            style={{ width: `${activeProgress}%` }}
          />
        </div>
      )}
    </div>
  );
}
