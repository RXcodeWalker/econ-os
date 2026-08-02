import React, { useEffect } from 'react';
import { SearchBar } from './components/SearchBar';
import { ExecutionGraph } from './components/ExecutionGraph';
import { ReportView } from './components/ReportView';
import { useResearchStream } from './hooks/useResearchStream';
import { LineChart, Globe } from 'lucide-react';

function App() {
  const { startResearch, events, activeNode, report, citations, evidence, status } = useResearchStream();

  // #region agent log
  useEffect(() => {
    fetch('http://127.0.0.1:7929/ingest/6079421c-a4c7-442a-8132-be23c2a18957',{method:'POST',headers:{'Content-Type':'application/json','X-Debug-Session-Id':'9dfa39'},body:JSON.stringify({sessionId:'9dfa39',runId:'post-fix',hypothesisId:'B',location:'App.tsx:mount',message:'app_mounted_after_eventdata_type_import',data:{port:window.location.port,href:window.location.href},timestamp:Date.now()})}).catch(()=>{});
  }, []);
  // #endregion

  return (
    <div className="min-h-screen bg-slate-50 font-sans selection:bg-blue-100 pb-20">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2 text-blue-600">
            <LineChart className="w-6 h-6" />
            <span className="text-xl font-bold tracking-tight">EconOS</span>
          </div>
          <div className="flex items-center gap-4 text-sm font-medium text-slate-500">
            <span className="flex items-center gap-1"><Globe className="w-4 h-4"/> Global Data</span>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 pt-16">
        {/* Hero Section */}
        <div className="text-center mb-12">
          <h1 className="text-4xl md:text-5xl font-extrabold text-slate-900 tracking-tight mb-4">
            Economic Intelligence, Synthesized.
          </h1>
          <p className="text-lg text-slate-600 max-w-2xl mx-auto">
            Planner, domain interpreters, analyst, and critic collaborate over cited evidence — retrieval stays separate from reasoning.
          </p>
        </div>

        {/* Search */}
        <SearchBar onSearch={startResearch} disabled={status === 'running'} />

        {/* Dynamic State Views */}
        {status === 'error' && (
          <div className="mt-8 text-center text-red-500 font-medium bg-red-50 p-4 rounded-xl border border-red-100 max-w-3xl mx-auto">
            An error occurred while generating the report.
          </div>
        )}

        {(status === 'running' || events.length > 0) && !report && (
          <ExecutionGraph activeNode={activeNode} events={events} />
        )}

        {status === 'complete' && report && (
          <ReportView markdown={report} citations={citations} evidence={evidence} />
        )}
      </main>
    </div>
  );
}

export default App;
