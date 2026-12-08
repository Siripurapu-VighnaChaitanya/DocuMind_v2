import './chat.css';

export default function TypingIndicator() {
  return (
    <div className="typing-dots" aria-label="AI is typing">
      <span className="typing-dot" />
      <span className="typing-dot" />
      <span className="typing-dot" />
    </div>
  );
}
