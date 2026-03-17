import React, { useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';

const NODE_COLORS = {
  raw: '#4A9EFF',
  derived: '#00C896',
  unknown: '#888888',
};
const STATUS_COLORS = {
  computed: '#00C896',
  cached: '#FFD700',
  error: '#FF6B6B',
  pending: '#555',
};

function buildSvgGraph(container, nodes, edges, groups) {
  const width = container.clientWidth || 700;
  const height = 420;

  // Clear previous
  d3.select(container).selectAll('*').remove();

  const svg = d3.select(container)
    .append('svg')
    .attr('width', width)
    .attr('height', height)
    .attr('viewBox', `0 0 ${width} ${height}`)
    .style('background', 'transparent');

  // Defs: arrowhead
  const defs = svg.append('defs');
  defs.append('marker')
    .attr('id', 'arrowhead')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 18)
    .attr('refY', 0)
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path')
    .attr('d', 'M0,-5L10,0L0,5')
    .attr('fill', 'rgba(74,158,255,0.5)');

  // Compute position by level
  const levelMap = {};
  nodes.forEach(n => {
    const lvl = n.level ?? 0;
    if (!levelMap[lvl]) levelMap[lvl] = [];
    levelMap[lvl].push(n);
  });
  const totalLevels = Object.keys(levelMap).length;
  const posMap = {};

  Object.entries(levelMap).forEach(([lvl, lvlNodes]) => {
    const x = ((parseInt(lvl) + 0.5) / totalLevels) * width;
    lvlNodes.forEach((n, i) => {
      const y = ((i + 1) / (lvlNodes.length + 1)) * height;
      posMap[n.id] = { x, y };
    });
  });

  // Edges
  const linkGroup = svg.append('g').attr('class', 'links');
  edges.forEach(e => {
    const src = posMap[e.source];
    const dst = posMap[e.target];
    if (!src || !dst) return;
    linkGroup.append('line')
      .attr('x1', src.x).attr('y1', src.y)
      .attr('x2', dst.x).attr('y2', dst.y)
      .attr('stroke', 'rgba(74,158,255,0.25)')
      .attr('stroke-width', 1.5)
      .attr('marker-end', 'url(#arrowhead)');
  });

  // Nodes
  const nodeGroup = svg.append('g').attr('class', 'nodes');
  nodes.forEach(n => {
    const pos = posMap[n.id];
    if (!pos) return;
    const color = STATUS_COLORS[n.status] || NODE_COLORS[n.category] || '#888';

    const g = nodeGroup.append('g')
      .attr('transform', `translate(${pos.x},${pos.y})`)
      .style('cursor', 'pointer');

    // Glow
    g.append('circle')
      .attr('r', 26)
      .attr('fill', color)
      .attr('opacity', 0.08);

    // Main circle
    g.append('circle')
      .attr('r', 18)
      .attr('fill', `${color}25`)
      .attr('stroke', color)
      .attr('stroke-width', 1.5);

    // Cache badge
    if (n.from_cache) {
      g.append('circle')
        .attr('r', 5)
        .attr('cx', 14)
        .attr('cy', -14)
        .attr('fill', '#FFD700')
        .attr('stroke', '#0a0f1e')
        .attr('stroke-width', 1);
    }

    // Label
    const words = n.label.split(' ');
    const labelY = words.length > 1 ? 28 : 30;
    g.append('text')
      .attr('text-anchor', 'middle')
      .attr('y', labelY)
      .attr('font-size', '9px')
      .attr('fill', 'rgba(255,255,255,0.65)')
      .text(words[0]);

    if (words[1]) {
      g.append('text')
        .attr('text-anchor', 'middle')
        .attr('y', labelY + 10)
        .attr('font-size', '9px')
        .attr('fill', 'rgba(255,255,255,0.65)')
        .text(words.slice(1).join(' '));
    }

    // Timing
    if (n.execution_time_ms > 0) {
      g.append('text')
        .attr('text-anchor', 'middle')
        .attr('y', 5)
        .attr('font-size', '8px')
        .attr('fill', color)
        .attr('font-family', 'monospace')
        .text(`${n.execution_time_ms}ms`);
    } else if (n.from_cache) {
      g.append('text')
        .attr('text-anchor', 'middle')
        .attr('y', 5)
        .attr('font-size', '8px')
        .attr('fill', '#FFD700')
        .attr('font-family', 'monospace')
        .text('cached');
    }

    // Tooltip
    g.append('title').text(`${n.label}\n${n.description}\nStatus: ${n.status}\nTime: ${n.execution_time_ms}ms`);
  });
}

export default function GraphVisualization({ graphData, isLoading }) {
  const svgRef = useRef(null);
  const [hovered, setHovered] = useState(null);

  useEffect(() => {
    if (!graphData || !svgRef.current) return;
    const { nodes, edges, parallel_groups } = graphData;
    if (!nodes?.length) return;
    buildSvgGraph(svgRef.current, nodes, edges, parallel_groups);
  }, [graphData]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="loader mx-auto mb-3" />
          <p className="text-sm text-white/40">Building dependency graph…</p>
        </div>
      </div>
    );
  }

  if (!graphData) {
    return (
      <div className="flex items-center justify-center h-64 text-white/20">
        <div className="text-center">
          <svg className="mx-auto mb-3 opacity-30" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <circle cx="12" cy="5" r="3" /><circle cx="5" cy="19" r="3" /><circle cx="19" cy="19" r="3" />
            <line x1="12" y1="8" x2="5" y2="16" /><line x1="12" y1="8" x2="19" y2="16" />
          </svg>
          <p className="text-sm">Execute a model run to visualize the DAG</p>
        </div>
      </div>
    );
  }

  const { parallel_groups = [] } = graphData;

  return (
    <div className="space-y-3">
      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-xs">
        {[
          { color: '#4A9EFF', label: 'Raw Feature' },
          { color: '#00C896', label: 'Computed' },
          { color: '#FFD700', label: 'Cached' },
          { color: '#FF6B6B', label: 'Error' },
        ].map(({ color, label }) => (
          <div key={label} className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded-full" style={{ background: color }} />
            <span className="text-white/50">{label}</span>
          </div>
        ))}
        <span className="text-white/25 ml-auto">{graphData.nodes?.length || 0} nodes · {graphData.edges?.length || 0} edges</span>
      </div>

      {/* Graph canvas */}
      <div
        ref={svgRef}
        className="w-full rounded-xl border border-white/8 overflow-hidden"
        style={{ minHeight: '420px', background: 'rgba(10,15,30,0.6)' }}
      />

      {/* Parallel groups */}
      {parallel_groups.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs text-white/40 font-semibold uppercase tracking-wider">Parallel Execution Groups</p>
          {parallel_groups.map((group, i) => (
            <div key={i} className="flex items-start gap-2">
              <div className="text-xs text-white/30 w-14 pt-1 flex-shrink-0">Wave {i + 1}</div>
              <div className="flex flex-wrap gap-1.5">
                {group.map(feat => (
                  <span key={feat} className="text-xs px-2 py-0.5 rounded-full font-mono"
                    style={{ background: 'rgba(74,158,255,0.12)', color: '#4A9EFF', border: '1px solid rgba(74,158,255,0.25)' }}>
                    {feat.replace(/_/g, ' ')}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
