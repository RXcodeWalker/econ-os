import React from 'react';
import { BookOpen } from 'lucide-react';

interface Props {
  markdown: string;
  citations: any[];
}

export function ReportView({ markdown, citations }: Props) {
  // Simple markdown renderer for MVP (in production use react-markdown)
  const renderHTML = (md: string) => {
    let html = md
      .replace(/^### (.*$)/gim, '<h3 class="text-xl font-semibold mt-6 mb-3 text-gray-800">$1</h3>')
      .replace(/^## (.*$)/gim, '<h2 class="text-2xl font-bold mt-8 mb-4 text-gray-900 border-b pb-2">$1</h2>')
      .replace(/^# (.*$)/gim, '<h1 class="text-3xl font-extrabold mt-4 mb-6 text-blue-900">$1</h1>')
      .replace(/\*\*(.*)\*\*/gim, '<strong>$1</strong>')
      .replace(/\*(.*)\*/gim, '<em>$1</em>')
      .replace(/\[(\d+)\]/g, '<sup class="text-blue-600 font-bold ml-1 cursor-pointer">[$1]</sup>')
      .replace(/\n/gim, '<br />');
      
    // Replace bullet points
    html = html.replace(/^\- (.*$)/gim, '<li class="ml-4 list-disc mb-1">$1</li>');
    
    return { __html: html };
  };

  return (
    <div className="w-full max-w-6xl mx-auto mt-8 flex flex-col md:flex-row gap-6">
      
      {/* Report Content */}
      <div className="flex-1 bg-white rounded-2xl shadow-sm border border-gray-100 p-8 md:p-12">
        <div 
          className="prose prose-lg max-w-none prose-headings:text-gray-900 prose-a:text-blue-600"
          dangerouslySetInnerHTML={renderHTML(markdown)}
        />
      </div>

      {/* Citations Drawer */}
      <div className="w-full md:w-80 flex-shrink-0">
        <div className="bg-blue-50 rounded-2xl p-6 border border-blue-100 sticky top-6">
          <h3 className="text-lg font-semibold text-blue-900 flex items-center gap-2 mb-4">
            <BookOpen size={20} />
            Evidence & Citations
          </h3>
          <div className="space-y-4 max-h-[70vh] overflow-y-auto pr-2">
            {citations.map((c, i) => (
              <div key={i} className="bg-white p-4 rounded-xl shadow-sm border border-blue-100/50">
                <span className="inline-block bg-blue-100 text-blue-800 text-xs font-bold px-2 py-1 rounded mb-2">
                  [{c.id}]
                </span>
                <p className="text-sm text-gray-700">{c.text}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
      
    </div>
  );
}
