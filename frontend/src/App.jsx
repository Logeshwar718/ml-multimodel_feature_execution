import React, { useState, useCallback } from 'react';
import axios from 'axios';
import ModelSelector from './components/ModelSelector';
import UserDataForm from './components/UserDataForm';
import GraphVisualization from './components/GraphVisualization';
import ExecutionTimeline from './components/ExecutionTimeline';
import ResultsPanel from './components/ResultsPanel';
import MetricsPanel from './components/MetricsPanel';
import { Play, RefreshCw, Trash2, Activity, GitBranch, Clock, BarChart2, ChevronRight } from 'lucide-react';

const API_BASE = '/api/v1';

const DEFAULT_USER_DATA = {
  age: 30,
  browsing_time: 12,
  purchase_count: 4,
  purchase_history: 150,
  device_type: 'mobile',
  location: 'metro',
};

const tabs = [
  { id: 'graph',    label: 'DAG Graph',  icon: GitBranch },
  { id: 'timeline', label: 'Timeline',  icon: Clock },
  { id: 'results',  label: 'Results',   icon: BarChart2 },
  { id: 'metrics',  label: 'Metrics',   icon: Activity },
];

export default function App() {
  const [selectedModels, setSelectedModels] = useState(['purchase_model', 'recommendation_model']);
  const [userData, setUserData]             = useState(DEFAULT_USER_DATA);
  const [isExecuting, setIsExecuting]       = useState(false);
  const [execResult, setExecResult]         = useState(null);
  const [error, setError]                   = useState(null);
  const [activeTab, setActiveTab]           = useState('graph');
  const [useFreshCache, setUseFreshCache]   = useState(false);
  const [executionCount, setExecutionCount] = useState(0);

  const toggleModel = useCallback((modelId) => {
    setSelectedModels(prev =>
      prev.includes(modelId)
        ? prev.filter(m => m !== modelId)
        : [...prev, modelId]
    );
  }, []);

  const execute = async () => {
    if (selectedModels.length === 0) {
      setError('Please select at least one model.');
      return;
    }
    setIsExecuting(true);
    setError(null);

    try {
      const { data } = await axios.post(`${API_BASE}/execute`, {
        models: selectedModels,
        user_data: userData,
        fresh_run: useFreshCache && executionCount === 0,
        use_cache: true,
      });
      setExecResult(data);
      setExecutionCount(c => c + 1);
      // Auto-navigate to results on first run
      if (executionCount === 0) setActiveTab('graph');
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Execution failed';
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg));
    } finally {
      setIsExecuting(false);
    }
  };

  const clearCache = async () => {
    try {
      await axios.post(`${API_BASE}/cache/clear`);
      setExecutionCount(0);
      setExecResult(null);
    } catch (e) {}
  };

  const metrics   = execResult?.metrics;
  const timeline  = execResult?.execution_timeline;
  const graphData = execResult?.graph_data;
  const results   = execResult?.results;

  return (
    <div className="relative min-h-screen z-10">
      {/* Header */}
      <header className="border-b border-white/8 bg-black/20 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-screen-2xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center"
              style={{ background: 'linear-gradient(135deg, #4A9EFF, #00C896)', boxShadow: '0 0 20px rgba(74,158,255,0.4)' }}>
              <GitBranch size={18} className="text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold gradient-text leading-none">Feature Execution Engine</h1>
              <p className="text-xs text-white/35 mt-0.5">Dynamic Multi-Model ML Platform</p>
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs text-white/40">
            {execResult && (
              <>
                <span className="flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                  Last run: {metrics?.total_execution_time_ms}ms
                </span>
                <span>·</span>
                <span>{metrics?.features_from_cache} cached</span>
                <span>·</span>
                <span>{executionCount} execution{executionCount !== 1 ? 's' : ''}</span>
              </>
            )}
            <button
              onClick={clearCache}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs border border-white/10 hover:border-white/25 text-white/50 hover:text-white/80 transition-all"
              title="Clear cache & reset"
            >
              <Trash2 size={12} />
              Clear Cache
            </button>
          </div>
        </div>
      </header>

      <div className="max-w-screen-2xl mx-auto px-6 py-6">
        <div className="grid grid-cols-12 gap-6">

          {/* LEFT SIDEBAR */}
          <div className="col-span-3 space-y-4">
            {/* Model Selection */}
            <div className="glass-card p-5">
              <ModelSelector selectedModels={selectedModels} onToggle={toggleModel} />
            </div>

            {/* User Data Form */}
            <div className="glass-card p-5">
              <UserDataForm userData={userData} onChange={setUserData} />
            </div>

            {/* Execute controls */}
            <div className="space-y-3">
              {error && (
                <div className="rounded-xl p-3 text-sm text-red-300 border border-red-500/30 bg-red-500/10">
                  {error}
                </div>
              )}

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="freshCache"
                  checked={useFreshCache}
                  onChange={e => setUseFreshCache(e.target.checked)}
                  className="w-3.5 h-3.5 rounded accent-blue-400"
                />
                <label htmlFor="freshCache" className="text-xs text-white/50 cursor-pointer">Fresh cache on first run</label>
              </div>

              <button
                onClick={execute}
                disabled={isExecuting || selectedModels.length === 0}
                className="btn-primary w-full py-3 flex items-center justify-center gap-2 text-sm"
              >
                {isExecuting ? (
                  <>
                    <div className="loader" />
                    <span>Executing…</span>
                  </>
                ) : (
                  <>
                    <Play size={16} />
                    <span>Execute Engine</span>
                  </>
                )}
              </button>

              {executionCount > 0 && (
                <button
                  onClick={execute}
                  disabled={isExecuting}
                  className="w-full py-2.5 flex items-center justify-center gap-2 text-xs border border-white/15 rounded-xl text-white/50 hover:text-white/80 hover:border-white/25 transition-all"
                >
                  <RefreshCw size={13} />
                  Re-run (uses cache)
                </button>
              )}
            </div>

            {/* Feature cache info */}
            {execResult && (
              <div className="glass-card p-4 space-y-2">
                <p className="text-xs font-semibold text-white/40 uppercase tracking-wider">Feature Cache</p>
                <div className="flex flex-wrap gap-1">
                  {execResult.feature_values && Object.entries(execResult.feature_values).map(([k, v]) => (
                    <span key={k} className="text-xs px-2 py-0.5 rounded-full font-mono"
                      style={{
                        background: v.from_cache ? 'rgba(255,215,0,0.12)' : 'rgba(74,158,255,0.12)',
                        color: v.from_cache ? '#FFD700' : '#4A9EFF',
                        border: `1px solid ${v.from_cache ? '#FFD70030' : '#4A9EFF30'}`,
                      }}>
                      {k.replace(/_/g, '\u200B_')}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* MAIN CONTENT */}
          <div className="col-span-9">
            {/* Tab nav */}
            <div className="flex gap-1 p-1 rounded-xl bg-white/5 mb-5 border border-white/8">
              {tabs.map(({ id, label, icon: Icon }) => {
                const isActive = activeTab === id;
                const hasData = (
                  (id === 'graph'    && graphData) ||
                  (id === 'timeline' && timeline?.length) ||
                  (id === 'results'  && results && Object.keys(results).length) ||
                  (id === 'metrics'  && metrics)
                );
                return (
                  <button
                    key={id}
                    onClick={() => setActiveTab(id)}
                    className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-medium transition-all
                      ${isActive
                        ? 'bg-white/10 text-white shadow-sm'
                        : 'text-white/40 hover:text-white/70 hover:bg-white/5'
                      }`}
                  >
                    <Icon size={15} />
                    {label}
                    {hasData && !isActive && (
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                    )}
                  </button>
                );
              })}
            </div>

            {/* Tab panels */}
            <div className="animate-slide-up">
              {activeTab === 'graph' && (
                <div className="glass-card p-5">
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="font-semibold text-white">Feature Dependency Graph (DAG)</h2>
                    {graphData && (
                      <span className="text-xs text-white/40">
                        {graphData.nodes?.length} nodes · {graphData.edges?.length} edges · {graphData.parallel_groups?.length} waves
                      </span>
                    )}
                  </div>
                  <GraphVisualization graphData={graphData} isLoading={isExecuting} />
                </div>
              )}

              {activeTab === 'timeline' && (
                <div className="glass-card p-5">
                  <h2 className="font-semibold text-white mb-4">Execution Timeline</h2>
                  <ExecutionTimeline timeline={timeline} />
                </div>
              )}

              {activeTab === 'results' && (
                <div className="glass-card p-5">
                  <h2 className="font-semibold text-white mb-4">Model Predictions</h2>
                  <ResultsPanel results={results} />
                </div>
              )}

              {activeTab === 'metrics' && (
                <div className="glass-card p-5">
                  <h2 className="font-semibold text-white mb-4">Observability & Metrics</h2>
                  <MetricsPanel metrics={metrics} />

                  {/* Feature values table */}
                  {execResult?.feature_values && (
                    <div className="mt-6">
                      <p className="text-xs font-semibold text-white/40 uppercase tracking-wider mb-3">Computed Feature Values</p>
                      <div className="overflow-auto rounded-xl border border-white/8">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="border-b border-white/8">
                              <th className="text-left px-4 py-2 text-xs text-white/40 font-semibold">Feature</th>
                              <th className="text-right px-4 py-2 text-xs text-white/40 font-semibold">Value</th>
                              <th className="text-right px-4 py-2 text-xs text-white/40 font-semibold">Time</th>
                              <th className="text-center px-4 py-2 text-xs text-white/40 font-semibold">Source</th>
                              <th className="text-center px-4 py-2 text-xs text-white/40 font-semibold">Wave</th>
                            </tr>
                          </thead>
                          <tbody>
                            {Object.entries(execResult.feature_values).map(([name, info]) => (
                              <tr key={name} className="border-b border-white/5 hover:bg-white/3">
                                <td className="px-4 py-2 font-mono text-xs text-white/70">{name}</td>
                                <td className="px-4 py-2 text-right font-mono text-xs text-white/80">
                                  {typeof info.value === 'number' ? info.value.toFixed(3) : String(info.value)}
                                </td>
                                <td className="px-4 py-2 text-right text-xs text-white/40 font-mono">
                                  {info.from_cache ? '—' : `${info.execution_time_ms}ms`}
                                </td>
                                <td className="px-4 py-2 text-center">
                                  <span className="badge text-xs"
                                    style={info.from_cache
                                      ? { background: '#FFD70015', color: '#FFD700', border: '1px solid #FFD70030' }
                                      : { background: '#00C89615', color: '#00C896', border: '1px solid #00C89630' }
                                    }>
                                    {info.from_cache ? '⚡ cached' : '⚙ computed'}
                                  </span>
                                </td>
                                <td className="px-4 py-2 text-center text-xs text-white/40">W{info.wave + 1}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Execution errors */}
            {execResult?.errors?.length > 0 && (
              <div className="mt-4 glass-card p-4 border-red-500/20">
                <p className="text-xs font-semibold text-red-400 mb-2">Execution Warnings</p>
                {execResult.errors.map((e, i) => (
                  <p key={i} className="text-xs text-red-300/70">{e}</p>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
