import React, { useEffect, useState } from 'react';

export default function App(){
  const [status, setStatus] = useState(null);
  const [snack, setSnack] = useState(null);
  const [lastAction, setLastAction] = useState(null);
  const [apiKey, setApiKey] = useState(()=> (typeof window !== 'undefined' ? localStorage.getItem('admin_api_key') : '') || '');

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
    <div style={{padding:12,fontFamily:'Inter, sans-serif', maxWidth:1100, margin:'0 auto'}}>
      <h1>Home Lab Dashboard</h1>
      <div style={{margin:'8px 0 16px 0', display:'flex', gap:8, alignItems:'center'}}>
        <input aria-label="admin-api-key" placeholder="Admin API key (for orchestration/chat)" value={apiKey} onChange={e=>setApiKey(e.target.value)} style={{padding:6}} />
        <small style={{color:'#666'}}>Saved to localStorage</small>
      </div>
      <div style={{display:'flex', flexWrap:'wrap', gap:12}}>
        <div style={{flex:'1 1 320px', minWidth:300}}>
          <section style={panelStyle()}>
            <h2>System</h2>
            <pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(status,null,2)}</pre>
          </section>
          <section style={panelStyle()}>
            <h2>Devices & Reservations</h2>
            <DeviceList showSnack={showSnack} setLastAction={setLastAction} />
            <ReservationsForm showSnack={showSnack} setLastAction={setLastAction} />
          </section>
        </div>

        <div style={{flex:'1 1 420px', minWidth:320}}>
          <section style={panelStyle()}>
            <h2>Chat Assistant</h2>
            <ChatPanel showSnack={showSnack} setLastAction={setLastAction} />
          </section>
          <section style={panelStyle()}>
            <h2>DNS Table</h2>
            <DnsTable showSnack={showSnack} setLastAction={setLastAction} />
          </section>
        </div>
      </div>

      {snack && (
        <div style={{position:'fixed', right:16, bottom:16, background:'#222', color:'#fff', padding:'10px 14px', borderRadius:8}}>
          <span style={{marginRight:12}}>{snack.msg}</span>
          {snack.action && <button onClick={snack.action} style={{background:'#fff',border:'none',padding:'6px',borderRadius:4}}>Action</button>}
          <button onClick={undoLast} style={{marginLeft:8, background:'#444',color:'#fff',border:'none',padding:'6px',borderRadius:4}}>Undo</button>
        </div>
      )}
    </div>
  )
}

const panelStyle = ()=>({border:'1px solid #e6e6e6', padding:12, borderRadius:8, background:'#fff', boxShadow:'0 1px 2px rgba(0,0,0,0.03)'});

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

  const removeDevice = async (id)=>{
    if(!confirm('Remove device? This will delete any reservation.')) return;
    try{
      const r = await fetch(`/api/devices/${id}`, {method:'DELETE'});
      if(r.ok){
        setDevices(d=> Array.isArray(d) ? d.filter(x=>x.id!==id) : []);
        setLastAction({type:'delete-device', id});
        setShowSnackLocal(showSnack, 'Device removed');
      } else {
        setShowSnackLocal(showSnack, 'Delete failed');
      }
    }catch(e){ setShowSnackLocal(showSnack, 'Delete error'); }
  }

  return (
    <div>
      <ul style={{paddingLeft:18}}>
        {Array.isArray(devices) && devices.map(d=> (
          <li key={d.id} style={{marginBottom:6}}>
            <strong>{d.hostname}</strong> <small style={{color:'#666'}}>{d.mac} • {d.ip}</small>
            <div style={{marginTop:4}}>
              <button onClick={()=>removeDevice(d.id)} style={{color:'#c00'}}>Delete</button>
            </div>
          </li>
        ))}
      </ul>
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

const th = {textAlign:'left', borderBottom:'1px solid #eee', padding:'6px 8px'};
const td = {padding:'6px 8px', borderBottom:'1px solid #fafafa'};

function setShowSnackLocal(showSnack, msg){ if(typeof showSnack === 'function') showSnack(msg); }

function getXApiKeyHeader(){
  try{
    const key = (typeof window !== 'undefined' && (localStorage.getItem('admin_api_key') || localStorage.getItem('apiKey'))) || '';
    return key ? {'x-api-key': key} : {};
  }catch(e){
    return {};
  }
}

