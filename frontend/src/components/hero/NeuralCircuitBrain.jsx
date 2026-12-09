import { Upload, Loader2 } from 'lucide-react';
import './NeuralCircuitBrain.css';

// Coordinates in 520x440 viewBox — central chip at (206..302, 138..234)
const TRACES = [
  // Top crown traces (left to right)
  { d: 'M 218 138 L 218 112 L 172 66 L 152 66', end: [152, 66], delay: '0s', rev: false },
  { d: 'M 230 138 L 230 100 L 194 64 L 194 46', end: [194, 46], delay: '0.4s', rev: true },
  { d: 'M 242 138 L 242 82 L 232 42', end: [232, 42], delay: '0.8s', rev: false },
  { d: 'M 254 138 L 254 68 L 266 38', end: [266, 38], delay: '1.2s', rev: true },
  { d: 'M 266 138 L 266 86 L 298 54 L 298 42', end: [298, 42], delay: '1.6s', rev: false },
  { d: 'M 278 138 L 278 96 L 332 54', end: [332, 54], delay: '0.3s', rev: true },
  { d: 'M 290 138 L 290 108 L 352 68 L 368 68', end: [368, 68], delay: '0.9s', rev: false },
  { d: 'M 300 138 L 318 120 L 364 88 L 392 88', end: [392, 88], delay: '1.4s', rev: true },

  // Left frontal lobe traces (top to bottom)
  { d: 'M 206 146 L 174 146 L 128 100 L 112 100', end: [112, 100], delay: '0.2s', rev: false },
  { d: 'M 206 156 L 160 156 L 114 122 L 86 122', end: [86, 122], delay: '0.7s', rev: true },
  { d: 'M 206 168 L 146 168 L 106 148 L 68 148', end: [68, 148], delay: '1.1s', rev: false },
  { d: 'M 206 180 L 136 180 L 96 174 L 54 174', end: [54, 174], delay: '1.5s', rev: true },
  { d: 'M 206 192 L 142 192 L 102 204 L 54 204', end: [54, 204], delay: '0.5s', rev: false },
  { d: 'M 206 204 L 154 204 L 114 232 L 72 232', end: [72, 232], delay: '1.0s', rev: true },
  { d: 'M 206 216 L 166 216 L 126 256 L 94 256', end: [94, 256], delay: '1.7s', rev: false },
  { d: 'M 206 226 L 178 226 L 142 278 L 122 278', end: [122, 278], delay: '0.6s', rev: true },

  // Right parietal & occipital lobe traces (top to bottom)
  { d: 'M 302 146 L 342 146 L 386 110 L 418 110', end: [418, 110], delay: '0.35s', rev: false },
  { d: 'M 302 158 L 354 158 L 404 134 L 442 134', end: [442, 134], delay: '0.85s', rev: true },
  { d: 'M 302 170 L 368 170 L 420 162 L 460 162', end: [460, 162], delay: '1.35s', rev: false },
  { d: 'M 302 182 L 378 182 L 430 192 L 468 192', end: [468, 192], delay: '1.85s', rev: true },
  { d: 'M 302 194 L 372 194 L 422 222 L 458 222', end: [458, 222], delay: '0.45s', rev: false },
  { d: 'M 302 206 L 360 206 L 406 248 L 442 248', end: [442, 248], delay: '1.05s', rev: true },
  { d: 'M 302 218 L 348 218 L 388 268 L 418 268', end: [418, 268], delay: '1.55s', rev: false },

  // Bottom temporal lobe traces
  { d: 'M 218 234 L 218 264 L 182 300 L 156 300', end: [156, 300], delay: '0.25s', rev: false },
  { d: 'M 232 234 L 232 276 L 204 316 L 188 316', end: [188, 316], delay: '0.95s', rev: true },
  { d: 'M 246 234 L 246 292 L 228 328', end: [228, 328], delay: '1.45s', rev: false },

  // Cerebellum striated fold traces (bottom-right)
  { d: 'M 300 230 L 336 266 L 362 292 L 418 292', end: [418, 292], delay: '0.65s', rev: false },
  { d: 'M 290 234 L 330 274 L 352 308 L 406 308', end: [406, 308], delay: '1.15s', rev: true },
  { d: 'M 280 234 L 322 280 L 342 324 L 390 324', end: [390, 324], delay: '1.65s', rev: false },
  { d: 'M 270 234 L 312 284 L 332 340 L 372 340', end: [372, 340], delay: '0.15s', rev: true },

  // Brainstem parallel pathways descending downward
  { d: 'M 258 234 L 258 310 L 284 348 L 284 402', end: [284, 402], delay: '0.5s', rev: false },
  { d: 'M 268 234 L 268 304 L 298 344 L 298 414', end: [298, 414], delay: '1.1s', rev: false },
  { d: 'M 278 234 L 278 298 L 312 340 L 312 406', end: [312, 406], delay: '1.7s', rev: true },
];

