import React, { useState, useRef, useEffect } from 'react';
import Spline from '@splinetool/react-spline';

export default function ChatInterface() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [thoughtSecs, setThoughtSecs] = useState(0);
  
  // History of all responses — persisted until page refresh or
  const [responses, setResponses] = useState([
    {
      id: 'welcome',
      query: '',
      answer: 'Welcome buddy! What would you like to know in cybersecurity?',
      thoughtTime: null,
      citations: [],
      isSystem: true
    }
  ]);
  // Typewriter text only for the latest response
  const [latestTyped, setLatestTyped] = useState('');
  // Error toast for rate-limit / API errors (not dumped into chat)
  const [errorToast, setErrorToast] = useState(null);
  // Voice toggle state
  const [isMuted, setIsMuted] = useState(() => localStorage.getItem('hb_muted') === 'true');
  
  const timerRef = useRef(null);
  // Ref for the Spline canvas container — used to block zoom/drag without killing hover
  const splineContainerRef = useRef(null);
  // Sentinel element at bottom of chat list — scroll target
  const scrollBottomRef = useRef(null);

  // SpeechSynthesis voice utility
  const speakText = (text) => {
    if (isMuted) return;
    try {
      window.speechSynthesis.cancel();
      
      // Clean up markdown formatting so text reader flows naturally
      const clean = text.replace(/[*`#_]/g, '');
      const utterance = new SpeechSynthesisUtterance(clean);
      const voices = window.speechSynthesis.getVoices();
      
      // Use standard English system voice
      const voice = voices.find(v => v.lang.startsWith('en') && v.name.includes('Google')) || voices.find(v => v.lang.startsWith('en'));
      if (voice) utterance.voice = voice;
      
      utterance.rate = 1.0;
      utterance.pitch = 0.95;
      window.speechSynthesis.speak(utterance);
    } catch (e) {
      console.error('Speech synthesis failed:', e);
    }
  };

  const toggleMute = () => {
    const nextMuted = !isMuted;
    setIsMuted(nextMuted);
    localStorage.setItem('hb_muted', String(nextMuted));
    if (nextMuted) {
      window.speechSynthesis.cancel();
    }
  };

  // Speak the welcome message on mount and clean up on unmount
  useEffect(() => {
    const timeout = setTimeout(() => {
      speakText('Welcome buddy! What would you like to know in cybersecurity?');
    }, 250);

    return () => {
      clearTimeout(timeout);
      window.speechSynthesis.cancel();
    };
  }, []);

  // Block scroll-wheel zoom and click-drag rotation on the Spline scene,
  // but allow mousemove hover events to pass through (keeps wizard cursor-reactive)
  useEffect(() => {
    const el = splineContainerRef.current;
    if (!el) return;

    const isInsideSpline = (target) => el === target || el.contains(target);

    // Block wheel zoom
    const blockWheel = (e) => {
      if (isInsideSpline(e.target)) {
        e.preventDefault();
        e.stopPropagation();
      }
    };

    // Block mouse clicks/drags that rotate or pan
    const blockMouseDown = (e) => {
      if (isInsideSpline(e.target)) {
        e.preventDefault();
        e.stopPropagation();
      }
    };

    // Block mobile touch gestures / drag / pinch
    const blockTouchStart = (e) => {
      if (isInsideSpline(e.target)) {
        e.preventDefault();
        e.stopPropagation();
      }
    };

    // Add capturing listeners to window to catch events before Spline's internal listeners
    window.addEventListener('wheel', blockWheel, { capture: true, passive: false });
    window.addEventListener('mousedown', blockMouseDown, { capture: true, passive: false });
    window.addEventListener('touchstart', blockTouchStart, { capture: true, passive: false });

    return () => {
      window.removeEventListener('wheel', blockWheel, { capture: true });
      window.removeEventListener('mousedown', blockMouseDown, { capture: true });
      window.removeEventListener('touchstart', blockTouchStart, { capture: true });
    };
  }, []);

  // Typewriter effect runs whenever a new response is added (targets the last item)
  useEffect(() => {
    if (responses.length === 0) {
      setLatestTyped('');
      return;
    }
    const latest = responses[responses.length - 1];
    if (!latest || !latest.answer) {
      setLatestTyped('');
      return;
    }

    setLatestTyped('');
    let current = '';
    let index = 0;
    const textToType = latest.answer;

    const interval = setInterval(() => {
      if (index < textToType.length) {
        current += textToType[index];
        setLatestTyped(current);
        index++;
      } else {
        clearInterval(interval);
      }
    }, 12);

    return () => clearInterval(interval);
  }, [responses]);

  // Auto-scroll to bottom whenever a response is added or typewriter ticks (ChatGPT-style)
  useEffect(() => {
    if (scrollBottomRef.current) {
      scrollBottomRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [responses, latestTyped]);

  const startTimer = () => {
    setThoughtSecs(0);
    timerRef.current = setInterval(() => {
      setThoughtSecs((prev) => prev + 1);
    }, 1000);
  };

  const stopTimer = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };




  // Parse backend errors into clean user-facing messages
  const parseErrorMessage = (detail) => {
    if (!detail) return 'Something went wrong. Please try again.';
    const raw = typeof detail === 'string' ? detail : JSON.stringify(detail);

    // 429 Rate Limit
    if (raw.includes('429') || raw.includes('RESOURCE_EXHAUSTED') || raw.includes('quota')) {
      return 'Too many requests — try again later.';
    }
    // Connection refused / no server
    if (raw.includes('fetch') || raw.includes('NetworkError') || raw.includes('Failed to fetch')) {
      return 'Cannot reach the server. Make sure the backend is running.';
    }
    return 'Something went wrong. Please try again.';
  };

  const showErrorToast = (msg) => {
    setErrorToast(msg);
    setTimeout(() => setErrorToast(null), 8000);
  };

  const handleQuerySubmit = async (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const userQuery = query;
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    setQuery('');
    setLoading(true);
    startTimer();

    try {
      const response = await fetch(`${apiUrl}/api/query`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query: userQuery, results: 4 }),
      });

      stopTimer();
      const data = await response.json();

      if (response.ok) {
        setResponses((prev) => [...prev, {
          id: Date.now(),
          query: userQuery,
          answer: data.answer,
          thoughtTime: thoughtSecs,
          citations: data.citations || []
        }]);
        // Speak the answer aloud
        speakText(data.answer);
      } else {
        // Show rate-limit / server errors as a toast, not in the chat
        const errMsg = parseErrorMessage(data.detail);
        showErrorToast(errMsg);
      }
    } catch (err) {
      stopTimer();
      showErrorToast(`Cannot reach the server at ${apiUrl}. Make sure the backend is running.`);
    } finally {
      setLoading(false);
    }
  };

  const formatText = (text) => {
    return text.split('\n').map((line, i) => {
      let formatted = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
      formatted = formatted.replace(/`(.*?)`/g, '<code style="background: rgba(255,255,255,0.08); padding: 2px 6px; font-family: monospace; font-size: 13px; color: #ff8f00;">$1</code>');
      
      if (line.startsWith('- ') || line.startsWith('* ')) {
        return <li key={i} dangerouslySetInnerHTML={{ __html: formatted.substring(2) }} style={styles.listItem} />;
      }
      return <p key={i} dangerouslySetInnerHTML={{ __html: formatted }} style={styles.paragraph} />;
    });
  };

  return (
    <div style={styles.container} className="fade-in">
      {/* Full-screen 3D interactive backdrop */}
      <div style={styles.canvasContainer} className="chat-canvas-container" ref={splineContainerRef}>
        <Spline scene="https://prod.spline.design/6OxFpxCpiZQPFH7O/scene.splinecode" />
      </div>



      {/* RAG response history scroll panel */}
      {responses.length > 0 && (
        <div style={styles.floatingScroll} className="fade-in chat-scroll-panel">
          <div style={styles.scrollHeader}>
            <div style={styles.scrollHeaderLeft} />
            <button style={styles.closeBtn} onClick={() => { 
              setResponses([
                {
                  id: 'welcome',
                  query: '',
                  answer: 'Welcome buddy! What would you like to know in cybersecurity?',
                  thoughtTime: null,
                  citations: [],
                  isSystem: true
                }
              ]); 
              setLatestTyped(''); 
              window.speechSynthesis.cancel(); 
              speakText('Welcome buddy! What would you like to know in cybersecurity?');
            }}>✕ Close All</button>
          </div>

          <div style={styles.scrollContent}>
            {responses.map((resp, idx) => {
              const isLatest = idx === responses.length - 1;
              const displayText = isLatest ? latestTyped : resp.answer;
              return (
                <div key={resp.id} style={idx > 0 ? { ...styles.responseBlock, borderTop: '1px solid rgba(255,255,255,0.05)', paddingTop: '20px', marginTop: '20px' } : styles.responseBlock}>
                  {/* User query bubble — right aligned (skipped for initial welcome message) */}
                  {!resp.isSystem && (
                    <div style={styles.queryRow}>
                      <div style={styles.scrollQuery}>
                        <span style={styles.queryLabel}>Q{idx} </span>"{resp.query}"
                      </div>
                    </div>
                  )}
                  {/* {resp.thoughtTime !== null && (
                    <div style={styles.thoughtTag}>
                      ⚡ {resp.thoughtTime}s
                    </div>
                  )} */}
                  <div style={styles.scrollBody}>
                    {formatText(displayText)}
                  </div>
                  {resp.citations && resp.citations.length > 0 && (
                    <div style={styles.citationsContainer}>
                      <h5 style={styles.citationsTitle}>SOURCES</h5>
                      <div style={styles.citationsList}>
                        {resp.citations.map((cit, cidx) => (
                          <div key={cidx} style={styles.citationBadge}>
                            <span style={styles.citationNum}>{cidx + 1}</span>
                            <span style={styles.citationName}>{cit.source}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
            {/* Scroll-to-bottom sentinel */}
            <div ref={scrollBottomRef} style={{ height: '1px' }} />
          </div>
        </div>
      )}

      {/* Error toast — appears above the query panel for rate-limit & API errors */}
      {errorToast && (
        <div style={styles.errorToast} className="chat-error-toast">
          <span style={styles.errorIcon}>⚠</span>
          <span style={styles.errorMsg}>{errorToast}</span>
          <button style={styles.errorClose} onClick={() => setErrorToast(null)}>✕</button>
        </div>
      )}

      {/* Floating Query Console Panel */}
      <div style={styles.inputOverlay} className="chat-input-panel">
        <div style={styles.inputHeader}>
          <span style={styles.inputTitle}>WIZARD QUERY DECK</span>
          <button style={styles.muteBtn} onClick={toggleMute}>
            {isMuted ? (
              <>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                  <line x1="22" y1="9" x2="16" y2="15"></line>
                  <line x1="16" y1="9" x2="22" y2="15"></line>
                </svg>
                Play Voice
              </>
            ) : (
              <>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon>
                  <path d="M15.54 8.46a5 5 0 0 1 0 7.07"></path>
                  <path d="M19.07 4.93a10 10 0 0 1 0 14.14"></path>
                </svg>
                Speaking
              </>
            )}
          </button>
        </div>

        {/* Inline loading row — shown inside the panel while fetching */}
        {loading && (
          <div style={styles.inlineLoading}>
            <div style={styles.spinner} />
            <span style={styles.loadingText}>Searching... ({thoughtSecs}s)</span>
          </div>
        )}
        <form onSubmit={handleQuerySubmit} style={styles.inputForm}>
          <input
            type="text"
            placeholder="Search book archives..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            style={styles.input}
            disabled={loading}
          />
          <button type="submit" style={styles.sendBtn} disabled={loading || !query.trim()}>
            ➔
          </button>
        </form>
      </div>
    </div>
  );
}

const styles = {
  container: {
    width: '100vw',
    height: '100vh',
    position: 'relative',
    overflow: 'hidden',
  },
  canvasContainer: {
    width: '100%',
    height: '100%',
    position: 'absolute',
    top: 0,
    left: 0,
    zIndex: 1,
    /* Shift scene to the right so wizard sits on right half */
    transform: 'translateX(22%)',
  },
  /* Error toast banner above the query panel */
  errorToast: {
    position: 'absolute',
    bottom: '160px',
    left: '40px',
    width: '580px',
    backgroundColor: 'rgba(30, 10, 10, 0.95)',
    border: '1px solid rgba(255, 60, 60, 0.4)',
    borderLeft: '3px solid #ff3c3c',
    backdropFilter: 'blur(16px)',
    padding: '14px 18px',
    display: 'flex',
    alignItems: 'flex-start',
    gap: '12px',
    zIndex: 50,
    animation: 'fadeIn 0.3s ease',
  },
  errorIcon: {
    fontSize: '16px',
    flexShrink: 0,
    marginTop: '1px',
  },
  errorMsg: {
    fontFamily: 'var(--font-sans)',
    fontSize: '13px',
    color: '#ffb3b3',
    lineHeight: '1.5',
    flex: 1,
  },
  errorClose: {
    background: 'transparent',
    border: 'none',
    color: 'rgba(255,255,255,0.4)',
    cursor: 'pointer',
    fontSize: '13px',
    flexShrink: 0,
    padding: '0 2px',
  },
  /* Inline loading row inside the query panel */
  inlineLoading: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    padding: '10px 0 14px 0',
  },
  spinner: {
    width: '40px',
    height: '40px',
    border: '3px solid rgba(255, 111, 0, 0.1)',
    borderTop: '3px solid #ff6f00',
    borderRadius: '50%',
    animation: 'spin 1s linear infinite',
  },
  loadingText: {
    fontFamily: 'var(--font-accent)',
    fontSize: '13px',
    fontWeight: '700',
    color: '#ff6f00',
    letterSpacing: '2px',
    textTransform: 'uppercase',
  },
  floatingScroll: {
    position: 'absolute',
    top: '80px',
    left: '40px',
    width: '580px',
    maxHeight: 'calc(100vh - 220px)',
    backgroundColor: 'rgba(18, 18, 22, 0.92)',
    backdropFilter: 'blur(24px)',
    border: '1px solid rgba(255, 111, 0, 0.3)',
    boxShadow: '0 30px 70px rgba(0, 0, 0, 0.9), 0 0 30px rgba(255, 111, 0, 0.06)',
    zIndex: 40,
    display: 'flex',
    flexDirection: 'column',
    transition: 'all 0.4s ease',
  },
  scrollHeader: {
    padding: '16px 20px',
    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: 'rgba(0, 0, 0, 0.2)',
  },
  scrollHeaderLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
  },
  scrollDot: {
    color: '#ff6f00',
    fontSize: '10px',
  },
  scrollLabel: {
    fontFamily: 'var(--font-accent)',
    fontSize: '11px',
    fontWeight: '700',
    letterSpacing: '1.5px',
    color: '#ffffff',
  },
  closeBtn: {
    backgroundColor: 'transparent',
    border: 'none',
    color: 'var(--text-secondary)',
    fontSize: '11px',
    cursor: 'pointer',
    fontFamily: 'var(--font-accent)',
    letterSpacing: '0.5px',
  },
  muteBtn: {
    backgroundColor: 'transparent',
    border: 'none',
    color: '#ff8f00',
    fontSize: '11px',
    cursor: 'pointer',
    fontFamily: 'var(--font-accent)',
    letterSpacing: '0.5px',
    display: 'flex',
    alignItems: 'center',
    gap: '4px',
  },
  scrollContent: {
    padding: '24px 24px 20px 24px',
    overflowY: 'auto',
    flex: 1,
  },
  responseBlock: {
    // each Q&A entry in the history list
  },
  /* Right-aligned row wrapper for the user query bubble */
  queryRow: {
    display: 'flex',
    justifyContent: 'flex-end',
    marginBottom: '16px',
  },
  scrollQuery: {
    fontFamily: 'var(--font-sans)',
    fontSize: '13px',
    fontWeight: '500',
    color: '#ffffff',
    backgroundColor: 'rgba(255, 111, 0, 0.08)',
    padding: '10px 14px',
    borderRight: '2px solid #ff6f00',
    borderRadius: '6px 0 0 6px',
    maxWidth: '85%',
    textAlign: 'right',
  },
  queryLabel: {
    color: '#ff6f00',
    fontWeight: '700',
  },
  thoughtTag: {
    fontFamily: 'var(--font-accent)',
    fontSize: '9px',
    fontWeight: '700',
    color: '#ff6f00',
    letterSpacing: '1px',
    marginBottom: '20px',
  },
  scrollBody: {
    fontFamily: 'var(--font-sans)',
    fontSize: '14px',
    color: '#d4d4d8',
    lineHeight: '1.6',
    marginBottom: '24px',
  },
  paragraph: {
    marginBottom: '12px',
  },
  listItem: {
    marginLeft: '20px',
    marginBottom: '8px',
  },
  citationsContainer: {
    borderTop: '1px solid rgba(255, 255, 255, 0.05)',
    paddingTop: '20px',
  },
  citationsTitle: {
    fontFamily: 'var(--font-accent)',
    fontSize: '10px',
    fontWeight: '700',
    letterSpacing: '1px',
    color: 'var(--text-secondary)',
    marginBottom: '10px',
  },
  citationsList: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '8px',
  },
  citationBadge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '6px',
    backgroundColor: 'rgba(255, 111, 0, 0.05)',
    border: '1px solid rgba(255, 111, 0, 0.15)',
    padding: '4px 10px',
    borderRadius: '2px',
  },
  citationNum: {
    fontSize: '9px',
    fontWeight: '700',
    color: '#ff6f00',
  },
  citationName: {
    fontSize: '11px',
    color: '#e4e4e7',
  },
  /* Floating Input Form overlays on the left side of the screen */
  inputOverlay: {
    position: 'absolute',
    bottom: '40px',
    left: '40px',
    width: '580px',
    backgroundColor: 'rgba(18, 18, 22, 0.88)',
    backdropFilter: 'blur(24px)',
    border: '1px solid rgba(255, 111, 0, 0.28)',
    borderRadius: 'var(--radius-sharp)',
    padding: '20px 24px',
    boxShadow: '0 20px 50px rgba(0, 0, 0, 0.85), 0 0 25px rgba(255, 111, 0, 0.06)',
    zIndex: 40,
  },
  inputHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '14px',
  },
  inputTitle: {
    fontFamily: 'var(--font-accent)',
    fontSize: '10px',
    fontWeight: '700',
    color: 'var(--text-secondary)',
    letterSpacing: '1.5px',
  },
  inputForm: {
    display: 'flex',
    alignItems: 'center',
    backgroundColor: 'rgba(10, 10, 12, 0.8)',
    border: '1px solid rgba(255, 255, 255, 0.08)',
    position: 'relative',
    borderRadius: 'var(--radius-sharp)',
  },
  input: {
    width: '100%',
    backgroundColor: 'transparent',
    border: 'none',
    color: '#ffffff',
    padding: '14px 50px 14px 18px',
    fontSize: '13px',
    outline: 'none',
    fontFamily: 'var(--font-sans)',
  },
  sendBtn: {
    position: 'absolute',
    right: '14px',
    backgroundColor: 'transparent',
    border: 'none',
    color: '#ff8f00',
    fontSize: '18px',
    cursor: 'pointer',
    outline: 'none',
    lineHeight: 1,
  },
  badge: {
    fontSize: '9px',
    color: '#ff8f00',
    fontFamily: 'var(--font-accent)',
    letterSpacing: '1.5px',
    fontWeight: '700',
    textTransform: 'uppercase',
    textShadow: '0 0 6px rgba(255, 111, 0, 0.4)',
  },
};
