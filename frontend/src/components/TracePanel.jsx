import { useState, useEffect } from 'react';
import { fetchTrace } from '../api';

const DECISION_STYLES = {
  APPROVED: 'bg-green-100 text-green-800 border-green-200',
  DENIED: 'bg-red-100 text-red-800 border-red-200',
  ESCALATED: 'bg-amber-100 text-amber-800 border-amber-200',
  NEED_MORE_INFO: 'bg-blue-100 text-blue-800 border-blue-200',
};

function DecisionBadge({ decision }) {
  if (!decision) return <span className="text-slate-400 text-sm">No decision yet</span>;
  return (
    <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold border ${DECISION_STYLES[decision] || 'bg-slate-100 text-slate-600'}`}>
      {decision}
    </span>
  );
}

function ToolCallCard({ call, index }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className={`rounded-lg border p-3 text-sm ${call.is_retry ? 'border-amber-300 bg-amber-50' : 'border-slate-200 bg-slate-50'}`}>
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between text-left"
      >
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs text-slate-500">#{index + 1}</span>
          <span className="font-medium text-slate-700">{call.tool_name}</span>
          {call.is_retry && (
            <span className="text-xs bg-amber-200 text-amber-800 px-1.5 py-0.5 rounded">RETRY</span>
          )}
          <span className={`text-xs px-1.5 py-0.5 rounded ${call.success ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
            {call.success ? 'OK' : 'FAIL'}
          </span>
        </div>
        <span className="text-slate-400">{expanded ? '▼' : '▶'}</span>
      </button>
      {call.error && (
        <p className="mt-2 text-xs text-red-600">{call.error}</p>
      )}
      {expanded && (
        <div className="mt-2 space-y-2">
          <div>
            <p className="text-xs font-medium text-slate-500 mb-1">Inputs</p>
            <pre className="text-xs bg-white p-2 rounded border overflow-x-auto">{JSON.stringify(call.inputs, null, 2)}</pre>
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500 mb-1">Outputs</p>
            <pre className="text-xs bg-white p-2 rounded border overflow-x-auto max-h-48 overflow-y-auto">{JSON.stringify(call.outputs, null, 2)}</pre>
          </div>
        </div>
      )}
    </div>
  );
}

export default function TracePanel({ traceId }) {
  const [trace, setTrace] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!traceId) {
      setTrace(null);
      return;
    }
    setLoading(true);
    setError(null);
    fetchTrace(traceId)
      .then(setTrace)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [traceId]);

  return (
    <div className="flex flex-col h-full bg-white rounded-xl shadow-sm border border-slate-200">
      <div className="px-5 py-4 border-b border-slate-200">
        <h2 className="text-lg font-semibold text-slate-800">Admin Trace Viewer</h2>
        <p className="text-sm text-slate-500 mt-0.5">Agent reasoning, tool calls, and policy checks</p>
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-4 min-h-0">
        {!traceId && (
          <div className="text-center text-slate-400 text-sm py-12">
            Send a message to see the agent trace
          </div>
        )}
        {loading && (
          <div className="text-center text-slate-400 text-sm py-12">Loading trace...</div>
        )}
        {error && (
          <div className="text-center text-red-500 text-sm py-12">{error}</div>
        )}
        {trace && (
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                <p className="text-xs text-slate-500 uppercase tracking-wide">Trace ID</p>
                <p className="font-mono text-sm mt-1">{trace.trace_id}</p>
              </div>
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                <p className="text-xs text-slate-500 uppercase tracking-wide">Latency</p>
                <p className="text-sm font-semibold mt-1">{trace.latency_ms} ms</p>
              </div>
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                <p className="text-xs text-slate-500 uppercase tracking-wide">Model</p>
                <p className="text-sm mt-1">{trace.model_name}</p>
              </div>
              <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
                <p className="text-xs text-slate-500 uppercase tracking-wide">Est. Tokens</p>
                <p className="text-sm mt-1">{trace.estimated_tokens}</p>
              </div>
            </div>

            <div>
              <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">Final Decision</p>
              <DecisionBadge decision={trace.final_decision} />
              {trace.decision_reason && (
                <p className="text-sm text-slate-600 mt-2">{trace.decision_reason}</p>
              )}
            </div>

            {trace.prompt_injection_detected && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                <p className="text-sm font-semibold text-red-700">⚠ Prompt Injection Detected</p>
                <p className="text-xs text-red-600 mt-1">Manipulative language was detected but policy was still enforced.</p>
              </div>
            )}

            <div>
              <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">User Input</p>
              <p className="text-sm bg-slate-50 p-3 rounded-lg border border-slate-200">{trace.user_input}</p>
            </div>

            {trace.extracted_order_id && (
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">Extracted Order ID</p>
                <p className="font-mono text-sm">{trace.extracted_order_id}</p>
              </div>
            )}

            {trace.retries?.length > 0 && (
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">Retries / Failures</p>
                <div className="space-y-2">
                  {trace.retries.map((r, i) => (
                    <div key={i} className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-sm">
                      <span className="font-medium">Attempt {r.attempt}:</span>{' '}
                      <span className="text-amber-800">{r.action}</span>
                      <p className="text-xs text-amber-700 mt-1">{r.reason}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {trace.tool_calls?.length > 0 && (
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">
                  Tool Calls ({trace.tool_calls.length})
                </p>
                <div className="space-y-2">
                  {trace.tool_calls.map((call, i) => (
                    <ToolCallCard key={i} call={call} index={i} />
                  ))}
                </div>
              </div>
            )}

            {trace.policy_checks?.length > 0 && (
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">Policy Checks</p>
                <div className="space-y-1.5">
                  {trace.policy_checks.map((check, i) => (
                    <div
                      key={i}
                      className={`flex items-start gap-2 text-sm p-2 rounded-lg border ${
                        check.passed ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'
                      }`}
                    >
                      <span className={check.passed ? 'text-green-600' : 'text-red-600'}>
                        {check.passed ? '✓' : '✗'}
                      </span>
                      <div>
                        <span className="font-medium">{check.rule}</span>
                        <p className="text-xs text-slate-500">{check.detail}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {trace.errors?.length > 0 && (
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wide mb-2">Errors</p>
                {trace.errors.map((err, i) => (
                  <p key={i} className="text-sm text-red-600 bg-red-50 p-2 rounded border border-red-200">{err}</p>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
