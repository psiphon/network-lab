import React, { useEffect, useState } from 'react';
const theme = {bg:'#f6f8fb', text:'#0f1724', muted:'#6b7280', primary:'#0b63ff', card:'#ffffff', border:'#e6eaf0', accent:'#06b6d4', snackBg:'#0f1724'};

export default function App(){
  const [status, setStatus] = useState(null);
  const [snack, setSnack] = useState(null);
  const [lastAction, setLastAction] = useState(null);
  const [apiKey, setApiKey] = useState(()=> (typeof window !== 'undefined' ? localStorage.getItem('admin_api_key') : '') || '');

  // UI tabs state (synced to URL query param 'tab')
  const getInitialTab = ()=>{
    try{ const p = new URLSearchParams(window.location.search); const t = p.get('tab'); return t || 'System'; }catch(e){ return 'System'; }
  };
  const [tab, setTab] = useState(getInitialTab);
  const selectTab = (name)=>{
    setTab(name);
    try{
      const p = new URLSearchParams(window.location.search);
      p.set('tab', name);
      const newUrl = window.location.pathname + (p.toString() ? '?' + p.toString() : '');
      window.history.replaceState({}, '', newUrl);
    }catch(e){}
  };
  useEffect(()=>{
    const onPop = ()=>{ try{ const p = new URLSearchParams(window.location.search); const t = p.get('tab'); if(t) setTab(t);}catch(e){} };
    window.addEventListener('popstate', onPop);
    return ()=> window.removeEventListener('popstate', onPop);
  },[]);
  const [showReservationForm, setShowReservationForm] = useState(false);

  const tabButtonStyle = (name)=>({
    padding:'8px 12px',
    borderRadius:8,
    border:`1px solid ${tab===name ? theme.primary : 'transparent'}`,
    background: tab===name ? theme.primary : 'transparent',
    color: tab===name ? '#fff' : theme.text,
    cursor:'pointer'
  });

  useEffect(()=>{
    fetch('/api/status').then(r=>r.json()).then(setStatus).catch(()=>setStatus({error:true}));
  },[])

  useEffect(()=>{
    // persist admin API key to localStorage
    try{ if(typeof window !== 'undefined') localStorage.setItem('admin_api_key', apiKey); }catch(e){}
  },[apiKey]);

  const showSnack = (msg, action)=>{
    setSnack({msg, action});
    setTimeout(()=>setSnack(null), 8000);
  }

  const undoLast = async ()=>{
    if(!lastAction){
      showSnack('Nothing to undo');
      return;
    }
    try{
      await fetch('/api/undo', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(lastAction)});
      showSnack('Undo requested');
      setLastAction(null);
    }catch(e){
      showSnack('Undo failed; check server');
    }
  }

  return (
    <div style={{padding:20,fontFamily:'Inter, sans-serif', maxWidth:1100, margin:'0 auto', background: theme.bg, color: theme.text, minHeight: '100vh'}}>
      <h1 style={{marginTop:0}}>Home Lab Dashboard</h1>
      <div style={{margin:'8px 0 16px 0', display:'flex', gap:8, alignItems:'center', flexWrap:'wrap'}}>
        <input aria-label="admin-api-key" placeholder="Admin API key (for orchestration/chat)" value={apiKey} onChange={e=>setApiKey(e.target.value)} style={{padding:8, borderRadius:6, border:`1px solid ${theme.border}`}} />
        <small style={{color:theme.muted}}>Saved to localStorage</small>
      </div>

      <div style={{display:'flex', gap:8, marginBottom:16}}>
        <button onClick={()=>selectTab('System')} style={tabButtonStyle('System')}>System</button>
        <button onClick={()=>selectTab('Devices')} style={tabButtonStyle('Devices')}>Devices</button>
        <button onClick={()=>selectTab('Chat')} style={tabButtonStyle('Chat')}>Chat</button>
        <button onClick={()=>selectTab('DNS')} style={tabButtonStyle('DNS')}>DNS</button>
      </div>

      <div style={{display:'flex', gap:12, flexWrap:'wrap'}}>
        {tab === 'System' && (
          <div style={{flex:'1 1 100%'}}>
            <section style={panelStyle()}>
              <h2>System</h2>
              <pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(status,null,2)}</pre>
            </section>
          </div>
        )}

        {tab === 'Devices' && (
          <div style={{flex:'1 1 100%'}}>
            <section style={panelStyle()}>
              <div style={{display:'flex', justifyContent:'space-between', alignItems:'center'}}>
                <h2 style={{margin:0}}>Devices</h2>
                <div>
                  <button onClick={()=>setShowReservationForm(s=>!s)} style={{marginRight:8}}>{showReservationForm ? 'Cancel' : 'Add'}</button>
                </div>
              </div>
              <div style={{marginTop:8}}>
                <DeviceList showSnack={showSnack} setLastAction={setLastAction} />
              </div>
              {showReservationForm && (
                <div style={{marginTop:12}}>
                  <section style={{...panelStyle(), padding:12}}>
                    <h3 style={{marginTop:0}}>New Reservation</h3>
                    <ReservationsForm showSnack={showSnack} setLastAction={setLastAction} />
                  </section>
                </div>
              )}
            </section>
          </div>
        )}

        {tab === 'Chat' && (
          <div style={{flex:'1 1 100%'}}>
            <section style={panelStyle()}>
              <h2>Chat Assistant</h2>
              <ChatPanel showSnack={showSnack} setLastAction={setLastAction} />
            </section>
          </div>
        )}

        {tab === 'DNS' && (
          <div style={{flex:'1 1 100%'}}>
            <section style={panelStyle()}>
              <h2>DNS Table</h2>
              <DnsTable showSnack={showSnack} setLastAction={setLastAction} />
            </section>
          </div>
        )}
      </div>

      {snack && (
        <div style={{position:'fixed', right:16, bottom:16, background:theme.snackBg, color:'#fff', padding:'10px 14px', borderRadius:8, boxShadow:'0 6px 24px rgba(2,6,23,0.35)'}}>
          <span style={{marginRight:12}}>{snack.msg}</span>
          {snack.action && <button onClick={snack.action} style={{background:theme.card,border:'none',padding:'6px',borderRadius:4}}>Action</button>}
          <button onClick={undoLast} style={{marginLeft:8, background:theme.primary,color:'#fff',border:'none',padding:'6px',borderRadius:4}}>Undo</button>
        </div>
      )}
    </div>
  )
}