const CHIP_PINS = [];
for (let r = 0; r < 6; r++) {
  for (let c = 0; c < 6; c++) {
    if (r >= 2 && r <= 3 && c >= 2 && c <= 3) continue;
    CHIP_PINS.push({ x: 222 + c * 12, y: 154 + r * 12, delay: `${((r + c) % 5) * 0.35}s` });
  }
}

export default function NeuralCircuitBrain({ onClick, uploading }) {
  return (
    <button
      onClick={onClick}
      className="neural-svg-wrap"
      title="Click to upload a document"
    >
      <div className="neural-svg-aura" />
      <div className="neural-radar" />
      <div className="neural-radar delay" />

      <svg
        viewBox="0 0 520 440"
        className="neural-svg"
        aria-label="Animated Neural Circuit Brain"
      >
        <defs>
          <linearGradient id="circuitStroke" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#10b981" />
            <stop offset="50%" stopColor="#22d3ee" />
            <stop offset="100%" stopColor="#818cf8" />
          </linearGradient>

          <linearGradient id="pulseStroke" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#6ee7b7" />
            <stop offset="50%" stopColor="#67e8f9" />
            <stop offset="100%" stopColor="#a5b4fc" />
          </linearGradient>

          <filter id="nodeGlow" x="-60%" y="-60%" width="220%" height="220%">
            <feGaussianBlur stdDeviation="3.2" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        <g>
          {TRACES.map((trace, i) => (
            <g key={i}>
              <path d={trace.d} className="circuit-base-path" />
              <path
                d={trace.d}
                className={`circuit-pulse-path ${trace.rev ? 'reverse' : ''}`}
                style={{ animationDelay: trace.delay }}
                filter="url(#nodeGlow)"
              />
            </g>
          ))}
        </g>

        <g filter="url(#nodeGlow)">
          {TRACES.map((trace, i) => (
            <g
              key={i}
              className="circuit-node"
              style={{ animationDelay: trace.delay }}
            >
              <circle
                cx={trace.end[0]}
                cy={trace.end[1]}
                r="5.5"
                fill="rgba(34, 211, 238, 0.25)"
              />
              <circle
                cx={trace.end[0]}
                cy={trace.end[1]}
                r="2.8"
                fill="#67e8f9"
              />
            </g>
          ))}
        </g>

        <g>
          <rect
            x="206"
            y="138"
            width="96"
            height="96"
            rx="12"
            fill="rgba(11, 15, 28, 0.9)"
            stroke="url(#circuitStroke)"
            strokeWidth="2.4"
            filter="url(#nodeGlow)"
          />

          {CHIP_PINS.map((pin, idx) => (
            <circle
              key={idx}
              cx={pin.x}
              cy={pin.y}
              r="2"
              fill="#38bdf8"
              className="chip-pin-dot"
              style={{ animationDelay: pin.delay }}
            />
          ))}

          <rect
            x="236"
            y="168"
            width="36"
            height="36"
            rx="7"
            fill="url(#circuitStroke)"
            className="chip-core-rect"
            filter="url(#nodeGlow)"
          />
        </g>
      </svg>

      <span className="neural-upload-badge glass-panel">
        {uploading ? <Loader2 size={14} className="anim-spin" /> : <Upload size={14} />}
        <span>{uploading ? 'Indexing...' : 'Drop or Click'}</span>
      </span>
    </button>
  );
}
