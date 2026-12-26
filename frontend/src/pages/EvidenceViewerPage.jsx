import React, { useEffect, useState } from 'react';
import { FileSearch } from 'lucide-react';
import { incidentsApi } from '../services/api';
import { LoadingState, PageHeader, SeverityBadge } from '../components/UIPrimitives';

export default function EvidenceViewerPage() {
  const [incidents, setIncidents] = useState([]);
  const [selectedId, setSelectedId] = useState('INC-01');
  const [evidence, setEvidence] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    incidentsApi.list().then((r) => {
      setIncidents(r.data);
      if (r.data[0]) setSelectedId(r.data[0].incident_id);
      setLoading(false);
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    incidentsApi.evidence(selectedId).then((r) => setEvidence(r.data.evidence));
  }, [selectedId]);

  if (loading) return <LoadingState />;

  return (
    <div>
      <PageHeader title="Evidence Viewer" subtitle="Inspect raw deterministic evidence artifacts backing every incident rule trigger." />
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="nexus-card p-3 space-y-2 h-fit">
          {incidents.map((i) => (
            <button
              key={i.incident_id}
              onClick={() => setSelectedId(i.incident_id)}
              className={`w-full text-left p-3 rounded-lg border transition ${
                selectedId === i.incident_id ? 'bg-blue-600/15 border-blue-500/40' : 'bg-navy-900 border-navy-700 hover:border-navy-600'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="font-mono text-xs font-bold text-blue-400">{i.incident_id}</span>
                <SeverityBadge severity={i.severity} />
              </div>
              <div className="text-xs text-slate-200 font-medium truncate">{i.title}</div>
            </button>
          ))}
        </div>
        <div className="lg:col-span-3 space-y-4">
          {evidence.map((ev) => (
            <div key={ev.evidence_ref} className="nexus-card overflow-hidden">
              <div className="px-5 py-3 bg-navy-850 border-b border-navy-700 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <FileSearch className="w-4 h-4 text-sky-400" />
                  <span className="font-mono text-xs font-bold text-sky-300">{ev.evidence_ref}</span>
                </div>
                <span className="text-xs text-slate-400">{ev.evidence_type} • {ev.source}</span>
              </div>
              <pre className="p-4 text-xs font-mono text-slate-200 overflow-x-auto max-h-96">{JSON.stringify(ev.payload, null, 2)}</pre>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
