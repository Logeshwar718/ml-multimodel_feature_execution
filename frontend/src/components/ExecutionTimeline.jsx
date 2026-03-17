import React from 'react';

const STATUS_COLORS = {
  computed: '#00C896',
  cached:   '#FFD700',
  error:    '#FF6B6B',
  pending:  '#888',
};

const WAVE_COLORS = [
  'rgba(74,158,255,0.25)',
  'rgba(0,200,150,0.25)',
  'rgba(167,139,250,0.25)',
  'rgba(255,215,0,0.25)',
  'rgba(255,107,107,0.25)',
];

export default function ExecutionTimeline({ timeline }) {
  if (!timeline || timeline.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-white/20 text-sm">
        <p>Execution timeline will appear here after running</p>
      </div>
    );
  }

  const maxEnd = Math.max(...timeline.map(t => t.end_ms), 1);
  const waveCount = Math.max(...timeline.map(t => t.wave), 0) + 1;

  // Group by wave for lane display
  const waves = {};
  timeline.forEach(t => {
    if (!waves[t.wave]) waves[t.wave] = [];
    waves[t.wave].push(t);
  });

  return (
    <div className="space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between text-xs text-white/40">
        <span>0 ms</span>
        <span className="font-mono">{maxEnd.toFixed(1)} ms total</span>
      </div>

      {/* Timeline bars grouped by wave */}
      <div className="space-y-2">
        {Object.entries(waves).map(([waveIdx, items]) => (
          <div key={waveIdx}>
            {/* Wave label */}
            <div className="flex items-center gap-2 mb-1.5">
              <div
                className="h-4 flex items-center px-2 rounded text-xs font-semibold text-white/50"
                style={{ background: WAVE_COLORS[parseInt(waveIdx) % WAVE_COLORS.length] }}
              >
                Wave {parseInt(waveIdx) + 1}
              </div>
              <div className="text-xs text-white/25">{items.length} feature{items.length > 1 ? 's' : ''} (parallel)</div>
            </div>

            {/* Feature bars */}
            <div className="space-y-1.5 pl-2">
              {items.map(item => {
                const startPct = (item.start_ms / maxEnd) * 100;
                const widthPct = Math.max(0.5, (item.duration_ms / maxEnd) * 100);
                const color = STATUS_COLORS[item.status] || '#888';

                return (
                  <div key={item.feature} className="flex items-center gap-2">
                    {/* Label */}
                    <div className="w-36 flex-shrink-0 text-xs text-white/50 text-right truncate" title={item.label}>
                      {item.label}
                    </div>
                    {/* Bar track */}
                    <div className="flex-1 h-5 bg-white/5 rounded relative overflow-hidden">
                      <div
                        className="absolute inset-y-0 rounded flex items-center px-1.5"
                        style={{
                          left: `${startPct}%`,
                          width: `${widthPct}%`,
                          minWidth: '2px',
                          background: `${color}30`,
                          borderLeft: `2px solid ${color}`,
                          transition: 'width 0.5s ease',
                        }}
                      >
                        {widthPct > 8 && (
                          <span className="text-xs font-mono whitespace-nowrap" style={{ color }}>
                            {item.from_cache ? 'cached' : `${item.duration_ms?.toFixed(1)}ms`}
                          </span>
                        )}
                      </div>
                    </div>
                    {/* Timing label */}
                    <div className="w-14 text-right flex-shrink-0 text-xs font-mono"
                      style={{ color }}>
                      {item.from_cache ? '⚡' : `${item.duration_ms?.toFixed(1)}ms`}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Time axis */}
      <div className="flex pt-1 border-t border-white/5">
        {Array.from({ length: 5 }, (_, i) => (
          <div key={i} className="flex-1 text-center text-xs text-white/25 font-mono">
            {((i / 4) * maxEnd).toFixed(1)}
          </div>
        ))}
      </div>

      {/* Summary row */}
      <div className="flex gap-4 text-xs pt-1">
        {[
          { label: 'Computed', color: '#00C896', count: timeline.filter(t => t.status === 'computed').length },
          { label: 'Cached', color: '#FFD700', count: timeline.filter(t => t.status === 'cached').length },
          { label: 'Error', color: '#FF6B6B', count: timeline.filter(t => t.status === 'error').length },
        ].map(({ label, color, count }) => count > 0 && (
          <div key={label} className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-full" style={{ background: color }} />
            <span className="text-white/40">{label}: {count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
