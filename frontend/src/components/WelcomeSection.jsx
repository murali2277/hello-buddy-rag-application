import React from 'react';

export default function WelcomeSection({ onStart }) {
  return (
    <div style={styles.container} className="fade-in welcome-container">
      {/* Decorative large outline background watermark for visual density (Maximalism) */}
      <div style={styles.watermark}>SEC_RAG</div>

      <div style={styles.centerCard} className="welcome-card">
        {/* Decorative corner brackets (Cyberpunk aesthetic) */}
        <div style={{ ...styles.bracket, ...styles.bracketTL }} />
        <div style={{ ...styles.bracket, ...styles.bracketTR }} />
        <div style={{ ...styles.bracket, ...styles.bracketBL }} />
        <div style={{ ...styles.bracket, ...styles.bracketBR }} />

        {/* Brand / Logo Title */}
        <div style={styles.titleWrapper}>
          <h1 style={styles.title} className="welcome-title">hello buddy</h1>
          <div style={styles.titleBadge}>v1.2.0-secure</div>
        </div>
        
        {/* Description line */}
        <p style={styles.description}>
          An intelligent cybersecurity teaching assistant querying 24 reference books in real time.
        </p>

        {/* High-density live database metrics grid (Maximalism) */}
        <div style={styles.metricsGrid} className="welcome-metrics-grid">
          <div style={styles.metricCard} className="welcome-metric-card">
            <div style={styles.metricVal} className="welcome-metric-val">24</div>
            <div style={styles.metricLbl}>CORPUS BOOKS</div>
          </div>
          <div style={styles.metricCard} className="welcome-metric-card">
            <div style={styles.metricVal} className="welcome-metric-val">15,482</div>
            <div style={styles.metricLbl}>VECTORS INDEXED</div>
          </div>
          <div style={styles.metricCard} className="welcome-metric-card">
            <div style={styles.metricVal} className="welcome-metric-val">3,072</div>
            <div style={styles.metricLbl}>DIMENSIONS</div>
          </div>
        </div>

        {/* Neon Orange Sharp Action button */}
        <button style={styles.button} onClick={onStart} className="start-btn welcome-button">
          EXECUTE DISCUSSION PROTOCOL &gt;&gt;
        </button>
      </div>
    </div>
  );
}

const styles = {
  container: {
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    flex: 1,
    padding: '40px 20px',
    width: '100%',
    position: 'relative',
    zIndex: 10,
  },
  watermark: {
    position: 'absolute',
    fontFamily: 'var(--font-accent)',
    fontSize: '180px',
    fontWeight: '900',
    color: 'transparent',
    WebkitTextStroke: '1.5px rgba(255, 111, 0, 0.04)',
    letterSpacing: '10px',
    pointerEvents: 'none',
    zIndex: -1,
    transform: 'rotate(-4deg)',
    userSelect: 'none',
  },
  centerCard: {
    width: '100%',
    maxWidth: '800px',
    backgroundColor: 'var(--bg-panel)',
    backdropFilter: 'blur(30px)',
    border: '1px solid rgba(255, 111, 0, 0.25)', // Colored glowing border
    borderRadius: 'var(--radius-sharp)', // Pure sharp corners
    padding: '50px 48px',
    position: 'relative',
    boxShadow: '0 25px 60px rgba(0, 0, 0, 0.8), 0 0 40px rgba(255, 111, 0, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.03)',
  },
  statusBar: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderBottom: '1px solid rgba(255, 111, 0, 0.15)',
    paddingBottom: '12px',
    marginBottom: '32px',
  },
  statusLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
  },
  statusBlink: {
    color: '#00ff66',
    fontSize: '12px',
    textShadow: '0 0 6px #00ff66',
  },
  statusText: {
    fontFamily: 'var(--font-accent)',
    fontSize: '11px',
    fontWeight: '600',
    color: 'var(--text-secondary)',
    letterSpacing: '1px',
  },
  statusRight: {
    display: 'flex',
    alignItems: 'center',
  },
  titleWrapper: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: '16px',
    marginBottom: '12px',
  },
  title: {
    fontFamily: 'var(--font-serif)',
    fontSize: '60px',
    fontWeight: '400',
    letterSpacing: '-1.5px',
    color: '#ffffff',
    textShadow: '0 0 35px rgba(255, 111, 0, 0.35)',
    lineHeight: '1.1',
  },
  titleBadge: {
    backgroundColor: 'var(--accent-glow)',
    border: '1px solid var(--accent-color)',
    color: 'var(--accent-color)',
    fontFamily: 'var(--font-accent)',
    fontSize: '10px',
    fontWeight: '700',
    textTransform: 'uppercase',
    letterSpacing: '1px',
    padding: '3px 8px',
    marginTop: '10px',
  },
  description: {
    fontFamily: 'var(--font-sans)',
    fontSize: '16px',
    color: 'var(--text-secondary)',
    lineHeight: '1.6',
    marginBottom: '40px',
  },
  metricsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(3, 1fr)',
    gap: '16px',
    marginBottom: '40px',
  },
  metricCard: {
    backgroundColor: 'rgba(255, 111, 0, 0.02)',
    border: '1px solid rgba(255, 111, 0, 0.1)',
    padding: '16px',
    textAlign: 'center',
    transition: 'border 0.2s ease',
  },
  metricVal: {
    fontFamily: 'var(--font-accent)',
    fontSize: '22px',
    fontWeight: '700',
    color: '#ffffff',
    marginBottom: '4px',
  },
  metricLbl: {
    fontFamily: 'var(--font-sans)',
    fontSize: '10px',
    color: 'var(--text-muted)',
    fontWeight: '600',
    letterSpacing: '0.5px',
  },
  button: {
    width: '100%',
    backgroundColor: '#ff6f00',
    color: '#ffffff',
    border: 'none',
    borderRadius: 'var(--radius-sharp)',
    padding: '18px',
    fontFamily: 'var(--font-accent)',
    fontSize: '14px',
    fontWeight: '700',
    letterSpacing: '3px',
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    boxShadow: '0 4px 20px rgba(255, 111, 0, 0.45)',
    outline: 'none',
    textAlign: 'center',
    marginBottom: '20px',
  },
  warningNotice: {
    fontSize: '10px',
    color: 'var(--text-muted)',
    fontFamily: 'var(--font-accent)',
    letterSpacing: '0.5px',
    textAlign: 'center',
  },
  /* Corner Brackets Styles */
  bracket: {
    position: 'absolute',
    width: '12px',
    height: '12px',
    borderColor: 'var(--accent-color)',
    borderStyle: 'solid',
    pointerEvents: 'none',
  },
  bracketTL: {
    top: '16px',
    left: '16px',
    borderWidth: '2px 0 0 2px',
  },
  bracketTR: {
    top: '16px',
    right: '16px',
    borderWidth: '2px 2px 0 0',
  },
  bracketBL: {
    bottom: '16px',
    left: '16px',
    borderWidth: '0 0 2px 2px',
  },
  bracketBR: {
    bottom: '16px',
    right: '16px',
    borderWidth: '0 2px 2px 0',
  },
};
