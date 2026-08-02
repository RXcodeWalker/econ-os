import React from 'react';
import { BookOpen, BarChart2, ShieldCheck, ShieldAlert } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';

interface Evidence {
  source: string;
  title: string;
  url?: string;
  extracted_text: string;
  confidence_score: number;
  relevance_explanation: string;
  raw_data?: any;
}

interface Props {
  markdown: string;
  citations: any[];
  evidence?: Evidence[];
}

export function ReportView({ markdown, citations, evidence = [] }: Props) {
  const chartData = evidence.filter(e => e.raw_data && e.raw_data.type === 'chart');

  return (
    <div className="w-full max-w-7xl mx-auto mt-8 flex flex-col lg:flex-row gap-6">
      
      {/* Main Content Area */}
      <div className="flex-1 flex flex-col gap-6 min-w-0">
        
        {/* Charts Section */}
        {chartData.length > 0 && (
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6 md:p-8">
             <h3 className="text-xl font-bold text-gray-900 mb-6 flex items-center gap-2">
               <BarChart2 className="w-6 h-6 text-blue-600" />
               Data Visualizations
             </h3>
             <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
               {chartData.map((chartEv, idx) => (
                 <div key={idx} className="border border-gray-100 rounded-xl p-4 bg-gray-50 flex flex-col">
                    <h4 className="font-semibold text-sm text-gray-700 mb-4 truncate" title={chartEv.title}>{chartEv.title}</h4>
                    <div className="h-64 w-full flex-1">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={chartEv.raw_data.data}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
                          <XAxis dataKey="date" tick={{fontSize: 11}} tickLine={false} axisLine={false} minTickGap={30} />
                          <YAxis tick={{fontSize: 11}} tickLine={false} axisLine={false} width={40} domain={['auto', 'auto']} />
                          <Tooltip contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }} />
                          <Line type="monotone" dataKey="value" stroke="#2563EB" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                 </div>
               ))}
             </div>
          </div>
        )}

        {/* Report Content */}
        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-8 md:p-12 overflow-x-auto">
          <article className="report-body max-w-3xl">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                h1: ({ children }) => (
                  <h2 className="text-xl font-bold text-slate-900 tracking-tight mt-10 mb-3 pb-2 border-b border-slate-200 first:mt-0">
                    {children}
                  </h2>
                ),
                h2: ({ children }) => (
                  <h3 className="text-xl font-bold text-slate-900 tracking-tight mt-10 mb-3 pb-2 border-b border-slate-200 first:mt-0">
                    {children}
                  </h3>
                ),
                h3: ({ children }) => (
                  <h4 className="text-base font-semibold text-slate-800 mt-6 mb-2">
                    {children}
                  </h4>
                ),
                p: ({ children }) => (
                  <p className="text-[15px] leading-7 text-slate-600 mb-4">
                    {children}
                  </p>
                ),
                ul: ({ children }) => (
                  <ul className="my-4 space-y-2.5 list-disc pl-5 marker:text-blue-500">
                    {children}
                  </ul>
                ),
                ol: ({ children }) => (
                  <ol className="my-4 space-y-2.5 list-decimal pl-5 marker:text-slate-400">
                    {children}
                  </ol>
                ),
                li: ({ children }) => (
                  <li className="text-[15px] leading-7 text-slate-600 pl-1">
                    {children}
                  </li>
                ),
                strong: ({ children }) => (
                  <strong className="font-semibold text-slate-800">{children}</strong>
                ),
                a: ({ href, children }) => (
                  <a
                    href={href}
                    target="_blank"
                    rel="noreferrer"
                    className="text-blue-600 hover:text-blue-700 underline underline-offset-2"
                  >
                    {children}
                  </a>
                ),
                hr: () => <hr className="my-8 border-slate-200" />,
                blockquote: ({ children }) => (
                  <blockquote className="border-l-4 border-blue-200 bg-slate-50 pl-4 py-2 my-4 text-slate-600 italic rounded-r-lg">
                    {children}
                  </blockquote>
                ),
              }}
            >
              {markdown}
            </ReactMarkdown>
          </article>
        </div>
      </div>

      {/* Evidence Drawer */}
      <div className="w-full lg:w-96 flex-shrink-0">
        <div className="bg-slate-50 rounded-2xl p-6 border border-slate-200 sticky top-6">
          <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2 mb-4">
            <BookOpen size={20} className="text-slate-600" />
            Sources & Evidence
          </h3>
          <div className="space-y-4 max-h-[80vh] overflow-y-auto pr-2">
            {evidence.map((ev, i) => (
              <div key={i} className="bg-white p-4 rounded-xl shadow-sm border border-slate-200">
                <div className="flex justify-between items-start mb-2">
                  <span className="inline-block bg-blue-100 text-blue-800 text-xs font-bold px-2 py-1 rounded">
                    [{i+1}] {ev.source}
                  </span>
                  {ev.confidence_score >= 0.8 ? (
                    <span className="text-green-600 flex items-center text-xs font-medium gap-1" title="High Confidence">
                      <ShieldCheck size={14} /> {(ev.confidence_score * 100).toFixed(0)}%
                    </span>
                  ) : (
                    <span className="text-amber-600 flex items-center text-xs font-medium gap-1" title="Moderate/Low Confidence">
                      <ShieldAlert size={14} /> {(ev.confidence_score * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
                <h4 className="text-sm font-semibold text-gray-800 mb-1 leading-tight">{ev.title}</h4>
                <p className="text-xs text-gray-500 line-clamp-3 mb-2">{ev.extracted_text}</p>
                {ev.url && (
                  <a href={ev.url} target="_blank" rel="noreferrer" className="text-xs text-blue-600 hover:underline">
                    View Source
                  </a>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
      
    </div>
  );
}
