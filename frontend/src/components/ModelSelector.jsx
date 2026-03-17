import React from 'react';
import { Brain, Cpu, TrendingUp, Shield } from 'lucide-react';

const MODELS = [
  {
    id: 'purchase_model',
    name: 'Purchase Prediction',
    icon: TrendingUp,
    description: 'Predicts purchase probability using engagement & customer value signals',
    features: ['age', 'engagement_score', 'customer_value'],
    color: '#4A9EFF',
    gradient: 'from-blue-500/20 to-blue-600/5',
  },
  {
    id: 'recommendation_model',
    name: 'Product Recommendation',
    icon: Brain,
    description: 'Recommends products based on spend patterns and purchase history',
    features: ['purchase_history', 'avg_spend', 'engagement_score'],
    color: '#00C896',
    gradient: 'from-emerald-500/20 to-emerald-600/5',
  },
  {
    id: 'segmentation_model',
    name: 'Customer Segmentation',
    icon: Cpu,
    description: 'Segments customers into behavioral tiers using value metrics',
    features: ['age', 'avg_spend', 'customer_value'],
    color: '#A78BFA',
    gradient: 'from-violet-500/20 to-violet-600/5',
  },
  {
    id: 'fraud_model',
    name: 'Fraud Detection',
    icon: Shield,
    description: 'Detects anomalous patterns using velocity and spend signals',
    features: ['purchase_count', 'engagement_score', 'avg_spend'],
    color: '#FF6B6B',
    gradient: 'from-red-500/20 to-red-600/5',
  },
];

export default function ModelSelector({ selectedModels, onToggle }) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-white">Select Models</h2>
        <span className="badge text-xs" style={{ background: 'rgba(74,158,255,0.15)', color: '#4A9EFF', border: '1px solid rgba(74,158,255,0.3)' }}>
          {selectedModels.length} / {MODELS.length} selected
        </span>
      </div>

      {MODELS.map((model) => {
        const Icon = model.icon;
        const isSelected = selectedModels.includes(model.id);

        return (
          <button
            key={model.id}
            onClick={() => onToggle(model.id)}
            className={`w-full text-left p-4 rounded-xl border transition-all duration-200 cursor-pointer
              ${isSelected
                ? 'border-current bg-gradient-to-br'
                : 'border-white/10 bg-white/3 hover:bg-white/5 hover:border-white/20'
              }`}
            style={isSelected ? {
              borderColor: model.color + '60',
              background: `linear-gradient(135deg, ${model.color}15, ${model.color}05)`,
              boxShadow: `0 0 20px ${model.color}15`,
            } : {}}
          >
            <div className="flex items-start gap-3">
              {/* Checkbox */}
              <div
                className="flex-shrink-0 w-5 h-5 rounded-md border-2 flex items-center justify-center mt-0.5 transition-all"
                style={isSelected ? {
                  borderColor: model.color,
                  background: model.color,
                } : { borderColor: 'rgba(255,255,255,0.2)' }}
              >
                {isSelected && (
                  <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                )}
              </div>

              {/* Icon */}
              <div
                className="flex-shrink-0 w-9 h-9 rounded-lg flex items-center justify-center"
                style={{ background: `${model.color}20`, border: `1px solid ${model.color}30` }}
              >
                <Icon size={18} style={{ color: model.color }} />
              </div>

              {/* Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-semibold text-sm text-white">{model.name}</span>
                </div>
                <p className="text-xs text-white/50 leading-relaxed">{model.description}</p>
                {isSelected && (
                  <div className="flex flex-wrap gap-1 mt-2">
                    {model.features.map(f => (
                      <span key={f} className="text-xs px-2 py-0.5 rounded-full"
                        style={{ background: `${model.color}20`, color: model.color, border: `1px solid ${model.color}30` }}>
                        {f.replace(/_/g, ' ')}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </button>
        );
      })}
    </div>
  );
}
