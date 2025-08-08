/* global React, ReactDOM, window, document, fetch, WebSocket */
const { useEffect, useMemo, useRef, useState } = React;
// Robust Framer Motion detection with fallbacks
const FM = window['framer-motion'] || window.framerMotion || {};
let motion = FM.motion;
let AnimatePresence = FM.AnimatePresence;
if (!motion) {
  motion = {
    div: (props) => React.createElement('div', props, props.children),
    tr: (props) => React.createElement('tr', props, props.children)
  };
}
if (!AnimatePresence) {
  AnimatePresence = ({ children }) => React.createElement(React.Fragment, null, children);
}

function useCallsStream() {
  const [calls, setCalls] = useState({});
  useEffect(() => {
    const url = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/calls/ws';
    const ws = new WebSocket(url);
    ws.onmessage = (ev) => {
      try {
        const e = JSON.parse(ev.data);
        if (e.type === 'call_status') {
          setCalls(prev => {
            const next = { ...prev };
            const c = next[e.id] || { id: e.id, lead: '-', campaign: '-', status: '-', elapsed: '0s', buyer: '-', payout: '-' };
            c.status = e.status;
            next[e.id] = c;
            return next;
          });
        }
      } catch {}
    };
    return () => ws.close();
  }, []);
  return calls;
}

function Header() {
  return (
    <header>
      <div className="brand">
        <img src="https://www.quotingfast.com/qfqflogo.png" alt="Logo"/>
        <div className="title">AI Caller — Live Ops</div>
      </div>
      <div className="badge">Online</div>
    </header>
  );
}

function QuickTest() {
  const [leadId, setLeadId] = useState(1);
  const [campaignId, setCampaignId] = useState(1);
  const [msg, setMsg] = useState('');

  async function dial() {
    setMsg('Dialing...');
    try {
      const res = await fetch('/calls/dial', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ lead_id: Number(leadId), campaign_id: Number(campaignId) })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setMsg(`Call ${data.call_id} created`);
    } catch (e) {
      setMsg('Error dialing');
    }
  }

  return (
    <div className="card">
      <h3>Quick Test</h3>
      <div className="row">
        <label>Lead ID <input type="number" value={leadId} onChange={e=>setLeadId(e.target.value)} style={{width:100}}/></label>
        <label>Campaign ID <input type="number" value={campaignId} onChange={e=>setCampaignId(e.target.value)} style={{width:110}}/></label>
        <button onClick={dial}>Dial</button>
        <span className="help">{msg}</span>
      </div>
      <div className="help" style={{marginTop:6}}>Tip: Import test leads via API if needed.</div>
    </div>
  );
}

function SeedLead({ onSeed }) {
  const [state, setState] = useState('FL');
  const [name, setName] = useState('Alex');
  const [phone, setPhone] = useState('+15551230001');
  const [msg, setMsg] = useState('');

  async function create() {
    setMsg('Seeding...');
    try {
      const res = await fetch('/leads/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone, name, state, source: 'ui' })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setMsg(`Lead ${data.id} created`);
      onSeed?.(data.id);
    } catch (e) {
      setMsg('Failed to seed lead');
    }
  }

  return (
    <div className="card" style={{marginTop:12}}>
      <h3>Seed Lead</h3>
      <div className="row">
        <label>Name <input type="text" value={name} onChange={e=>setName(e.target.value)} style={{width:140}}/></label>
        <label>Phone <input type="text" value={phone} onChange={e=>setPhone(e.target.value)} style={{width:160}}/></label>
        <label>State <input type="text" value={state} onChange={e=>setState(e.target.value)} style={{width:70}}/></label>
        <button onClick={create}>Create Lead</button>
        <span className="help">{msg}</span>
      </div>
    </div>
  );
}

function KPIs() {
  const items = [
    ['Current Calls', '0'], ['Answer Rate', '--'], ['Transfer Rate', '--'],
    ['CPA (Today)', '--'], ['RPC (Today)', '--'], ['Billable %', '--']
  ];
  return (
    <div className="kpis">
      {items.map(([label, val]) => (
        <motion.div key={label} className="card kpi" initial={{opacity:0, y:8}} animate={{opacity:1, y:0}} transition={{duration:.25}}>
          <div>{label}</div>
          <strong>{val}</strong>
        </motion.div>
      ))}
    </div>
  );
}

function LiveTable({ calls }) {
  const rows = Object.values(calls);
  return (
    <div>
      <div className="section-title">Live Calls</div>
      <table>
        <thead>
          <tr><th>Call ID</th><th>Lead</th><th>Campaign</th><th>Status</th><th>Elapsed</th><th>Buyer</th><th>Payout</th></tr>
        </thead>
        <tbody>
          <AnimatePresence>
            {rows.map(c => (
              <motion.tr key={c.id} initial={{opacity:0, y:6}} animate={{opacity:1, y:0}} exit={{opacity:0}}>
                <td>{c.id}</td>
                <td>{c.lead}</td>
                <td>{c.campaign}</td>
                <td><span className="status">{c.status}</span></td>
                <td>{c.elapsed}</td>
                <td>{c.buyer}</td>
                <td>{c.payout}</td>
              </motion.tr>
            ))}
          </AnimatePresence>
        </tbody>
      </table>
    </div>
  );
}

function TwilioSetup() {
  const [phone, setPhone] = useState('+18445117954');
  const [msg, setMsg] = useState('Sets Voice URL to this API\'s /twilio/voice.');

  async function configure() {
    setMsg('Configuring...');
    try {
      const res = await fetch('/twilio/configure', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone })
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setMsg(`Configured to ${data.voice_url}`);
    } catch (e) {
      setMsg('Failed to configure. Check credentials/server logs.');
    }
  }

  return (
    <div className="card" style={{marginTop:12}}>
      <h3>Twilio Setup</h3>
      <div className="row" style={{marginBottom:8}}>
        <label>Phone Number <input type="text" value={phone} onChange={e=>setPhone(e.target.value)} style={{width:180}}/></label>
        <button onClick={configure}>Configure Webhook</button>
      </div>
      <div className="help">{msg}</div>
    </div>
  );
}

function GettingStarted() {
  return (
    <div className="card">
      <h3>Getting Started</h3>
      <ol className="help" style={{margin:0, paddingLeft:16}}>
        <li>Use Seed Lead to quickly create a test lead.</li>
        <li>Paste the new ID in Quick Test and click Dial.</li>
        <li>Configure Twilio to point to this API webhook.</li>
      </ol>
    </div>
  );
}

function App() {
  const calls = useCallsStream();
  const [lastLeadId, setLastLeadId] = useState(null);
  return (
    <div className="wrap">
      <Header />
      <div className="grid">
        <div>
          <QuickTest />
          <SeedLead onSeed={setLastLeadId} />
          <KPIs />
          <LiveTable calls={calls} />
        </div>
        <div>
          <GettingStarted />
          <TwilioSetup />
        </div>
      </div>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(<App />);

