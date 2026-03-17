import React from 'react';
import { Activity, Zap, Database, Clock, BarChart2, TrendingUp } from 'lucide-react';

const StatCard = ({ icon: Icon, label, value, unit = '', color = '#4A9EFF', sublabel }) => (
  <div className="glass-card p-4 flex items-start gap-3">
    <div
      className="w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0"
      style={{ background: `${color}20`, border: `1px solid ${color}30` }}
    >
      <Icon size={18} style={{ color }} />
    </div>
    <div className="flex-1 min-w-0">
      <p className="text-xs text-white/40 mb-0.5">{label}</p>
      <p className="text-2xl font-bold text-white font-mono leading-none">
        {value}
        {unit && <span className="text-sm font-normal text-white/40 ml-1">{unit}</span>}
      </p>
      {sublabel && <p className="text-xs text-white/30 mt-0.5">{sublabel}</p>}
    </div>
  </div>
);

export default function MetricsPanel({ metrics }) {
  if (!metrics) {
    return (
      <div className="text-center py-12 text-white/30">
        <Activity size={32} className="mx-auto mb-3 opacity-30" />
        <p className="text-sm">Run an execution to see metrics</p>
      </div>
    );
  }

  const cacheHitColor =
    metrics.cache_hit_rate > 50 ? '#00C896' :
    metrics.cache_hit_rate > 20 ? '#FFD700' : '#FF6B6B';

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <StatCard
          icon={Activity}
          label="Total Features"
          value={metrics.total_features_executed}
          color="#4A9EFF"
          sublabel={`${metrics.total_features_requested} requested`}
        />
        <StatCard
          icon={Database}
          label="Cache Reused"
          value={metrics.features_from_cache}
          color="#FFD700"
          sublabel={`${metrics.features_computed_fresh} freshly computed`}
        />
        <StatCard
          icon={Zap}
          label="Parallel Tasks"
          value={metrics.max_parallel_tasks}
          color="#A78BFA"
          sublabel={`${metrics.parallel_waves} execution waves`}
        />
        <StatCard
          icon={Clock}
          label="Execution Time"
          value={metrics.total_execution_time_ms}
          unit="ms"
          color="#00C896"
          sublabel={`Inference: ${metrics.model_inference_time_ms} ms`}
        />
        <StatCard
          icon={BarChart2}
          label="Cache Hit Rate"
          value={`${metrics.cache_hit_rate}%`}
          color={cacheHitColor}
          sublabel="Global session rate"
        />
        <StatCard
          icon={TrendingUp}
          label="Computed Fresh"
          value={metrics.features_computed_fresh}
          color="#FF6B6B"
          sublabel="No cache available"
        />
      </div>

      {/* Wave breakdown */}
      <div className="glass-card p-4">
        <p className="text-xs font-semibold text-white/50 uppercase tracking-wider mb-3">Execution Waves</p>
        <div className="flex gap-2">
          {Array.from({ length: metrics.parallel_waves }).map((_, i) => (
            <div
              key={i}
              className="flex-1 h-8 rounded-lg flex items-center justify-center text-xs font-semibold"
              style={{
                background: `linear-gradient(135deg, rgba(74,158,255,${0.15 + i * 0.05}), rgba(0,200,150,${0.1 + i * 0.05}))`,
                border: '1px solid rgba(74,158,255,0.2)',
                color: '#4A9EFF',
              }}
            >
              Wave {i + 1}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
