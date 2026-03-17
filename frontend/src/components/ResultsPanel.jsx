import React from 'react';
import { TrendingUp, Brain, Users, Shield, Package, AlertTriangle } from 'lucide-react';

// Circular gauge for probabilities
const GaugeBar = ({ value, color, label }) => {
  const pct = Math.min(100, Math.max(0, value * 100));
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between text-xs">
        <span className="text-white/50">{label}</span>
        <span className="font-bold font-mono" style={{ color }}>{(pct).toFixed(1)}%</span>
      </div>
      <div className="h-2 rounded-full bg-white/10 overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-1000"
          style={{ width: `${pct}%`, background: `linear-gradient(90deg, ${color}80, ${color})` }}
        />
      </div>
    </div>
  );
};

const RiskMeter = ({ score }) => {
  const pct = score * 100;
  const color = score > 0.8 ? '#FF4444' : score > 0.6 ? '#FF6B6B' : score > 0.35 ? '#FFD700' : '#00C896';
  return (
    <div className="relative pt-2">
      <div className="flex justify-between text-xs text-white/40 mb-1">
        <span>Low</span><span>Medium</span><span>High</span>
      </div>
      <div className="h-3 rounded-full overflow-hidden relative" style={{ background: 'linear-gradient(90deg, #00C896, #FFD700, #FF6B6B)' }}>
        <div
          className="absolute top-1/2 -translate-y-1/2 w-4 h-4 rounded-full border-2 border-white shadow-lg"
          style={{ left: `calc(${pct}% - 8px)`, background: color, boxShadow: `0 0 8px ${color}` }}
        />
      </div>
      <div className="text-center mt-2">
        <span className="text-2xl font-bold font-mono" style={{ color }}>{pct.toFixed(1)}%</span>
      </div>
    </div>
  );
};

// Model output cards
const PurchaseCard = ({ data }) => (
  <div className="glass-card p-4 space-y-3" style={{ borderColor: '#4A9EFF30' }}>
    <div className="flex items-center gap-2">
      <div className="w-8 h-8 rounded-lg bg-blue-500/20 flex items-center justify-center">
        <TrendingUp size={16} className="text-blue-400" />
      </div>
      <div>
        <p className="text-sm font-semibold text-white">Purchase Prediction</p>
        <span className="badge text-xxs" style={{ background: '#4A9EFF20', color: '#4A9EFF', border: '1px solid #4A9EFF30' }}>
          {data.confidence?.toUpperCase()}
        </span>
      </div>
    </div>
    <GaugeBar value={data.purchase_probability} color="#4A9EFF" label="Purchase Probability" />
    {data.factors && (
      <div className="space-y-1.5 pt-1">
        {Object.entries(data.factors).map(([k, v]) => (
          <div key={k} className="flex justify-between text-xs">
            <span className="text-white/40">{k.replace(/_/g, ' ')}</span>
            <span className="font-mono text-blue-400/80">{v.toFixed(3)}</span>
          </div>
        ))}
      </div>
    )}
  </div>
);

const RecommendCard = ({ data }) => (
  <div className="glass-card p-4 space-y-3" style={{ borderColor: '#00C89630' }}>
    <div className="flex items-center gap-2">
      <div className="w-8 h-8 rounded-lg bg-emerald-500/20 flex items-center justify-center">
        <Brain size={16} className="text-emerald-400" />
      </div>
      <div>
        <p className="text-sm font-semibold text-white">Recommendations</p>
        <span className="badge" style={{ background: '#00C89620', color: '#00C896', border: '1px solid #00C89630' }}>
          {data.user_tier?.toUpperCase()}
        </span>
      </div>
    </div>
    <div className="space-y-1.5">
      {(data.scored_recommendations || []).map(({ product, score }, i) => (
        <div key={product} className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Package size={12} className="text-emerald-400/60" />
            <span className="text-sm text-white/80">{product}</span>
          </div>
          <span className="text-xs font-mono text-emerald-400/70">{(score * 100).toFixed(0)}%</span>
        </div>
      ))}
    </div>
  </div>
);

