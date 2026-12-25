'use client'
import {useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
let questions:string[],fields:string[],languages:Record<string,string[]>,settings:any
async function boot(){
 const root=document.getElementById('root')!
 try{
 settings=await api('config')
 ;({questions,fields,languages}=settings.survey)
 createRoot(root).render(<Home/>)
 }catch{root.textContent='Cannot reach the survey server. Refresh to retry.'}
}
boot()

import {AudioLines, Mic, Check, LockKeyhole, Download, Square, CircleCheck, Globe2, NotebookText, ShieldCheck, KeyRound} from 'lucide-react'
const fresh=()=>({background:{} as Record<string,number>,language:'en',profile:fields.map(()=>''),adult:false,consent:false,cloud:false,answers:questions.map(()=>({follow:{} as Record<string,any>,text:'',english:'',source:'typed',state:'draft',translation:'pending'}))})
async function api(a:string,key='',body?:any){
 const r=await fetch('/api?a='+a,{method:'POST',headers:{'X-Student':'1','X-Recovery':key,'Content-Type':body instanceof Blob?body.type:'application/json'},body:body instanceof Blob?body:JSON.stringify(body||{})})
 const j:any=await r.json();if(!r.ok)throw Error(j.error||'Please retry.');return j
}
function Scene(){return <svg className="scene" viewBox="0 0 550 245" aria-hidden="true">
<circle cx="328" cy="112" r="92" fill="#edbb68"/>
<path fill="#c1d6bd" d="M0 232Q91 95 177 134T340 123T550 73V245H0"/>
<path fill="#89b49c" d="M0 218Q100 112 221 167T431 146T550 104V245H0"/>
<path fill="#4b917d" d="M0 244Q132 149 277 199T550 140V245H0"/>
<path fill="#18675b" d="M130 245Q267 192 362 201T550 171V245"/>
<path fill="#104a43" d="M277 245Q384 205 462 216T550 192V245"/>
{Array.from({length:45},(_,i)=>{let y=3+Math.abs(Math.cos(i*.68))*Math.sin(Math.PI*i/44)**2*46;return <path key={i} d={'M'+(152+i*8)+' '+(103-y)+'v'+2*y} stroke="#153f3c" strokeWidth="4" strokeLinecap="round"/>})}
<path d="M94 72q10 -2 16 6q2 -9 13 -11M132 43q9 0 13 6q4 -8 12 -8M467 47q10 0 15 7q3 -9 14 -10" fill="none" stroke="#22534b" strokeWidth="2.5" strokeLinecap="round"/></svg>}
function offset(k:string){return ['MOVE','TEMPER'].includes(k)?-1:['WHEN','LONG','INTS','COPING'].includes(k)?1:0}
function Summary({lang,values}:any){
 return <details><summary>Follow-up answers</summary>{Object.entries(values).map(([k,v])=>{
 const labels=settings.survey.follow[lang][k]
 return <p key={k} lang={lang}>{labels[0]} <b>{(Array.isArray(v)?v:[v]).map(n=>labels[1+n-offset(k)]).join(' · ')}</b></p>})}</details>
}
function Follow({lang,values,locked,change}:any){
 const cfg=settings.survey
 return <section className="study"><h3>About this situation · {Object.keys(values).length}/17</h3>
 <p>Choose one answer per question. For reactions, tick all that apply. You can skip the entire situation below.</p>
 {cfg.keys.map((k:string,index:number)=>{
 const words=cfg.follow[lang][k],en=cfg.follow.en[k],multi=k==='reactions',v=values[k]
 function set(n:number){
   const f={...values}
   if(!multi)f[k]=n
   else{
     const current=v||[]
     const next=current.includes(n)?current.filter((x:number)=>x!==n):n===16?[16]:[...current.filter((x:number)=>x!==16),n]
     if(next.length)f[k]=next
     else delete f[k]
   }
   change(f)
 }
 return <div key={k}>{[0,3,7].includes(index)&&<h4>{index===0?'Timing and intensity':index===3?'Body and behaviour':'How you saw the situation'}</h4>}
 <fieldset disabled={locked}><legend>{index+1}. <span lang={lang}>{words[0]}</span>{lang!=='en'&&<small>{en[0]}</small>}</legend>
 <div className="picks">{words.slice(1).map((w:string,j:number)=>{
 const n=j+offset(k)
 return <label key={j}><input type={multi?'checkbox':'radio'} name={k} value={n} checked={multi?!!v?.includes(n):v===n} onChange={()=>set(n)}/><span lang={lang}>{w}{lang!=='en'&&<small lang="en">{en[j+1]}</small>}</span></label>})}</div>
 </fieldset></div>
 })}</section>
}
export default function Home(){
 const [password,pwd]=useState(''),[invite,setInvite]=useState(''),[filter,setFilter]=useState(''),[usage,U]=useState<any>({})
 const [page,P]=useState('welcome'),[d,D]=useState(fresh),[i,I]=useState(0),[msg,M]=useState(''),[busy,B]=useState(false),[cloud,C]=useState(false),[code,K]=useState(''),[saved,S]=useState(''),[rows,R]=useState<any[]>([]),[drafts,F]=useState(0),[rec,T]=useState(''),[receipt,H]=useState(''),[choice,J]=useState('browser')
 const key=useRef(''),v=useRef(0),chain=useRef(Promise.resolve()),timer=useRef<any>(null),mic=useRef<any>(null),worker=useRef<any>(null),rev=useRef(0)
 const [customReligion,setCustomReligion]=useState(false)
 const [scope,setScope]=useState('')
 const [isDraft,showDrafts]=useState(false),[totals,setTotals]=useState(0),[notice,setNotice]=useState('')
 const selected=scope?rows.filter(row=>row.language===scope):rows
 const scopeName=scope?languages[scope][0]:'All languages'
 const [countries,setCountries]=useState<string[]>([]),[regions,setRegions]=useState<string[]>([]),[cities,setCities]=useState<string[]>([])
 const [customCity,setCustomCity]=useState(false),[retry,reload]=useState(0),[geo,setGeo]=useState('')
 const country=d.profile[7],region=d.profile[8]
 useEffect(()=>{
   if(page!=='profile')return
   const ctrl=new AbortController()
   async function load(){
     setGeo('Loading locations…')
     try{
       const options=await fetch('/locations?'+new URLSearchParams({country,state:region}),{signal:ctrl.signal})
       if(!options.ok)throw Error()
       const values=await options.json()
       if(ctrl.signal.aborted)return
       if(!country)setCountries(values)
       else if(!region)setRegions(values)
       else setCities(values)
       setGeo('')
     }catch{if(!ctrl.signal.aborted)setGeo('Could not load locations.')}
   }
   load()
   return ()=>ctrl.abort()
 },[page,country,region,retry])
 function updateProfile(j:number,value:string){
   const profile=[...d.profile]
   if(j===5){setCustomReligion(value==='__other');if(value==='__other')value=''}
   if(j===7){profile[8]='';setRegions([])}
   if(j===7||j===8){profile[9]='';setCities([]);setCustomCity(false)}
   if(j===9&&value==='__other'){setCustomCity(true);value=''}
   else if(j===9)setCustomCity(false)
   profile[j]=value
   D({...d,profile})
 }
 const a=d.answers[i],lang=d.language,name=languages[lang][0]
 function go(p:string){P(p);M('');window.scrollTo(0,0)}
 async function run(f:()=>Promise<any>){B(true);M('');try{await f()}catch(e:any){M(e.message||'Please try again.')}finally{B(false)}}
 useEffect(()=>{C(settings.cloud);try{
 const legacy=localStorage.getItem('sv-draft')
 if(legacy&&!sessionStorage.getItem('sv-draft'))sessionStorage.setItem('sv-draft',legacy)
 localStorage.removeItem('sv-draft')
 K(sessionStorage.getItem('sv-draft')||'')
 }catch{}if(location.search.includes('research'))go('login')},[])
 function remember(c:string){K(c);try{if(c)sessionStorage.setItem('sv-draft',c);else sessionStorage.removeItem('sv-draft')}catch{}}
 useEffect(()=>{
 if(page==='welcome'||page==='profile'||page==='login')return
 let lock:ReturnType<typeof setTimeout>
 const expire=()=>{remember('');if(page==='admin')logout();else location.replace('/')}
 const reset=()=>{clearTimeout(lock);lock=setTimeout(expire, (page==='admin'?10:30)*60000)}
 const back=(event:PageTransitionEvent)=>{if(event.persisted)expire()}
 window.addEventListener('pageshow',back)
 const events=['pointerdown','keydown','scroll']
 events.forEach(e=>window.addEventListener(e,reset));reset()
 return ()=>{clearTimeout(lock);events.forEach(e=>window.removeEventListener(e,reset));window.removeEventListener('pageshow',back)}
 },[page])
 function save(data=d,done=false){
 clearTimeout(timer.current);const r=++rev.current;S('Saving…')
 const task=chain.current.then(async()=>{const j=await api('save',key.current,{data:Object.fromEntries(Object.keys(fresh()).map(k=>[k,(data as any)[k]])),v:v.current,done,customCity,draftNotice:true,invite:v.current?'':invite.trim()});v.current=j.v;H(j.id);if(r===rev.current)S('Saved')})
 chain.current=task.catch(()=>{S('Unsaved · retry')});return task
 }
 function edit(p:any){
 const data={...d,answers:d.answers.map((x,j)=>j===i?{...x,...p}:x)}
 D(data);clearTimeout(timer.current);rev.current++;S('Saving…');timer.current=setTimeout(()=>save(data).catch(()=>{}),850);return data
 }
 function change(text:string,source='typed'){edit({text:text.slice(0,2500),state:'draft',english:'',translation:'pending',source})}
 function start(){run(async()=>{key.current=crypto.randomUUID().replaceAll('-','')+crypto.randomUUID().replaceAll('-','');v.current=0;J(d.cloud?'groq':settings.local?'server':'browser');await save();remember(key.current);I(0);go('survey')})}
 function restore(){run(async()=>{const k=code.trim();const j=await api('load',k);key.current=k;v.current=j.v;H(j.id);questions=j.data.questions;D(j.data);J(j.data.cloud&&settings.cloud?'groq':settings.local?'server':'browser');S('Saved');remember(j.done?'':k);const idx=j.data.answers.findIndex((x:any)=>x.state==='draft');I(Math.max(idx,0));go(j.done?'done':idx<0?'review':'survey')})}
 function remove(){if(confirm('Delete this survey and all saved text from the site?'))run(async()=>{clearTimeout(timer.current);await chain.current;await api('remove',key.current);remember('');location.assign('/?removed')})}
 function move(n:number){window.scrollTo(0,0);I(Math.min(n,questions.length-1));go(n>=questions.length?'review':'survey')}
 async function confirmAnswer(){
 let patch:any={state:'confirmed'}
 if(lang!=='en'&&!a.english.trim()){
 try{
 const translator=await (window as any).Translator.create({sourceLanguage:lang,targetLanguage:'en'})
 const t=await translator.translate(a.text);translator.destroy?.()
 if(t?.trim())patch={...patch,english:t.slice(0,4000),translation:'device'}
 }catch{}
 if(!patch.english&&d.cloud){
 try{const j=await api('translate',key.current,{text:a.text});if(j.text?.trim())patch={...patch,english:j.text.slice(0,4000),translation:'groq'}}catch{}
 }
 }
 await save(edit(patch));move(i+1)
 }
 async function translate(){
 if(!a.text.trim()||lang==='en')return
 await run(async()=>{
 try{const translator=await (window as any).Translator.create({sourceLanguage:lang,targetLanguage:'en'});const text=await translator.translate(a.text);translator.destroy?.();if(text){edit({english:text.slice(0,4000),translation:'device'});return}}catch{}
 if(d.cloud){const j=await api('translate',key.current,{text:a.text});if(j.text){edit({english:j.text.slice(0,4000),translation:'groq'});return}}
 M('Automatic translation is unavailable here. Enter English yourself or leave it for researcher review.')
 })
 }
 function received(r:any){
 const text=(a.text+' '+r.text).trim().slice(0,2500)
 if(!a.text.trim() && r.english?.trim() && lang!=='en'){
   edit({text,state:'draft',english:r.english.slice(0,4000),translation:'whisper',source:r.source})
 }else change(text,r.source)
 }
 function record(){
 if(mic.current){mic.current.stop();return}
 M('')
 if(choice==='browser'){
 const W=window as any, Speech=W.SpeechRecognition||W.webkitSpeechRecognition
 if(!Speech){M('Dictation is unavailable in this browser. Select Device Whisper or type.');return}
 const s=new Speech();s.lang=lang+'-IN';s.continuous=false;s.interimResults=false
 let result=false
 s.onresult=(e:any)=>{result=true;change((a.text+' '+e.results[0][0].transcript).trim(),'browser')}
 s.onend=()=>{mic.current=null;T('');if(!result)M('No speech detected. Check microphone permission or try Device Whisper.')}
 s.onerror=()=>M('Check microphone access or try Device Whisper.')
 try{s.start();mic.current=s;T('Listening…')}catch{M('Microphone unavailable.')}return
 }
 run(async()=>{
 const stream=await navigator.mediaDevices.getUserMedia({audio:true})
 let recorder:MediaRecorder
 try{recorder=new MediaRecorder(stream)}catch(e){stream.getTracks().forEach(t=>t.stop());throw e}
 const chunks:Blob[]=[]
 recorder.ondataavailable=e=>chunks.push(e.data)
 const timeout=setTimeout(()=>{if(recorder.state==='recording')recorder.stop()},90000)
 recorder.onstop=()=>{clearTimeout(timeout);stream.getTracks().forEach(t=>t.stop());T('');mic.current=null
 run(async()=>{
 const blob=new Blob(chunks,{type:recorder.mimeType})
 if(choice==='groq'||choice==='server'){try{const r=await api(choice==='server'?'local':'speech',key.current,blob);if(r.text){received(r);return}}catch{}}
 M('Processing on this device. The first model download can take a few minutes.')
 const context=new OfflineAudioContext(1,16000,16000)
 const buf=await context.decodeAudioData(await blob.arrayBuffer());
 const audio=buf.getChannelData(0)
 const text=await new Promise<any>((resolve,reject)=>{
 const w=worker.current??=new Worker('/local-asr.js',{type:'module'})
 const fail=()=>{w.terminate();worker.current=null;reject(Error('Local model unavailable. Try dictation or type your answer.'))}
 const id=setTimeout(fail,300000)
 w.onmessage=(e:any)=>{clearTimeout(id);if(e.data.text?.trim())resolve(e.data);else fail()}
 w.onerror=()=>{clearTimeout(id);fail()}
 w.postMessage({lang,audio})
 })
 M('');received({...text,source:'whisper'})
 })}
 try{recorder.start()}catch(e){clearTimeout(timeout);stream.getTracks().forEach(t=>t.stop());throw e}
 mic.current=recorder;T('Recording · 90 second limit')
 })
 }
 async function logout(){R([]);go('login');try{await api('logout')}finally{location.replace('/')}}
 async function download(type:'excel'|'csv',study=false){
 if(!confirm('Download private responses for '+scopeName+'? Save only on a trusted device.'))return
 const response=await fetch('/api?a='+type,{method:'POST',headers:{'X-Student':'1','Content-Type':'application/json'},body:JSON.stringify({language:scope,study})})
 if(!response.ok)throw Error('Download failed. Sign in again and retry.')
 const link=document.createElement('a')
 link.href=URL.createObjectURL(await response.blob())
 link.download=(study?'ISEAR-':'student-voice-')+(scope?scopeName:'All')+(type==='csv'?'.csv':'.xlsx')
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),3000)
 }
 async function loadRecords(draft:boolean){
   let all:any[]=[],j
   do{
     j=await api((draft?'drafts':'admin')+'&after='+(all.at(-1)?.id||''))
     all.push(...j.rows)
   }while(j.rows.length===25)
   R(all);F(draft?all.length:j.drafts);if(!draft)setTotals(all.length);U(j.usage)
 }
 function admin(draft=false){
   go('admin');setNotice('');R([]);showDrafts(draft)
   if(draft!==isDraft){setScope('');setFilter('')}
   return run(()=>loadRecords(draft))
 }
 function erase(r:any){
   const kind=isDraft?'draft':'submission'
   const label=[r.profile[0],r.profile[1],languages[r.language][0],new Date(r.time).toLocaleString(),r.id].filter(Boolean).join(' · ')
   if(!window.confirm('Permanently delete this '+kind+'?\n\n'+label+'\n\nThis removes the profile and all saved answers. It cannot be undone. Existing downloads are unaffected.'))return
   setNotice('')
   run(async()=>{
     await api('delete_record','',{id:r.id,version:r.version,time:r.time,kind})
     setNotice('Deleted '+kind+' ending in '+r.id.slice(-6)+'.')
     await loadRecords(isDraft)
   })
 }
 const study=questions.length===7, config=settings.survey
 const follow=a?.follow||{}
 const studyRows=selected.filter(r=>r.consentVersion==='isear-1').flatMap(r=>r.answers).filter(a=>a.state==='confirmed').length
 const locked=busy||!!rec,remaining=d.answers.filter(x=>x.state==='draft').length
 const privacy=<details><summary>Privacy and withdrawal</summary><p>Use fictional answers in this pilot. Participation is voluntary. Skip any question or withdraw using your private code. Text and required profile details are saved on the survey server during the survey and kept until deleted. The researcher can view and delete your saved profile and answers, including unfinished drafts. Only submitted surveys appear in downloads. Exported copies require separate removal by the researcher.</p><p>The app encrypts survey text in the database and does not store recordings. Dictation may send speech to your browser provider. Device Whisper downloads a model and processes sound on your device. Server Whisper sends audio to the survey server for temporary processing. If you enable Groq, it may process audio and text externally. This survey is not monitored for emergencies.</p></details>
 return <><header><a className="brand" href="/"><span><AudioLines/></span>Student Voice</a><span className="badge">Pilot survey</span></header>
 <main className={page==='welcome'?'home':''}>
 {page==='welcome'?<>
 <section className="hero"><div><h1>In your own words</h1><p>Describe one situation for each emotion. Read the prompts in English and choose your language for answers and follow-ups.</p></div><Scene/></section>
 <section className="card pick"><div className="stats"><span><NotebookText/>7 emotions + follow-ups</span><span><Globe2/>8 languages</span><span><ShieldCheck/>No audio stored by this app</span></div>
 <h2>Choose your answer language</h2>
 <div className="langs">{Object.entries(languages).map(([k,[n,l]])=><button key={k} className={lang===k?'chosen':''} aria-pressed={lang===k} onClick={()=>D({...d,language:k})}><b lang={k}>{l}</b><small>{k==='en'?'India':n}</small><span>{lang===k&&<Check size={14}/>}</span></button>)}</div>
 <div className="actions"><span>Practice only · Use fictional answers</span><button className="primary" onClick={()=>go('profile')}>Continue in {name}</button></div></section>
 <button className="link" onClick={()=>go('recover')}><KeyRound size={17}/> Resume or withdraw a survey</button></>:
 <section className="card">
 {page==='profile'&&<form onSubmit={e=>{e.preventDefault();start()}}><h2>Before you start</h2>
 <p>Answer in {name}. All student details are required. Use fictional details for this pilot. The researcher can identify you and export your details, including religion, with your answers.</p>
 <div className="fields">{fields.map((f,j)=>{
 const choices=j===3?Array.from({length:12},(_,k)=>String(k+1)):j===4?['Female','Male','Non-binary','Another gender']:j===5?settings.survey.religions:j===7?countries:j===8?regions:j===9?cities:null
 const hint=j===8&&!country?'Choose country first':j===9&&!region?'Choose state first':'Select '+f.toLowerCase()
 return <label key={f}>{f}{choices?<select required disabled={busy||(j===8&&!country)||(j===9&&!region)} value={(j===5&&customReligion)||(j===9&&customCity)?'__other':d.profile[j]} onChange={e=>updateProfile(j,e.target.value)}>
 <option value="">{hint}</option>{choices.map(v=><option key={v} value={v}>{v}</option>)}{j===5&&<option value="__other">Other — enter religion</option>}{j===9&&region&&<option value="__other">City not listed</option>}</select>:
 <input required disabled={busy} autoComplete="off" type={j===6?'number':'text'} min={j===6?18:undefined} max={j===6?120:undefined} maxLength={80} value={d.profile[j]} onChange={e=>updateProfile(j,e.target.value)} />}
 </label>})}
 {customReligion&&<label>Enter your religion or belief<input autoComplete="off" required maxLength={80} value={d.profile[5]} onChange={e=>D({...d,profile:d.profile.map((v,n)=>n===5?e.target.value:v)})}/></label>}
 {customCity&&<label>Enter city or town<input required maxLength={80} value={d.profile[9]} onChange={e=>D({...d,profile:[...d.profile.slice(0,9),e.target.value]})}/></label>}
 </div>
 {geo&&<p role="status">{geo} {geo.startsWith('Could')&&<button type="button" onClick={()=>reload(retry+1)}>Retry</button>}</p>}
 <p>We save your text as you go. Copy your private code to resume later. This tab forgets it after submission or 30 minutes of inactivity. Use a private window on shared devices and close it when finished. Use only fictional information during testing.</p>
 <h3>Study background</h3>
 <div className="fields">{Object.keys(config.background).map(k=><label key={k}>{config.background[k][0]}
 <select required value={d.background?.[k]??''} onChange={e=>D({...d,background:{...d.background,[k]:Number(e.target.value)}})}>
 <option value="" disabled>Select an option</option>{config.background[k].slice(1).map((val:string,j:number)=><option key={j} value={j+1}>{val}</option>)}<option value="0">Unknown / prefer not to say</option></select></label>)}</div>
 {settings.invite&&<label>Class access code (required)<input required autoComplete="off" value={invite} onChange={e=>setInvite(e.target.value)} type="password" maxLength={128}/></label>}
 {privacy}
 <label className="check"><input type="checkbox" checked={d.adult} onChange={e=>D({...d,adult:e.target.checked})}/>I am at least 18 years old.</label>
 <label className="check"><input type="checkbox" checked={d.consent} onChange={e=>D({...d,consent:e.target.checked})}/>I agree that the researcher can view my saved profile and answers, even if I leave the survey unfinished. I understand that browser dictation may process speech externally.</label>
 {cloud&&<label className="check"><input type="checkbox" checked={d.cloud} onChange={e=>D({...d,cloud:e.target.checked})}/>Allow Groq cloud transcription and translation (optional)</label>}
 <div className="actions"><button type="button" disabled={busy} onClick={()=>go('welcome')}>Back</button><button type="submit" className="primary" disabled={busy||!!geo||!d.adult||!d.consent||d.profile.some(v=>!v.trim())||(settings.invite&&!invite.trim())}>Start survey</button></div></form>}
 {page==='recover'&&<><h2>Resume or withdraw</h2><p>Use the code from this tab or paste your private recovery code.</p><input type="password" autoComplete="off" maxLength={64} aria-label="Recovery code" value={code} onChange={e=>K(e.target.value)}/><button disabled={busy||!code} className="primary" onClick={restore}>Open my survey</button></>}
 {page==='survey'&&<>
 <div className="split"><strong>Question {i+1} of {questions.length}</strong><span>{saved}</span></div><progress max={questions.length} value={questions.length-remaining}/><h2>{questions[i]}</h2>
 <p>Answer in {name}. Speak or type, then check your words.</p>
 <div className="record"><select disabled={locked} aria-label="Voice method" value={choice} onChange={e=>J(e.target.value)}><option value="browser">Browser dictation</option><option value="local">Device Whisper</option>{settings.local&&<option value="server">Server Whisper</option>}{d.cloud&&<option value="groq">Groq + Whisper backup</option>}</select>
 <button disabled={busy} className="primary" onClick={record}>{rec?<Square size={17}/>:<Mic size={18}/>}{rec?'Stop':'Speak'}</button></div>
 <small>{rec|| (choice==='browser'?'Your browser may send audio to its speech service.':'Whisper may download a large model. Use Wi-Fi.')}</small>
 <label>Original answer · {name}<textarea lang={lang} disabled={locked} maxLength={2500} rows={4} placeholder="Your answer will appear here" value={a.text} onChange={e=>change(e.target.value,a.source)}/></label>
 {lang!=='en'&&<><div className="split"><strong>English translation</strong><button disabled={locked||!a.text.trim()} onClick={translate}>Translate</button></div>
 <textarea aria-label="English translation" disabled={locked} maxLength={4000} rows={2} placeholder="Auto-translate on confirmation where supported, or enter English" value={a.english} onChange={e=>edit({english:e.target.value,translation:e.target.value.trim()?'manual':'pending',state:'draft'})}/></>}
 {study&&<Follow key={i} lang={lang} values={follow} locked={locked} change={(f:any)=>edit({follow:f,state:'draft'})}/>}
 <div className="actions"><button disabled={locked||!i} onClick={()=>run(async()=>{await save();move(i-1)})}>Back</button><button disabled={locked} onClick={()=>{if((!a.text&&!Object.keys(follow).length)||confirm('Clear the situation and its follow-ups, then skip?'))run(async()=>{await save(edit({state:'skipped',follow:{},text:'',english:'',translation:'pending'}));move(i+1)})}}>Skip</button><button className="primary" disabled={locked||!a.text.trim()||(study&&Object.keys(follow).length!==config.keys.length)} onClick={()=>run(confirmAnswer)}>Confirm & {i===questions.length-1?'review':'continue'}</button></div></>}
 {page==='review'&&<><h2>Review your answers</h2><p>{questions.length-remaining} of {questions.length} reviewed. Check the text before submitting. Edit any missing or inaccurate translation.</p>{d.answers.map((x,j)=><article key={j}><b>{j+1}. {questions[j]}</b><p>{x.state==='skipped'?'Skipped':x.text||'Needs review'}</p>{lang!=='en'&&x.text&&<p>English · {x.english||'Pending review'}</p>}{study&&x.state==='confirmed'&&<Summary lang={lang} values={x.follow}/>}<button disabled={busy} onClick={()=>move(j)}>Edit</button></article>)}<button className="primary" disabled={busy||remaining>0} onClick={()=>run(async()=>{await save(d,true);remember('');go('done')})}>Submit survey</button></>}
 {page==='done'&&<><CircleCheck size={48}/><h2>Thank you for sharing.</h2><p>Your responses are saved. Open Private recovery code and save it if you want to withdraw later.</p><small>Submission {receipt}</small></>}
 {['survey','review','done'].includes(page)&&<><details key={page}><summary>Private recovery code</summary><code>{key.current}</code><p>Anyone with this code can access your responses. Keep it private.</p></details><button className="link" disabled={locked} onClick={()=>run(async()=>{if(page!=='done')await save();remember('');location.replace('/')})}>{page==='done'?'Finish and clear this tab':'Save and exit · Keep your code first'}</button><button className="link" disabled={locked} onClick={remove}>Withdraw and delete</button></>}
 {page==='login'&&<form onSubmit={e=>{e.preventDefault();run(async()=>{await api('login','',{password});pwd('');await admin()})}}><h2>Researcher sign-in</h2><label>Researcher password<input type="password" required autoComplete="current-password" value={password} onChange={e=>pwd(e.target.value)}/></label><button disabled={busy} className="primary">Sign in</button></form>}
 {page==='admin'&&<><h2>Researcher dashboard</h2><div className="split"><button onClick={logout}>Sign out</button><button disabled={busy} onClick={()=>admin(isDraft)}>Refresh</button></div><small>Automatic sign-out after 10 minutes of inactivity</small>
 {notice&&<p role="status">{notice}</p>}
 <div className="breakdown"><button disabled={busy} aria-pressed={!isDraft} onClick={()=>admin(false)}>Submissions · {totals}</button><button disabled={busy} aria-pressed={isDraft} onClick={()=>admin(true)}>Drafts · {drafts}</button></div>
 {!busy&&!msg&&<>
 {isDraft?<><h3>Saved drafts</h3><p>Students may still be working. Refresh before deleting. Drafts are excluded from downloads.</p></>:<>
 <p>{rows.flatMap(r=>r.answers).filter(x=>x.text&&!x.english).length} translations pending</p><p>Cloud requests today (UTC) · Speech {usage.speech?.[0]||0} · Translation {usage.translate?.[0]||0}</p>
 <h3>Download responses</h3><small>Choose a language to filter both the list and the download.</small></>}
 <div className="breakdown">{[['','All languages'],...Object.entries(languages).map(([k,[n]])=>[k,n])].map(([k,n])=><button key={k} aria-pressed={scope===k} onClick={()=>{setScope(k);setFilter('')}}>{n} · {k?rows.filter(r=>r.language===k).length:rows.length}</button>)}</div>
 {isDraft?<strong>{scopeName} · {selected.length} drafts</strong>:<>
 <strong>{scopeName} · {selected.length} submissions · {selected.reduce((sum,r)=>sum+r.answers.length,0)} question rows including skips</strong>
 <div className="actions"><button className="primary" disabled={!selected.length} onClick={()=>run(()=>download('excel'))}>Download Excel</button><button className="primary" disabled={!selected.length} onClick={()=>run(()=>download('csv'))}><Download size={18}/>Download CSV</button></div>
 <section className="study"><h3>ISEAR dataset · {studyRows} {studyRows===1?'row':'rows'}</h3><p>42 columns · Original language in SIT. Includes only confirmed situations from submitted seven-emotion surveys. For translations and older records, use the full downloads above.</p>
 <div className="actions"><button disabled={!studyRows} onClick={()=>run(()=>download('csv',true))}>ISEAR CSV</button><button disabled={!studyRows} onClick={()=>run(()=>download('excel',true))}>ISEAR Excel</button></div></section>
 <small>Text search only narrows the list below.</small></>}
 <label>Search by ID, name, enrollment number, course or language<input type="search" value={filter} onChange={e=>setFilter(e.target.value)}/></label>
 {!selected.length&&<p>No {isDraft?"drafts":"submissions"} in this view.</p>}
 {selected.filter(r=>[r.id,languages[r.language][0],...r.profile].join(' ').toLowerCase().includes(filter.toLowerCase())).map(r=><details key={r.id}><summary>{r.profile[0]||"ID "+r.id.slice(-6)} · {r.profile[1]} · {languages[r.language][0]} · {new Date(r.time).toLocaleString()}{isDraft?' · '+r.progress+'/'+(r.total||r.answers.length)+' reviewed':''}</summary><code>{r.id}</code>
 {r.restricted&&<p>Older draft. The original privacy notice keeps the profile and answers private.</p>}
 <div><button className="erase" onClick={()=>erase(r)}>Delete {isDraft?'draft':'submission'}</button></div><p>{[...r.profile.map((v:string,i:number)=>v&&fields[i]+': '+v),r.legacyAgeGroup&&'Age group: '+r.legacyAgeGroup].filter(Boolean).join(' · ')}</p>{r.answers.map((x:any,j:number)=><article key={j}><b>{j+1}. {r.questions[j]}</b>{isDraft&&<small> · {x.state}</small>}<p>{x.text||(x.state==='skipped'?'Skipped':'Not answered')}</p>{r.language!=='en'&&x.text&&<p>English · {x.english||'Pending'}</p>}{x.follow&&Object.keys(x.follow).length>0&&<Summary lang='en' values={x.follow}/>}</article>)}</details>)}</>}</>}
 {busy&&<p role="status">Working…</p>}{msg&&<p role="alert">{msg}</p>}</section>}
 </main><footer><span>Student wellbeing pilot</span><a href="/?research"><LockKeyhole size={15}/>Researcher sign-in</a></footer></>
}
