import React, { useState, useEffect } from "react";
import { History, RefreshCw } from "lucide-react";
import { api } from "../../utils/api";

export default function ActivityLogs() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await api.getActivityLogs();
      setLogs(res);
    } catch (err: any) {
      setError(err.message || "Failed to load activity logs");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  return (
    <div className="glass-card border border-white/5 rounded-2xl p-5 space-y-4 animate-fade-in">
      <div className="flex justify-between items-center pb-3 border-b border-dark-800">
        <div className="flex items-center gap-2">
          <History className="w-5 h-5 text-indigo-400" />
          <h2 className="text-base font-bold text-slate-100">Security Activity Logs</h2>
        </div>
        <button
          onClick={fetchLogs}
          disabled={loading}
          className="p-1.5 text-slate-400 hover:text-slate-200 rounded-lg hover:bg-white/5 transition-colors disabled:opacity-50"
          title="Refresh Logs"
        >
          <RefreshCw className={`w-4.5 h-4.5 ${loading ? "animate-spin" : ""}`} />
        </button>
      </div>

      {error && (
        <div className="p-3 bg-red-500/10 border border-red-500/20 text-red-400 text-xs rounded-xl">
          {error}
        </div>
      )}

      {loading && logs.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-10 text-slate-500 text-xs">
          <RefreshCw className="w-6 h-6 animate-spin text-indigo-500 mb-1" />
          <span>Retrieving logs...</span>
        </div>
      ) : logs.length === 0 ? (
        <div className="text-center py-10 text-slate-500 text-xs">
          <p>No activity logs recorded yet.</p>
        </div>
      ) : (
        <div className="relative border-l border-dark-700 pl-4 space-y-6 ml-2 mt-4">
          {logs.map((log: any) => (
            <div key={log.id} className="relative group">
              {/* Bullet pointer */}
              <div className="absolute -left-[21px] top-1.5 w-2.5 h-2.5 bg-indigo-500 border border-dark-950 rounded-full group-hover:bg-sky-400 transition-colors shadow"></div>
              
              <div className="space-y-0.5">
                <p className="text-xs text-slate-300 group-hover:text-slate-100 transition-colors font-medium">
                  {log.action}
                </p>
                <span className="text-[10px] text-slate-500 font-mono">
                  {new Date(log.timestamp).toLocaleString()}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