const panelStyle = ()=>({border:`1px solid ${theme.border}`, padding:16, borderRadius:10, background:theme.card, boxShadow:'0 8px 24px rgba(15,23,36,0.06)'});

function ChatPanel({showSnack, setLastAction}){
  const [input, setInput] = React.useState('');
  const [messages, setMessages] = React.useState([]);
  const [streaming, setStreaming] = React.useState(false);
  const [listening, setListening] = React.useState(false);
  const recognitionRef = React.useRef(null);

  useEffect(()=>{
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(!SpeechRecognition) return;
    const r = new SpeechRecognition();
    r.lang = 'en-US';
    r.interimResults = true;
    r.onresult = (ev)=>{
      const txt = Array.from(ev.results).map(r=>r[0].transcript).join('');
      setInput(txt);
    };
    r.onend = ()=> setListening(false);
    recognitionRef.current = r;
  },[]);

  const startVoice = ()=>{
    const r = recognitionRef.current;
    if(!r) return showSnack('Voice not supported in this browser');
    r.start();
    setListening(true);
  }

  const stopVoice = ()=>{
    const r = recognitionRef.current; if(r) r.stop(); setListening(false);
  }

  const send = async ()=>{
    if(!input) return;
    const userMsg = {role:'user', text: input};
    setMessages(m=>[...m, userMsg]);
    setInput('');
    setStreaming(true);

    try{
      const resp = await fetch('/api/chat/', {
        method: 'POST',
        headers: {'Content-Type':'application/json', ...getXApiKeyHeader()},
        body: JSON.stringify({text: input, actor: 'web'})
      });

      if(!resp.body){
        setMessages(m=>[...m, {role:'assistant', text: 'No response body from server'}]);
        setStreaming(false);
        return;
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let assistantText = '';

      while(true){
        const {done, value} = await reader.read();
        if(done) break;
        const chunk = decoder.decode(value, {stream:true});
        assistantText += chunk;
        setMessages(m=>{
          const copy = m.slice();
          if(copy.length>0 && copy[copy.length-1].role==='assistant'){
            copy[copy.length-1] = {role:'assistant', text: assistantText};
          } else {
            copy.push({role:'assistant', text: assistantText});
          }
          return copy;
        });
      }

    }catch(e){
      setMessages(m=>[...m, {role:'assistant', text: 'Chat error: '+String(e)}]);
    }

    setStreaming(false);
  }

  return (
    <div>
      <div style={{border:'1px solid #ddd', padding:10, height:220, overflow:'auto', background:'#f9f9f9'}}>
        {messages.map((m,idx)=> (
          <div key={idx} style={{margin:'6px 0'}}>
            <strong style={{textTransform:'capitalize'}}>{m.role}:</strong> <span>{m.text}</span>
          </div>
        ))}
      </div>
      <div style={{marginTop:8, display:'flex', gap:8}}>
        <input aria-label="chat-input" style={{flex:1, padding:8}} value={input} onChange={e=>setInput(e.target.value)} placeholder="Type or use voice typing (tap mic)" />
        <button onClick={listening? stopVoice: startVoice} title="Voice input">{listening? 'Stop' : '🎤'}</button>
        <button onClick={send} disabled={streaming} style={{minWidth:80}}>{streaming? '...' : 'Send'}</button>
      </div>
      <small style={{color:'#666'}}>On Android, enable microphone permission and use Chrome for best results.</small>
    </div>
  )
}

function DeviceList({showSnack, setLastAction}){
  const [devices, setDevices] = React.useState([]);
  useEffect(()=>{ fetch('/api/devices').then(r=>r.json()).then(data=> setDevices(Array.isArray(data) ? data : (data && Array.isArray(data.leases) ? data.leases : []))).catch(()=>setDevices([])); },[]);

  const removeDevice = async (identifier)=>{
    const id = identifier;
    if(!confirm(`Remove device ${id}? This will delete any reservation.`)) return;
    try{
      const r = await fetch(`/api/devices/${encodeURIComponent(id)}`, {method:'DELETE'});
      if(r.ok){
        setDevices(d=> Array.isArray(d) ? d.filter(x=> (x['hw-address'] || x.mac || x.id || x['ip-address']) !== id) : []);
        setLastAction({type:'delete-device', id});
        setShowSnackLocal(showSnack, 'Device removed');
      } else {
        setShowSnackLocal(showSnack, 'Delete failed');
      }
    }catch(e){ setShowSnackLocal(showSnack, 'Delete error'); }
  }

  return (
    <div style={{maxHeight:'50vh', overflowY:'auto'}}>
      <div style={{overflowX:'auto'}}>
        <table style={{width:'100%', borderCollapse:'collapse', minWidth:520}}>
          <thead>
            <tr><th style={th}>Hostname</th><th style={th}>MAC</th><th style={th}>IP</th><th style={th}>Actions</th></tr>
          </thead>
          <tbody>
            {Array.isArray(devices) && devices.map(d=> {
              const mac = d['hw-address'] || d.mac || d.id || '';
              const ip = d['ip-address'] || d.ip || '';
              const hostname = d.hostname || d.name || '';
              const key = mac || ip || hostname;
              return (
                <tr key={key}>
                  <td style={td}>{hostname}</td>
                  <td style={td}>{mac}</td>
                  <td style={td}>{ip}</td>
                  <td style={td}><button onClick={()=>removeDevice(mac || ip)} style={{color:'#c00'}}>Delete</button></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function ReservationsForm({showSnack, setLastAction}){
  const [mac, setMac] = React.useState('');
  const [ip, setIp] = React.useState('');
  const [host, setHost] = React.useState('');

  const add = async ()=>{
    if(!mac || !ip) return setShowSnackLocal(showSnack, 'MAC and IP required');
    try{
      const r = await fetch('/api/dhcp/reserve', {method:'POST', headers:{'Content-Type':'application/json', ...getXApiKeyHeader()}, body: JSON.stringify({hostname: host, mac, ip})});
      if(r.ok){
        setShowSnackLocal(showSnack, 'Reservation added');
        setLastAction({type:'add-reservation', mac, ip, hostname: host});
        setMac(''); setIp(''); setHost('');
      } else {
        setShowSnackLocal(showSnack, 'Failed to add reservation');
      }
    }catch(e){ setShowSnackLocal(showSnack, 'Error adding reservation'); }
  }

  return (
    <div style={{marginTop:8}}>
      <div style={{display:'flex', gap:8, marginBottom:8}}>
        <input placeholder='MAC' value={mac} onChange={e=>setMac(e.target.value)} />
        <input placeholder='IP' value={ip} onChange={e=>setIp(e.target.value)} />
      </div>
      <div style={{display:'flex', gap:8}}>
        <input placeholder='Hostname (optional)' value={host} onChange={e=>setHost(e.target.value)} style={{flex:1}} />
        <button onClick={add}>Reserve</button>
      </div>
    </div>
  )
}

function DnsTable({showSnack, setLastAction}){
  const [entries, setEntries] = React.useState([]);
  useEffect(()=>{ fetch('/api/dns').then(r=>r.json()).then(setEntries).catch(()=>setEntries([])); },[]);

  const deleteRecord = async (name)=>{
    if(!confirm(`Delete DNS record ${name}?`)) return;
    try{
      const r = await fetch(`/api/dns/${encodeURIComponent(name)}`, {method:'DELETE'});
      if(r.ok){
        setEntries(e=>e.filter(x=>x.name!==name));
        setLastAction({type:'delete-dns', name});
        setShowSnackLocal(showSnack, 'DNS record deleted');
      } else setShowSnackLocal(showSnack, 'Delete failed');
    }catch(e){ setShowSnackLocal(showSnack, 'Delete error'); }
  }

  return (
    <div style={{maxHeight:220, overflow:'auto'}}>
      <table style={{width:'100%', borderCollapse:'collapse'}}>
        <thead>
          <tr><th style={th}>Name</th><th style={th}>Type</th><th style={th}>Value</th><th style={th}>Actions</th></tr>
        </thead>
        <tbody>
          {Array.isArray(entries) && entries.map(en=> (
            <tr key={en.name}>
              <td style={td}>{en.name}</td>
              <td style={td}>{en.type}</td>
              <td style={td}>{en.value}</td>
              <td style={td}><button onClick={()=>deleteRecord(en.name)} style={{color:'#c00'}}>Delete</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const th = {textAlign:'left', borderBottom:'1px solid #eee', padding:'6px 8px', whiteSpace:'nowrap'};
const td = {padding:'6px 8px', borderBottom:'1px solid #fafafa', wordBreak:'break-all', overflowWrap:'break-word'};

function setShowSnackLocal(showSnack, msg){ if(typeof showSnack === 'function') showSnack(msg); }

function getXApiKeyHeader(){
  try{
    const key = (typeof window !== 'undefined' && (localStorage.getItem('admin_api_key') || localStorage.getItem('apiKey'))) || '';
    return key ? {'x-api-key': key} : {};
  }catch(e){
    return {};
  }
}

