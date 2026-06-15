import { useState, useEffect } from 'react';
import { fetchCustomers, fetchHealth } from './api';
import ChatPanel from './components/ChatPanel';
import TracePanel from './components/TracePanel';

export default function App() {
  const [customers, setCustomers] = useState([]);
  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [traceId, setTraceId] = useState(null);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    fetchCustomers()
      .then((data) => {
        setCustomers(data);
        if (data.length > 0) setSelectedCustomer(data[0].customer_id);
      })
      .catch(console.error);

    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: 'offline' }));
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-slate-900">AI Refund Support Agent</h1>
            <p className="text-sm text-slate-500">E-commerce customer support with policy enforcement</p>
          </div>
          {health && (
            <div className="flex items-center gap-3 text-sm">
              <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full ${
                health.status === 'ok' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
              }`}>
                <span className={`w-2 h-2 rounded-full ${health.status === 'ok' ? 'bg-green-500' : 'bg-red-500'}`} />
                Backend {health.status}
              </span>
              <span className="text-slate-500">
                {health.mock_mode ? 'Mock mode' : `Model: ${health.model}`}
              </span>
            </div>
          )}
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto w-full px-6 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 h-[calc(100vh-8rem)]">
          <ChatPanel
            customers={customers}
            selectedCustomer={selectedCustomer}
            onCustomerChange={setSelectedCustomer}
            onTraceUpdate={setTraceId}
          />
          <TracePanel traceId={traceId} />
        </div>
      </main>
    </div>
  );
}