const SegmentCard = ({ data }) => {
  const segmentColorMap = {
    'Premium Champion': '#FFD700',
    'Growth Potential': '#00C896',
    'Regular Loyal': '#4A9EFF',
    'Budget Conscious': '#A78BFA',
    'At Risk': '#FF6B6B',
  };
  const color = segmentColorMap[data.customer_segment] || '#888';
  return (
    <div className="glass-card p-4 space-y-3" style={{ borderColor: color + '30' }}>
      <div className="flex items-center gap-2">
        <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: color + '20' }}>
          <Users size={16} style={{ color }} />
        </div>
        <p className="text-sm font-semibold text-white">Customer Segment</p>
      </div>
      <div className="text-center py-2">
        <p className="text-2xl font-bold" style={{ color }}>{data.customer_segment}</p>
        <p className="text-xs text-white/40 mt-1">{data.segment_description}</p>
      </div>
      <div className="flex items-center justify-between text-xs">
        <span className="text-white/40">Score</span>
        <span className="font-mono font-bold" style={{ color }}>{data.composite_score}</span>
      </div>
      <div className="flex items-center justify-between text-xs">
        <span className="text-white/40">Percentile</span>
        <span className="font-mono text-white/70">Top {100 - data.percentile}%</span>
      </div>
    </div>
  );
};

const FraudCard = ({ data }) => (
  <div className="glass-card p-4 space-y-3" style={{ borderColor: '#FF6B6B30' }}>
    <div className="flex items-center gap-2">
      <div className="w-8 h-8 rounded-lg bg-red-500/20 flex items-center justify-center">
        <Shield size={16} className="text-red-400" />
      </div>
      <div>
        <p className="text-sm font-semibold text-white">Fraud Detection</p>
        <span className="badge" style={{
          background: data.fraud_risk_score > 0.6 ? '#FF6B6B25' : '#00C89620',
          color: data.fraud_risk_score > 0.6 ? '#FF6B6B' : '#00C896',
          border: `1px solid ${data.fraud_risk_score > 0.6 ? '#FF6B6B' : '#00C896'}30`,
        }}>
          {data.risk_level?.toUpperCase()}
        </span>
      </div>
    </div>
    <RiskMeter score={data.fraud_risk_score} />
    <div className="pt-1 space-y-1.5">
      {Object.entries(data.risk_signals || {}).map(([k, v]) => (
        <div key={k} className="flex justify-between text-xs">
          <span className="text-white/40">{k.replace(/_/g, ' ')}</span>
          <span className="font-mono" style={{ color: v > 0.5 ? '#FF6B6B' : '#FFD700' }}>{(v * 100).toFixed(1)}%</span>
        </div>
      ))}
    </div>
    {data.recommended_action && (
      <div className="rounded-lg p-2 text-center text-xs font-semibold"
        style={{
          background: data.fraud_risk_score > 0.6 ? '#FF6B6B15' : '#00C89615',
          color: data.fraud_risk_score > 0.6 ? '#FF6B6B' : '#00C896',
          border: `1px solid ${data.fraud_risk_score > 0.6 ? '#FF6B6B' : '#00C896'}30`,
        }}>
        {data.recommended_action}
      </div>
    )}
  </div>
);

const MODEL_CARDS = {
  purchase_model: PurchaseCard,
  recommendation_model: RecommendCard,
  segmentation_model: SegmentCard,
  fraud_model: FraudCard,
};

export default function ResultsPanel({ results }) {
  if (!results || Object.keys(results).length === 0) {
    return (
      <div className="text-center py-16 text-white/30">
        <TrendingUp size={36} className="mx-auto mb-3 opacity-30" />
        <p className="text-sm">Model predictions will appear here after execution</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 animate-slide-up">
      {Object.entries(results).map(([model, data]) => {
        const Card = MODEL_CARDS[model];
        if (!Card || !data) return null;
        return <Card key={model} data={data} />;
      })}
    </div>
  );
}
