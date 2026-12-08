import { useState, useRef } from 'react';
import { SendHorizontal, FileText, Plus, X } from 'lucide-react';
import './chat.css';

export default function ChatInput({
  onSend,
  onUploadFiles,
  onRemoveDoc,
  disabled,
  uploading,
  selectedDocs = [],
  placeholder = 'Ask anything about your files...',
}) {
  const [text, setText] = useState('');
  const textareaRef = useRef(null);
  const fileInputRef = useRef(null);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!text.trim() || disabled) return;
    onSend(text.trim());
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleChange = (e) => {
    setText(e.target.value);
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
    }
  };

  return (
    <form className="chat-input-wrap" onSubmit={handleSubmit}>
      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept=".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg"
        style={{ display: 'none' }}
        onChange={(e) => {
          const files = Array.from(e.target.files || []);
          if (files.length > 0 && onUploadFiles) {
            onUploadFiles(files);
          }
          e.target.value = '';
        }}
      />

      <div className="chat-input-inner">
        {selectedDocs.length > 0 && (
          <div className="chat-context-bar">
            {selectedDocs.map((doc) => (
              <span key={doc.id} className="chat-context-pill anim-fade-in">
                <FileText size={11} />
                <span className="chat-context-name">{doc.original_name || doc.filename}</span>
                {onRemoveDoc && (
                  <button
                    type="button"
                    onClick={() => onRemoveDoc(doc.id)}
                    className="chat-context-x"
                    title="Deselect document"
                  >
                    <X size={11} />
                  </button>
                )}
              </span>
            ))}
          </div>
        )}

        <div className="chat-input-box">
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="chat-attach-btn btn-press"
            title="Upload files"
          >
            <Plus size={18} />
          </button>

          <textarea
            ref={textareaRef}
            rows={1}
            value={text}
            onChange={handleChange}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            disabled={disabled}
            className="chat-textarea"
          />

          <button
            type="submit"
            disabled={!text.trim() || disabled}
            className="chat-send-btn btn-press"
            title="Send message"
          >
            <SendHorizontal size={16} />
          </button>
        </div>
      </div>
    </form>
  );
}
