import { useState, useEffect, useCallback, useRef } from 'react';
import { BookOpen, Sparkles, FileText, HelpCircle, StickyNote, Briefcase, Copy, Check } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import SourceCard from '../common/SourceCard.jsx';
import LoadingSpinner from '../common/LoadingSpinner.jsx';
import { studyApi } from '../../services/api';

const STUDY_TOOLS = [
  { id: 'summary', label: 'Summary', icon: FileText },
  { id: 'notes', label: 'Notes', icon: StickyNote },
  { id: 'mcq', label: 'Quiz', icon: HelpCircle },
  { id: 'interview', label: 'Interview', icon: Briefcase },
];

export default function RightPanel({
  open,
  activeTab = 'sources',
  onTabChange,
  sources,
  selectedDocument,
  readyDocuments = [],
  onSelectDocument,
  initialTool = null,
}) {
  const [activeTool, setActiveTool] = useState(null);
  const [studyData, setStudyData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [answers, setAnswers] = useState({});
  const [copiedId, setCopiedId] = useState('');
  const autoRanRef = useRef(false);

  const runTool = useCallback(async (toolId) => {
    if (!selectedDocument || selectedDocument.status !== 'ready') return;
    setActiveTool(toolId);
    setLoading(true);
    setError('');
    setStudyData(null);
    setAnswers({});

    try {
      let data;
      if (toolId === 'summary') data = await studyApi.getSummary(selectedDocument.id);
      else if (toolId === 'notes') data = await studyApi.getNotes(selectedDocument.id);
      else if (toolId === 'mcq') data = await studyApi.generateMCQ(selectedDocument.id, 5);
      else if (toolId === 'interview') data = await studyApi.generateInterview(selectedDocument.id, 5);
      setStudyData(data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to generate study material');
    } finally {
      setLoading(false);
    }
  }, [selectedDocument]);

  useEffect(() => {
    setStudyData(null);
    setActiveTool(null);
    setError('');
    setAnswers({});
  }, [selectedDocument?.id]);

  // Auto-run initial tool when navigated directly from Hero (e.g. NOTES or QUIZ node)
  useEffect(() => {
    if (
      open &&
      activeTab === 'study' &&
      initialTool &&
      selectedDocument?.status === 'ready' &&
      !autoRanRef.current
    ) {
      autoRanRef.current = true;
      runTool(initialTool);
    }
  }, [open, activeTab, initialTool, selectedDocument, runTool]);

  if (!open) return null;

  const copyText = (key, text) => {
    navigator.clipboard.writeText(text);
    setCopiedId(key);
    setTimeout(() => setCopiedId(''), 1600);
  };

  const mcqTotal = studyData?.questions?.length || 0;
  const mcqAnswered = Object.keys(answers).length;
  const mcqCorrect = (studyData?.questions || []).reduce(
    (acc, q, idx) => (answers[idx] === q.correct_answer ? acc + 1 : acc),
    0
  );

  return (
    <aside className="chat-right-panel custom-scrollbar">
      <div className="right-panel-tabs">
        <button
          onClick={() => onTabChange?.('sources')}
          className={`right-tab-btn ${activeTab === 'sources' ? 'active' : ''}`}
        >
          <BookOpen size={14} />
          <span>Sources</span>
        </button>
        <button
          onClick={() => onTabChange?.('study')}
          className={`right-tab-btn ${activeTab === 'study' ? 'active' : ''}`}
        >
          <Sparkles size={14} />
          <span>Study AI</span>
        </button>
      </div>

      {selectedDocument && (
        <div className="right-panel-doc glass-panel">
          <div style={{ fontSize: '0.68rem', color: 'var(--text-muted)', marginBottom: '0.15rem' }}>
            ACTIVE FILE
          </div>
          <div style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-primary)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {selectedDocument.original_name || selectedDocument.filename}
          </div>
        </div>
      )}

      {activeTab === 'sources' ? (
        <div className="right-panel-sources">
          {sources.length === 0 ? (
            <p className="right-panel-empty">
              Source citations will appear here when you ask a question.
            </p>
          ) : (
            sources.map((src, i) => <SourceCard key={i} source={src} />)
          )}
        </div>
      ) : (
        <div className="right-panel-study">
          {!selectedDocument ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
              <p className="right-panel-empty" style={{ marginTop: '0.5rem' }}>
                {readyDocuments.length > 0
                  ? 'Pick a file to generate Notes, Quiz, or Summary:'
                  : 'Upload a file first to unlock Study AI.'}
              </p>
              {readyDocuments.map((doc) => (
                <button
                  key={doc.id}
                  onClick={() => onSelectDocument?.(doc.id)}
                  className="study-tool-btn btn-press"
                  style={{ justifyContent: 'flex-start' }}
                >
                  <FileText size={13} style={{ color: 'var(--accent-primary)', flexShrink: 0 }} />
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {doc.original_name || doc.filename}
                  </span>
                </button>
              ))}
            </div>
          ) : selectedDocument.status !== 'ready' ? (
            <p className="right-panel-empty">
              Indexing document... Ready in a moment.
            </p>
          ) : (
            <>
              <div className="study-tool-grid">
                {STUDY_TOOLS.map(({ id, label, icon: Icon }) => (
                  <button
                    key={id}
                    onClick={() => runTool(id)}
                    disabled={loading}
                    className={`study-tool-btn btn-press ${activeTool === id ? 'active' : ''}`}
                  >
                    <Icon size={14} />
                    <span>{label}</span>
                  </button>
                ))}
              </div>

              {loading && (
                <div style={{ display: 'flex', justifyContent: 'center', padding: '2rem 0' }}>
                  <LoadingSpinner label="Generating..." />
                </div>
              )}

              {error && <div className="chat-error-banner" style={{ margin: 0 }}>{error}</div>}

              {studyData && activeTool === 'summary' && (
                <div className="study-result anim-fade-up">
                  <div className="study-card glass-panel">
                    <div className="study-card-head">
                      <h4>Quick Summary</h4>
                      <button onClick={() => copyText('short', studyData.short_summary)} className="study-copy-btn">
                        {copiedId === 'short' ? <Check size={12} /> : <Copy size={12} />}
                      </button>
                    </div>
                    <div className="prose-custom"><ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>{studyData.short_summary}</ReactMarkdown></div>
                  </div>
                  <div className="study-card glass-panel">
                    <div className="study-card-head">
                      <h4>Detailed Summary</h4>
                      <button onClick={() => copyText('detailed', studyData.detailed_summary)} className="study-copy-btn">
                        {copiedId === 'detailed' ? <Check size={12} /> : <Copy size={12} />}
                      </button>
                    </div>
                    <div className="prose-custom"><ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>{studyData.detailed_summary}</ReactMarkdown></div>
                  </div>
                </div>
              )}

              {studyData && activeTool === 'notes' && (
                <div className="study-result anim-fade-up">
                  <div className="study-card glass-panel">
                    <div className="study-card-head">
                      <h4>Quick Notes</h4>
                      <button onClick={() => copyText('qnotes', studyData.quick_notes)} className="study-copy-btn">
                        {copiedId === 'qnotes' ? <Check size={12} /> : <Copy size={12} />}
                      </button>
                    </div>
                    <div className="prose-custom"><ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>{studyData.quick_notes}</ReactMarkdown></div>
                  </div>
                  <div className="study-card glass-panel">
                    <div className="study-card-head">
                      <h4>Revision Notes</h4>
                      <button onClick={() => copyText('rnotes', studyData.revision_notes)} className="study-copy-btn">
                        {copiedId === 'rnotes' ? <Check size={12} /> : <Copy size={12} />}
                      </button>
                    </div>
                    <div className="prose-custom"><ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>{studyData.revision_notes}</ReactMarkdown></div>
                  </div>
                </div>
              )}

              {studyData && activeTool === 'mcq' && (
                <div className="study-result anim-fade-up">
                  {mcqAnswered > 0 && (
                    <div className="mcq-score-pill">
                      Score: {mcqCorrect} / {mcqTotal}
                    </div>
                  )}
                  {(studyData.questions || []).map((q, idx) => (
                    <div key={idx} className="study-card glass-panel">
                      <div style={{ fontWeight: 600, fontSize: '0.82rem', marginBottom: '0.5rem' }}>
                        {idx + 1}. {q.question}
                      </div>
                      <div className="mcq-options">
                        {(q.options || []).map((opt, oIdx) => {
                          const picked = answers[idx];
                          const isSelected = picked === opt;
                          const isCorrect = opt === q.correct_answer;
                          let cls = 'mcq-opt';
                          if (picked) {
                            if (isCorrect) cls += ' correct';
                            else if (isSelected) cls += ' wrong';
                          }
                          return (
                            <button
                              key={oIdx}
                              onClick={() => setAnswers((prev) => ({ ...prev, [idx]: opt }))}
                              className={cls}
                            >
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                      {answers[idx] && q.explanation && (
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.45rem' }}>
                          {q.explanation}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {studyData && activeTool === 'interview' && (
                <div className="study-result anim-fade-up">
                  {(studyData.questions || []).map((qa, idx) => (
                    <div key={idx} className="study-card glass-panel">
                      <div style={{ fontWeight: 600, fontSize: '0.82rem', marginBottom: '0.4rem' }}>
                        Q{idx + 1}: {qa.question}
                      </div>
                      <div className="prose-custom" style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                        <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw]}>{qa.answer}</ReactMarkdown>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}
    </aside>
  );
}
