import { useState, useEffect, useCallback } from 'react';

export interface EventData {
  type: 'status' | 'log' | 'complete' | 'error';
  node?: string;
  state?: string;
  message?: string;
  report_markdown?: string;
  citations?: any[];
  evidence?: any[];
}

export function useResearchStream() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [events, setEvents] = useState<EventData[]>([]);
  const [activeNode, setActiveNode] = useState<string | null>(null);
  const [report, setReport] = useState<string | null>(null);
  const [citations, setCitations] = useState<any[]>([]);
  const [evidence, setEvidence] = useState<any[]>([]);
  const [status, setStatus] = useState<'idle' | 'running' | 'complete' | 'error'>('idle');

  const startResearch = useCallback(async (query: string) => {
    try {
      setStatus('running');
      setEvents([]);
      setReport(null);
      setEvidence([]);
      
      const res = await fetch('http://localhost:8000/api/v1/research/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
      });
      
      const data = await res.json();
      setSessionId(data.session_id);
    } catch (err) {
      console.error(err);
      setStatus('error');
    }
  }, []);

  useEffect(() => {
    if (!sessionId) return;

    const source = new EventSource(`http://localhost:8000/api/v1/research/${sessionId}/stream`);

    source.onmessage = (event) => {
      const data: EventData = JSON.parse(event.data);
      setEvents((prev) => [...prev, data]);
      
      if (data.type === 'status') {
        setActiveNode(data.node || null);
      } else if (data.type === 'complete') {
        setReport(data.report_markdown || null);
        setCitations(data.citations || []);
        setEvidence(data.evidence || []);
        setStatus('complete');
        source.close();
      } else if (data.type === 'error') {
        setStatus('error');
        source.close();
      }
    };

    source.onerror = () => {
      source.close();
      setStatus('error');
    };

    return () => source.close();
  }, [sessionId]);

  return { startResearch, events, activeNode, report, citations, evidence, status };
}
