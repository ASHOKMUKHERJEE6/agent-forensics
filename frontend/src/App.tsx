import React, { useState } from 'react';
import { Play, AlertOctagon, TerminalSquare, BrainCircuit, Search, Clock, FileDiff } from 'lucide-react';

const mockTrace = [
  { id: 1, type: 'thought', time: '14:32:01.002', text: 'I need to find the customer record in Stripe.', latency: '-' },
  { id: 2, type: 'tool', time: '14:32:01.500', name: 'stripe_search', args: '{"query": "email: test@example.com"}', result: '{"id": "cus_123", "balance": 0}', latency: '498ms' },
  { id: 3, type: 'thought', time: '14:32:02.100', text: 'Now I will issue a refund for cus_123.', latency: '-' },
  { id: 4, type: 'tool', time: '14:32:03.000', name: 'stripe_refund', args: '{"customer": "cus_123", "amount": 5000}', result: 'ERROR: Cannot refund charge that has been disputed.', latency: '900ms', error: true },
  { id: 5, type: 'anomaly', time: '14:32:03.050', text: 'Agent entered failure loop after Stripe API error.', rootCause: 'Unhandled Tool Exception (Disputed Charge)' }
];

export default function App() {
  const [activeFrame, setActiveFrame] = useState(0);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-300 font-sans">
      {/* Navbar */}
      <nav className="border-b border-slate-800 bg-slate-900/50 p-4 flex justify-between items-center">
        <div className="flex items-center space-x-3">
          <TerminalSquare className="text-emerald-500" />
          <h1 className="text-xl font-bold text-white tracking-tight">Agent<span className="text-emerald-500">Forensics</span></h1>
          <span className="px-2 py-1 text-xs rounded-full bg-slate-800 text-slate-400 border border-slate-700">Flight Recorder</span>
        </div>
        <div className="flex space-x-4">
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input type="text" placeholder="Search Trace ID..." className="pl-9 pr-4 py-2 bg-slate-900 border border-slate-700 rounded-md text-sm focus:outline-none focus:border-emerald-500 transition-colors" />
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto p-6 grid grid-cols-12 gap-6">
        
        {/* Left Col: Trace Timeline */}
        <div className="col-span-4 bg-slate-900/50 border border-slate-800 rounded-xl p-4">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-white">Execution Timeline</h2>
            <button className="flex items-center space-x-1 text-emerald-400 hover:text-emerald-300 text-sm font-medium">
              <Play className="h-4 w-4" />
              <span>Replay</span>
            </button>
          </div>
          
          <div className="space-y-4">
            {mockTrace.map((frame, idx) => (
              <div 
                key={frame.id} 
                onClick={() => setActiveFrame(idx)}
                className={`p-3 rounded-lg border cursor-pointer transition-all ${activeFrame === idx ? 'bg-slate-800 border-emerald-500/50' : 'bg-slate-900/30 border-slate-800 hover:border-slate-600'} ${frame.error ? 'border-rose-500/50 bg-rose-950/20' : ''}`}
              >
                <div className="flex items-center space-x-3">
                  {frame.type === 'thought' && <BrainCircuit className="h-5 w-5 text-indigo-400" />}
                  {frame.type === 'tool' && <TerminalSquare className={`h-5 w-5 ${frame.error ? 'text-rose-400' : 'text-emerald-400'}`} />}
                  {frame.type === 'anomaly' && <AlertOctagon className="h-5 w-5 text-amber-400" />}
                  <div className="flex-1">
                    <p className="text-sm font-medium text-slate-200">{frame.type === 'tool' ? `Call: ${frame.name}` : frame.type.toUpperCase()}</p>
                    <p className="text-xs text-slate-500 flex items-center mt-1"><Clock className="h-3 w-3 mr-1"/> {frame.time}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Col: Frame Inspector */}
        <div className="col-span-8 space-y-6">
          <div className="bg-slate-900/50 border border-slate-800 rounded-xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">Frame Inspector</h2>
              <span className="text-xs font-mono bg-slate-800 px-2 py-1 rounded text-slate-400">Trace: trc_9f8a7b6c5d4e</span>
            </div>
            
            <div className="bg-slate-950 rounded-lg p-4 font-mono text-sm border border-slate-800 overflow-x-auto">
              {mockTrace[activeFrame].type === 'thought' && (
                <div className="text-indigo-300">
                  <span className="text-slate-500">{'// Agent Thought Process'}</span><br/>
                  > {mockTrace[activeFrame].text}
                </div>
              )}
              {mockTrace[activeFrame].type === 'tool' && (
                <div>
                  <span className="text-emerald-400">{'[TOOL CALL] '}</span><span className="text-white">{mockTrace[activeFrame].name}</span><br/>
                  <br/>
                  <span className="text-slate-500">{'// Arguments'}</span><br/>
                  <span className="text-slate-300">{mockTrace[activeFrame].args}</span><br/><br/>
                  <span className="text-slate-500">{'// Result'}</span><br/>
                  <span className={mockTrace[activeFrame].error ? 'text-rose-400' : 'text-slate-300'}>{mockTrace[activeFrame].result}</span><br/><br/>
                  <span className="text-slate-500">{'// Latency'}</span><br/>
                  <span className="text-amber-300">{mockTrace[activeFrame].latency}</span>
                </div>
              )}
              {mockTrace[activeFrame].type === 'anomaly' && (
                <div className="text-amber-400">
                  <span className="text-slate-500">{'// Anomaly Detected by Baseline Model'}</span><br/>
                  > {mockTrace[activeFrame].text}<br/><br/>
                  <span className="text-rose-400 font-bold">ROOT CAUSE: {mockTrace[activeFrame].rootCause}</span>
                </div>
              )}
            </div>
          </div>
          
          {mockTrace[activeFrame].type === 'anomaly' && (
             <div className="bg-rose-950/20 border border-rose-900/50 rounded-xl p-6">
                <h3 className="text-rose-400 font-semibold mb-2 flex items-center"><FileDiff className="mr-2 h-5 w-5"/> Diff vs. Last Successful Run</h3>
                <p className="text-sm text-slate-300">In the last successful run for this task type, the <code className="text-emerald-400 bg-slate-900 px-1 rounded">stripe_refund</code> tool succeeded because the invoice was not disputed. The agent failed to check the dispute status before issuing the refund.</p>
             </div>
          )}
        </div>

      </main>
    </div>
  );
}
