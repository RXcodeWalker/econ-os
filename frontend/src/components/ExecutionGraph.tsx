import React from 'react';
import { EventData } from '../hooks/useResearchStream';
import { Activity, Database, TrendingUp, FileText, CheckCircle, Loader2 } from 'lucide-react';

interface Props {
  activeNode: string | null;
  events: EventData[];
}

const NODES = [
  { id: 'planner', label: 'Query Planner', icon: Activity },
  { id: 'research', label: 'Data Collection (Parallel)', icon: Database },
  { id: 'analysis', label: 'Synthesis & Risk Analysis', icon: TrendingUp },
  { id: 'report', label: 'Verification & Report', icon: FileText }
];

export function ExecutionGraph({ activeNode, events }: Props) {
  const getStatus = (nodeId: string) => {
    const passed = events.some(e => e.type === 'status' && e.node === nodeId && e.state === 'COMPLETED') ||
                   NODES.findIndex(n => n.id === activeNode) > NODES.findIndex(n => n.id === nodeId);
    if (passed) return 'complete';
    if (activeNode === nodeId) return 'running';
    return 'pending';
  };

  const logs = events.filter(e => e.type === 'log').map(e => e.message);

  return (
    <div className="w-full max-w-4xl mx-auto mt-8 bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
      <div className="p-6 border-b border-gray-100 bg-gray-50/50">
        <h3 className="text-lg font-semibold text-gray-800 flex items-center gap-2">
          <Activity size={20} className="text-blue-500" />
          Agent Pipeline Execution
        </h3>
      </div>
      
      <div className="p-8">
        <div className="flex justify-between items-start relative">
          {/* Connecting Line */}
          <div className="absolute top-6 left-12 right-12 h-0.5 bg-gray-200 z-0"></div>
          
          {NODES.map((node, i) => {
            const status = getStatus(node.id);
            const Icon = status === 'complete' ? CheckCircle : 
                         status === 'running' ? Loader2 : node.icon;
            
            return (
              <div key={node.id} className="relative z-10 flex flex-col items-center gap-3 w-32">
                <div className={`w-12 h-12 rounded-full flex items-center justify-center transition-all duration-300
                  ${status === 'complete' ? 'bg-green-100 text-green-600 shadow-md scale-105' : 
                    status === 'running' ? 'bg-blue-100 text-blue-600 ring-4 ring-blue-50 shadow-lg scale-110' : 
                    'bg-gray-100 text-gray-400'}`}>
                  <Icon size={24} className={status === 'running' ? 'animate-spin' : ''} />
                </div>
                <span className={`text-sm font-medium text-center transition-colors
                  ${status === 'running' ? 'text-blue-700' : 'text-gray-600'}`}>
                  {node.label}
                </span>
              </div>
            );
          })}
        </div>

        {logs.length > 0 && (
          <div className="mt-8 p-4 bg-gray-900 rounded-xl font-mono text-sm text-green-400 h-40 overflow-y-auto">
            {logs.map((log, i) => (
              <div key={i} className="mb-1 opacity-90">{`> ${log}`}</div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
