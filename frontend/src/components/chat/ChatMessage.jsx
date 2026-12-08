import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import { Brain, FileText, Copy, Check } from 'lucide-react';
import TypingIndicator from './TypingIndicator.jsx';
import './chat.css';

function deduplicateSources(sources) {
  const seen = new Set();
  const unique = [];
  for (const src of sources) {
    const key = `${src.document_name || 'Source'}::${src.page_number ?? ''}`;
    if (!seen.has(key)) {
      seen.add(key);
      unique.push(src);
    }
  }
  return unique;
}

export default function ChatMessage({ message, onOpenSources }) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div className="chat-msg-row user">
        <div className="chat-msg-bubble-user">{message.content}</div>
      </div>
    );
  }

  const uniqueSources = message.sources ? deduplicateSources(message.sources) : [];

  const handleCopy = () => {
    if (!message.content) return;
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="chat-msg-row">
      <div className="chat-msg-avatar">
        <Brain size={16} />
      </div>
      <div className="chat-msg-assistant">
        {message.isStreaming && !message.content ? (
          <TypingIndicator />
        ) : (
          <div className="prose-custom">
            <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>{message.content}</ReactMarkdown>
          </div>
        )}

        {!message.isStreaming && message.content && (
          <div className="chat-msg-footer">
            {uniqueSources.length > 0 && (
              <div className="chat-msg-sources">
                {uniqueSources.map((src, idx) => (
                  <button
                    key={idx}
                    onClick={onOpenSources}
                    className="chat-source-pill btn-press"
                    title="View full excerpt in Sources panel"
                  >
                    <FileText size={12} />
                    {src.document_name || 'Source'}
                    {src.page_number != null ? ` · p.${src.page_number}` : ''}
                  </button>
                ))}
              </div>
            )}

            <button
              onClick={handleCopy}
              className="chat-copy-btn"
              title="Copy response"
            >
              {copied ? <Check size={13} /> : <Copy size={13} />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
