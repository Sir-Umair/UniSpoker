"use client";

import { useState } from "react";
import { queryRAG, scrapeUniversity } from "@/lib/api";

export default function QueryPage() {
  const [query, setQuery] = useState("");
  const [studentId, setStudentId] = useState("");
  const [targetUni, setTargetUni] = useState("");
  const [loading, setLoading] = useState(false);
  const [scrapeLoading, setScrapeLoading] = useState(false);
  const [response, setResponse] = useState<any>(null);
  const [error, setError] = useState("");
  const [alert, setAlert] = useState<{type: "warning" | "error" | "info", message: string} | null>(null);

  const handleQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query) return;
    
    setLoading(true);
    setError("");
    setAlert(null);
    setResponse(null);
    
    try {
      const res = await queryRAG(query, studentId || undefined, targetUni || undefined);
      setResponse(res);
      
      if (res.STATUS === "Scraping Started") {
        setAlert({ type: "warning", message: res.AGENT_NOTE });
      } else if (res.STATUS === "Error") {
        setError(res.AGENT_NOTE);
      }
    } catch (err: any) {
      setError(err.message || "Query failed");
    } finally {
      setLoading(false);
    }
  };

  const handleScrape = async () => {
    if (!targetUni) {
      setError("Please specify a target university to scrape.");
      return;
    }
    
    setScrapeLoading(true);
    setError("");
    setResponse(null);
    
    try {
      const res = await scrapeUniversity(targetUni);
      setResponse(res);
    } catch (err: any) {
      setError(err.message || "Scraping failed");
    } finally {
      setScrapeLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-emerald-400 to-teal-500">
          Ask the Admission Agent
        </h1>
        <p className="text-gray-400 max-w-xl mx-auto">
          Query the RAG system for university admission requirements. Provide a student ID to contextualize the answer. If data is missing, trigger a live scrape.
        </p>
      </div>

      <div className="glass-panel p-6 rounded-2xl">
        {error && <div className="mb-4 p-4 bg-red-500/20 text-red-300 rounded-lg border border-red-500/30 text-sm">{error}</div>}
        {alert && (
          <div className={`mb-4 p-4 rounded-lg border text-sm flex items-center gap-3 animate-pulse ${
            alert.type === "warning" ? "bg-amber-500/20 text-amber-300 border-amber-500/30" : "bg-blue-500/20 text-blue-300 border-blue-500/30"
          }`}>
            <span className="text-lg">⚡</span>
            {alert.message}
          </div>
        )}
        <form onSubmit={handleQuery} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="text-xs text-gray-400 uppercase tracking-wider">Student ID (Optional)</label>
              <input 
                type="text" 
                value={studentId} 
                onChange={(e) => setStudentId(e.target.value)} 
                placeholder="e.g. 5f8d..." 
                className="w-full px-4 py-2 rounded-lg input-glass text-sm"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs text-gray-400 uppercase tracking-wider">Target University (Optional)</label>
              <input 
                type="text" 
                value={targetUni} 
                onChange={(e) => setTargetUni(e.target.value)} 
                placeholder="e.g. Harvard University" 
                className="w-full px-4 py-2 rounded-lg input-glass text-sm"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs text-gray-400 uppercase tracking-wider">Your Query</label>
            <div className="relative">
              <input 
                required 
                type="text" 
                value={query} 
                onChange={(e) => setQuery(e.target.value)} 
                placeholder="What is the minimum GPA required for CS?" 
                className="w-full pl-4 pr-32 py-4 rounded-xl input-glass text-lg shadow-inner"
              />
              <div className="absolute right-2 top-2 bottom-2 flex gap-2">
                <button 
                  type="submit" 
                  disabled={loading} 
                  className="btn-primary px-8 rounded-lg font-bold shadow-lg disabled:opacity-50 flex items-center gap-2"
                >
                  {loading ? (
                    <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  ) : (
                    "Ask"
                  )}
                </button>
              </div>
            </div>
          </div>
        </form>
      </div>

      {/* Results Area */}
      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl">
          {error}
        </div>
      )}

      {response && (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
          <div className="glass-panel p-6 rounded-2xl border-l-4 border-blue-500">
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-xl font-bold text-white">Agent Response</h3>
              <span className={`px-3 py-1 rounded-full text-xs font-medium border ${response.STATUS === 'Success' ? 'bg-green-500/10 text-green-400 border-green-500/20' : 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20'}`}>
                {response.STATUS}
              </span>
            </div>
            <p className="text-lg text-gray-300 leading-relaxed whitespace-pre-wrap">
              {response.AGENT_NOTE}
            </p>

            {targetUni && !scrapeLoading && (
              <div className="mt-4">
                <button 
                  type="button"
                  onClick={handleScrape}
                  className="px-4 py-2 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-sm font-medium hover:bg-emerald-500/20 transition-all flex items-center gap-2"
                >
                  <span className="text-lg">🔍</span>
                  Not satisfied? Trigger deeper scrape for "{targetUni}"
                </button>
              </div>
            )}
            
            {response.DATA_SOURCE && (
              <div className="mt-4 text-sm text-gray-500 font-mono flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                Intelligence Source: {response.DATA_SOURCE}
              </div>
            )}
          </div>

          {response.CONTEXT && response.CONTEXT.length > 0 && (
            <div className="space-y-4">
              <h4 className="text-sm uppercase tracking-wider text-gray-400 font-semibold pl-2">Retrieved Context</h4>
              <div className="grid gap-4">
                {response.CONTEXT.map((ctx: any, idx: number) => (
                  <div key={idx} className="glass-panel p-5 rounded-xl bg-black/20 hover:bg-black/40 transition-colors">
                    <div className="font-semibold text-blue-300 mb-2 text-lg">{ctx.name || "Unknown University"}</div>
                    <div className="text-gray-300 text-sm space-y-4">
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        {ctx.location && (
                          <div className="bg-white/5 p-3 rounded-lg border border-white/5">
                            <span className="text-gray-500 text-[10px] uppercase block mb-1">Campus Location</span> 
                            <span className="font-medium">
                              {ctx.location === "See source URL" || !ctx.location ? (
                                ctx.source_url ? (
                                  <a href={ctx.source_url} target="_blank" className="text-blue-400 hover:underline flex items-center gap-1">
                                    View Source <span className="text-[10px]">↗</span>
                                  </a>
                                ) : (
                                  <span className="text-gray-500 italic">Contact University</span>
                                )
                              ) : ctx.location}
                            </span>
                          </div>
                        )}
                        {ctx.fees && (
                          <div className="bg-white/5 p-3 rounded-lg border border-white/5">
                            <span className="text-gray-500 text-[10px] uppercase block mb-1">Tuition Fees</span> 
                            <span className="font-medium">
                              {ctx.fees === "See source URL" || ctx.fees.includes("source URL") ? (
                                ctx.source_url ? (
                                  <a href={ctx.source_url} target="_blank" className="text-blue-400 hover:underline flex items-center gap-1">
                                    View Source <span className="text-[10px]">↗</span>
                                  </a>
                                ) : (
                                  <span className="text-gray-500 italic">Contact University for Details</span>
                                )
                              ) : ctx.fees}
                            </span>
                          </div>
                        )}
                      </div>

                      {ctx.admission_requirements && (
                        <div className="bg-blue-500/5 rounded-xl p-4 border border-blue-500/10 shadow-inner">
                          <div className="text-blue-400/60 font-bold mb-3 uppercase text-[10px] tracking-widest">Admission Standards</div>
                          <ul className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                            <li>
                              <span className="text-gray-500 text-[10px] block">GPA</span> 
                              <span className="font-semibold">
                                {ctx.admission_requirements.gpa === "See source URL" || !ctx.admission_requirements.gpa ? (
                                  ctx.source_url ? (
                                    <a href={ctx.source_url} target="_blank" className="text-blue-400 hover:underline">Source ↗</a>
                                  ) : "N/A"
                                ) : (ctx.admission_requirements.gpa)}
                              </span>
                            </li>
                            <li>
                              <span className="text-gray-500 text-[10px] block">SAT</span> 
                              <span className="font-semibold">
                                {ctx.admission_requirements.sat === "See source URL" || !ctx.admission_requirements.sat ? (
                                  ctx.source_url ? (
                                    <a href={ctx.source_url} target="_blank" className="text-blue-400 hover:underline">Source ↗</a>
                                  ) : "N/A"
                                ) : (ctx.admission_requirements.sat)}
                              </span>
                            </li>
                            <li>
                              <span className="text-gray-500 text-[10px] block">ACT</span> 
                              <span className="font-semibold">
                                {ctx.admission_requirements.act === "See source URL" || !ctx.admission_requirements.act ? (
                                  ctx.source_url ? (
                                    <a href={ctx.source_url} target="_blank" className="text-blue-400 hover:underline">Source ↗</a>
                                  ) : "N/A"
                                ) : (ctx.admission_requirements.act)}
                              </span>
                            </li>
                          </ul>
                          {ctx.admission_requirements.notes && (
                            <div className="mt-3 pt-3 border-t border-white/5 text-gray-400 italic text-xs">
                              {ctx.admission_requirements.notes}
                            </div>
                          )}
                        </div>
                      )}

                      {ctx.source_url && (
                        <div className="pt-2">
                          <a href={ctx.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-blue-500/10 text-blue-300 hover:text-white hover:bg-blue-500/20 transition-all text-[11px] border border-blue-500/20">
                            <span>Official Admission Page</span>
                            <span>↗</span>
                          </a>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
