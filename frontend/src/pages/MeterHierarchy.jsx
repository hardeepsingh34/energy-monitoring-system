import { useEffect, useMemo, useState } from 'react';
import { hierarchyApi } from '../api/hierarchyApi';
import '../styles/meter-hierarchy.css';

const blank = () => ({hierarchy_name:'New distribution', nodes:[]});
const errorText = e => typeof e.response?.data?.detail === 'string' ? e.response.data.detail : e.message || 'Request failed';
const uuid = () => crypto.randomUUID();
function descendants(nodes, id) {
  const found = new Set([id]);
  const stack = [id];
  while(stack.length) {
    const p = stack.pop();
    for(const n of nodes) if(n.parent_id === p && !found.has(n.node_id)) {found.add(n.node_id); stack.push(n.node_id);}
  }
  return found;
}
export default function MeterHierarchy() {
  const [list,setList] = useState([]), [devices,setDevices] = useState([]);
  const [draft,setDraft] = useState(blank), [selected,setSelected] = useState(null);
  const [collapsed,setCollapsed] = useState(new Set());
  const [busy,setBusy] = useState(true), [ready,setReady] = useState(false), [dirty,setDirty] = useState(false);
  const [error,setError] = useState(''), [notice,setNotice] = useState('');
  const [addId,setAddId] = useState('');
  useEffect(()=>{
    let active=true;
    Promise.all([hierarchyApi.list(),hierarchyApi.devices()]).then(([h,d])=>{
      if(!active)return;
      const meters=Array.isArray(d)?d:d.devices;
      if(!Array.isArray(h)||!Array.isArray(meters))throw new Error('Unexpected hierarchy or device API response');
      setList(h);setDevices(meters.filter(m=>m.enabled!==false && m.device_id));setReady(true);
    }).catch(e=>{if(active)setError(errorText(e));}).finally(()=>{if(active)setBusy(false);});
    return ()=>{active=false;};
  },[]);
  useEffect(()=>{if(!dirty)return;const warn=e=>{e.preventDefault();e.returnValue='';};window.addEventListener('beforeunload',warn);return()=>window.removeEventListener('beforeunload',warn);},[dirty]);
  const nodes=draft.nodes;
  const current=nodes.find(n=>n.node_id===selected);
  const used=new Set(nodes.map(n=>n.device_id));
  const available=devices.filter(d=>!used.has(d.device_id));
  const deviceLabel=d=>`${d.device_name || d.model || 'Meter'} — ${d.ip_address || ''}:${d.port ?? 502} / ${d.unit_id ?? 1}`;
  const flat=useMemo(()=>{
    const children=new Map();for(const n of nodes){const a=children.get(n.parent_id)||[];a.push(n);children.set(n.parent_id,a);}
    for(const a of children.values())a.sort((a,b)=>a.display_order-b.display_order);
    const result=[],seen=new Set(),stack=(children.get(null)||[]).slice().reverse().map(n=>({n,depth:0}));
    while(stack.length){const item=stack.pop();if(seen.has(item.n.node_id))continue;seen.add(item.n.node_id);result.push(item);if(!collapsed.has(item.n.node_id))for(const n of (children.get(item.n.node_id)||[]).slice().reverse())stack.push({n,depth:item.depth+1});}
    return result;
  },[nodes,collapsed]);
  function edit(next){setDraft(next);setDirty(true);setNotice('');setError('');}
  function patch(id,fields){edit({...draft,nodes:nodes.map(n=>n.node_id===id?{...n,...fields}:n)});}
  async function load(id){
    if(dirty&&!window.confirm('Discard unsaved changes?'))return;
    setBusy(true);setError('');setNotice('');
    try{const next=id?await hierarchyApi.get(id):blank();setDraft(next);setSelected(next.nodes.find(n=>n.parent_id===null)?.node_id||null);setCollapsed(new Set());setDirty(false);setAddId('');}catch(e){setError(errorText(e));}finally{setBusy(false);}
  }
  function add(){const d=available.find(d=>d.device_id===addId);if(!d||nodes.length>=2000||(!current&&nodes.length))return;
    const n={node_id:uuid(),parent_id:current?.node_id??null,device_id:d.device_id,node_name:(d.device_name||d.model||'Meter').slice(0,150),display_order:nodes.length};
    edit({...draft,nodes:[...nodes,n]});setSelected(n.node_id);setAddId('');setCollapsed(old=>{const s=new Set(old);s.delete(n.parent_id);return s;});
  }
  function move(id,parent){const n=nodes.find(n=>n.node_id===id);if(!n||n.parent_id===null||!nodes.some(n=>n.node_id===parent)||descendants(nodes,id).has(parent))return;patch(id,{parent_id:parent});}
  function reroot(){if(!current||current.parent_id===null)return;if(!window.confirm('Reverse the parent links along the path to this meter? Confirm this matches the actual electrical distribution before saving.'))return;
    const parents=new Map();let n=current, previous=null;while(n){parents.set(n.node_id,previous);previous=n.node_id;n=nodes.find(x=>x.node_id===n.parent_id);}
    edit({...draft,nodes:nodes.map(n=>parents.has(n.node_id)?{...n,parent_id:parents.get(n.node_id)}:n)});setCollapsed(new Set());
  }
  function remove(){if(!current||nodes.some(n=>n.parent_id===current.node_id))return;if(!window.confirm('Remove this meter from the hierarchy only? Historical readings will remain.'))return;edit({...draft,nodes:nodes.filter(n=>n.node_id!==selected)});setSelected(current.parent_id);}
  async function save(){setBusy(true);setError('');setNotice('');try{
    const payload={hierarchy_name:draft.hierarchy_name.trim(),nodes:nodes.map(({node_id,parent_id,device_id,node_name,display_order})=>({node_id,parent_id,device_id,node_name:node_name.trim(),display_order}))};
    const result=draft.hierarchy_id?await hierarchyApi.update(draft.hierarchy_id,{...payload,expected_revision:draft.revision}):await hierarchyApi.create(payload);
    setDraft(result);setDirty(false);setNotice(`Saved revision ${result.revision}`);
    setList(old=>[...old.filter(h=>h.hierarchy_id!==result.hierarchy_id),{hierarchy_id:result.hierarchy_id,hierarchy_name:result.hierarchy_name,revision:result.revision}]);
  }catch(e){setError(errorText(e));}finally{setBusy(false);}}
  return <div className="page mh-page"><div className="page-heading"><div><h1>Meter Hierarchy</h1><p>Configure the electrical distribution tree</p></div></div>
    {error&&<p role="alert" className="mh-error">{error}</p>}{notice&&<p role="status">{notice}</p>}
    <fieldset disabled={busy||!ready} className="mh-fieldset">
    <div className="mh-toolbar"><select aria-label="Distribution" value={draft.hierarchy_id||''} onChange={e=>load(e.target.value)}><option value="">New hierarchy</option>{list.map(h=><option key={h.hierarchy_id} value={h.hierarchy_id}>{h.hierarchy_name}</option>)}</select><button onClick={()=>load('')}>New</button><button onClick={()=>load(draft.hierarchy_id)}>Reload</button><button className="primary-button" disabled={!dirty||!nodes.length||!draft.hierarchy_name.trim()||nodes.some(n=>!n.node_name.trim())} onClick={save}>Save configuration</button><span>{dirty?'Unsaved changes':draft.revision?`Revision ${draft.revision}`:''}</span></div>
    <label>Hierarchy name<input maxLength={150} value={draft.hierarchy_name} onChange={e=>edit({...draft,hierarchy_name:e.target.value})}/></label>
    <div className="mh-grid"><section className="mh-panel"><h2>Distribution tree · {nodes.length}</h2><p>Drag a submeter onto its new parent, or use the parent selector.</p>
    <div className="mh-tree">{flat.map(({n,depth})=><div key={n.node_id} className={`mh-node ${selected===n.node_id?'selected':''}`} style={{paddingLeft:Math.min(depth,12)*16}} draggable={!busy&&n.parent_id!==null} onDragStart={e=>e.dataTransfer.setData('text/plain',n.node_id)} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();move(e.dataTransfer.getData('text/plain'),n.node_id);}}><button aria-label="Toggle branch" onClick={()=>setCollapsed(old=>{const s=new Set(old);s.has(n.node_id)?s.delete(n.node_id):s.add(n.node_id);return s;})}>{nodes.some(x=>x.parent_id===n.node_id)?collapsed.has(n.node_id)?'▸':'▾':'·'}</button><button className="mh-name" onClick={()=>setSelected(n.node_id)}>{n.node_name} {n.parent_id===null?' · MAIN':''}</button></div>)}</div>
    <label>{nodes.length?'Add child to selected meter':'Choose main meter'}<select value={addId} onChange={e=>setAddId(e.target.value)}><option value="">Select registered meter</option>{available.map(d=><option key={d.device_id} value={d.device_id}>{deviceLabel(d)}</option>)}</select></label><button disabled={!available.some(d=>d.device_id===addId)||(!current&&nodes.length>0)||nodes.length>=2000} onClick={add}>Add meter</button></section>
    <section className="mh-panel"><h2>Meter properties</h2>{current?<><label>Display name<input maxLength={150} value={current.node_name} onChange={e=>patch(selected,{node_name:e.target.value})}/></label><label>Assigned physical meter<select value={current.device_id} onChange={e=>patch(selected,{device_id:e.target.value})}>{!devices.some(d=>d.device_id===current.device_id)&&<option value={current.device_id}>Unavailable meter — replace assignment</option>}{devices.filter(d=>d.device_id===current.device_id||!used.has(d.device_id)).map(d=><option key={d.device_id} value={d.device_id}>{deviceLabel(d)}</option>)}</select></label><label>Parent meter<select disabled={current.parent_id===null} value={current.parent_id||''} onChange={e=>move(selected,e.target.value)}>{current.parent_id===null?<option value="">Main meter</option>:nodes.filter(n=>!descendants(nodes,selected).has(n.node_id)).map(n=><option key={n.node_id} value={n.node_id}>{n.node_name}</option>)}</select></label><button disabled={current.parent_id===null} onClick={reroot}>Set as main meter</button><button disabled={nodes.some(n=>n.parent_id===selected)} onClick={remove}>Remove leaf meter</button><p>Changing assignments does not change physical wiring. Review the topology before saving.</p></>:<p>Select or add a meter.</p>}</section></div></fieldset></div>;
}
