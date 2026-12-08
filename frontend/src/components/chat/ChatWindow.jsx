import { useEffect, useRef } from 'react';
import { Brain, FileSearch, HelpCircle, Zap, Lightbulb, Upload } from 'lucide-react';
import ChatMessage from './ChatMessage.jsx';
import './chat.css';

const QUICK_PROMPTS = [
  { icon: FileSearch, label: 'Summarize', prompt: 'Summarize the key points from my selected documents.' },
  { icon: HelpCircle, label: 'Quiz Me', prompt: 'Create 5 multiple-choice questions to test my understanding.' },
  { icon: Zap, label: 'Key Facts', prompt: 'Extract all important names, dates, numbers, and skills.' },
  { icon: Lightbulb, label: 'Explain', prompt: 'Explain the main concepts in simple, clear terms.' },
];

export default function ChatWindow({
  messages,
  onSuggestionClick,
  onOpenSources,
  onUploadFiles,
  hasDocuments,
  selectedCount,
}) {
  const bottomRef = useRef(null);
  const uploadRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="chat-window custom-scrollbar">
        <input
          ref={uploadRef}
          type="file"
          multiple
          accept=".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg"
          style={{ display: 'none' }}
          onChange={(e) => {
            const files = Array.from(e.target.files || []);
            if (files.length > 0 && onUploadFiles) onUploadFiles(files);
            e.target.value = '';
          }}
        />

        <div className="chat-empty anim-fade-up">
          <div className="chat-empty-orbit">
            <div className="chat-empty-ring" />
            <div className="chat-empty-icon">
              <Brain size={28} />
            </div>
          </div>

          <h2 className="chat-empty-title">Ask Anything.</h2>
          <p className="chat-empty-sub">
            {selectedCount > 0
              ? `${selectedCount} file${selectedCount > 1 ? 's' : ''} ready`
              : hasDocuments
                ? 'Select a file on the left or drop a new one'
                : 'Drop a file anywhere to start'}
          </p>

          <div className="chat-quick-pills">
            {!hasDocuments && (
              <button
                onClick={() => uploadRef.current?.click()}
                className="chat-quick-pill upload btn-press btn-shimmer"
              >
                <Upload size={15} />
                <span>Upload File</span>
              </button>
            )}

            {QUICK_PROMPTS.map(({ icon: Icon, label, prompt }, idx) => (
              <button
                key={label}
                onClick={() => onSuggestionClick(prompt)}
                className="chat-quick-pill glass-panel btn-press anim-fade-up"
                style={{ animationDelay: `${0.06 * idx}s` }}
              >
                <Icon size={15} className="suggestion-icon" />
                <span>{label}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-window custom-scrollbar">
      <div className="chat-messages-list">
        {messages.map((msg) => (
          <ChatMessage
            key={msg.id}
            message={msg}
            onOpenSources={onOpenSources}
          />
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
