import {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Activity, Radio, MessageCircle, Trophy, Zap, ArrowUpRight, Send, LogIn, ChevronRight, Mic, Volume2, Bell, BellOff} from 'lucide-react';
import './style.css';
import {Insights} from './insights';
import {mergeChat, nextPredictionOver, sequenceDisposition} from './match-utils';

const API = (import.meta.env.VITE_API_URL || (import.meta.env.PROD ? window.location.origin : 'http://localhost:8000')).replace(/\/$/,'');
const MATCH = '/api/matches/demo';
const request = async (path:string, body?:object, token?:string) => {
  const res = await fetch(API+path, {method:body?'POST':'GET',headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},...(body?{body:JSON.stringify(body)}:{})});
  const result = await res.json().catch(()=>({detail:'The match service is temporarily unavailable. Please retry.'}));
  if(!res.ok) throw new Error(typeof result.detail==='string'?result.detail:'Request could not be completed');
  return result;
};
type Ball = {seq:number;type:string;outcome:string;over:number;runs:number;bowler:string;batter:string;scoreboard:any;commentary?:string;ai_generated?:boolean;timestamp:string};
type InningsSummary = {cycle:number;innings:number;team:string;lines:string[];ai_generated:boolean};
type Message = {id:number;name:string;text:string;timestamp:string};
const CACHE_KEY='krikbuzz-score-v1:'+API;
function readScore(){
  try{
    const value=JSON.parse(localStorage.getItem(CACHE_KEY)||'null');
    if(value&&Number.isSafeInteger(value.seq)&&Array.isArray(value.balls)&&value.board)return value;
  }catch{/* Storage unavailable; live connection still works. */}
  return null;
}
type Recognition = {lang:string;interimResults:boolean;onresult:((event:{results:ArrayLike<ArrayLike<{transcript:string}>>})=>void)|null;onerror:((event:{error:string})=>void)|null;onend:(()=>void)|null;start:()=>void;abort:()=>void};
const VoiceRecognition=(window as unknown as {SpeechRecognition?:new()=>Recognition;webkitSpeechRecognition?:new()=>Recognition}).SpeechRecognition
  ||(window as unknown as {webkitSpeechRecognition?:new()=>Recognition}).webkitSpeechRecognition;
function App(){
  const [saved]=useState(readScore);
  const [balls,setBalls]=useState<Ball[]>(saved?.balls||[]), [board,setBoard]=useState<any>(saved?.board||null), [status,setStatus]=useState(navigator.onLine?'Connecting':'Offline'), [tab,setTab]=useState('Live feed');
  const [lastSync,setLastSync]=useState<string>(saved?.timestamp||'');
  const [earlier,setEarlier]=useState(false), [announce,setAnnounce]=useState(false);
  const [answerSource,setAnswerSource]=useState('');
  const [listening,setListening]=useState(false);
  const [moment,setMoment]=useState<{seq:number;text:string;kind:string}|null>(null);
  const recognition=useRef<Recognition|null>(null);
  const [leaders,setLeaders]=useState<any[]>([]), [messages,setMessages]=useState<Message[]>([]);
  const [personal,setPersonal]=useState<any[]>([]);
  const [summaries,setSummaries]=useState<InningsSummary[]>([]);
  const [pushKey,setPushKey]=useState<string|null>(null), [subscribed,setSubscribed]=useState(false);
  const [pushMessage,setPushMessage]=useState('');
  const pushSupported='serviceWorker' in navigator&&'PushManager' in window&&'Notification' in window;
  const [auth,setAuth]=useState<any>(()=>{try{return JSON.parse(sessionStorage.getItem('krikbuzz-auth')||'null')}catch{return null}});
  const [modal,setModal]=useState(false), [signup,setSignup]=useState(false), [email,setEmail]=useState(''),[password,setPassword]=useState(''),[name,setName]=useState('');
  const [question,setQuestion]=useState(''),[answer,setAnswer]=useState(''),[chat,setChat]=useState(''),[error,setError]=useState(''),[pending,setPending]=useState(false),[prediction,setPrediction]=useState('');
  const last=useRef<number>(saved?.seq||0), socket=useRef<WebSocket|null>(null), chatEnd=useRef<HTMLDivElement|null>(null);
  useEffect(()=>{
    let cancelled=false, timer:number|undefined, stale:number|undefined, retry=0;
    const refresh=()=>{request(MATCH+'/summaries').then(r=>setSummaries(r.summaries)).catch(()=>{}); request(MATCH+'/leaderboard').then(r=>setLeaders(r.leaderboard)).catch(()=>{}); request(MATCH+'/chat').then(r=>setMessages(old=>mergeChat<Message>(r.messages,old))).catch(()=>{})};
    const resync=()=>{setStatus('Older ball history expired');request('/api/matches').then(r=>{const match=r.matches.find((item:any)=>item.id==='demo');if(match){last.current=Math.max(0,match.seq-80);setBalls([]);setBoard(null);setLastSync('')}}).catch(()=>{}).finally(()=>{if(!cancelled)timer=window.setTimeout(connect,500)})};
    const connect=()=>{
      if(cancelled)return;
      if(!navigator.onLine){setStatus('Offline');return}
      setStatus('Connecting');
      const ws=new WebSocket(API.replace(/^http/,'ws')+'/ws?matchId=demo&resync=1&since='+last.current);
      socket.current=ws;
      const resetStale=()=>{window.clearTimeout(stale);stale=window.setTimeout(()=>ws.close(),22000)};
      ws.onopen=()=>{retry=0;setStatus('Live');resetStale();refresh()};
      ws.onmessage=e=>{
        resetStale(); const d=JSON.parse(e.data);
        if(d.type==='expired'){window.clearTimeout(stale);socket.current=null;ws.close();resync();return}
        if(d.type==='ball'){
          const disposition=sequenceDisposition(last.current,d.seq);
          if(disposition==='duplicate')return;
          if(disposition==='gap'){ws.close();return}
          if(!d.replay&&(d.outcome==='W'||d.outcome==='4'||d.outcome==='6'))setMoment({seq:d.seq,kind:d.outcome==='W'?'wicket':'boundary',text:d.outcome==='W'?'WICKET!':d.outcome==='4'?'FOUR!':'SIX!'});
          last.current=d.seq;setBoard(d.scoreboard);setLastSync(d.timestamp);setBalls(old=>[d,...old].slice(0,80));
        } else if(d.type==='commentary'){setBalls(old=>old.map(b=>b.seq===d.seq?{...b,commentary:d.text,ai_generated:d.ai_generated}:b))}
        else if(d.type==='leaderboard')setLeaders(d.leaderboard);
        else if(d.type==='summary'){request(MATCH+'/summaries').then(r=>setSummaries(r.summaries)).catch(()=>{})}
        else if(d.type==='chat')setMessages(old=>mergeChat(old,[d]));
      };
      ws.onclose=(event)=>{if(socket.current!==ws)return;window.clearTimeout(stale);if(cancelled)return;
        if(event.code===4009){resync();return}
        setStatus(navigator.onLine?'Reconnecting':'Offline');if(navigator.onLine)timer=window.setTimeout(connect,Math.min(15000,500*2**retry++)+Math.random()*350)};
      ws.onerror=()=>ws.close();
    };
    const offline=()=>{window.clearTimeout(timer);setStatus('Offline');socket.current?.close()};
    const online=()=>{window.clearTimeout(timer);connect()};
    window.addEventListener('offline',offline);
    window.addEventListener('online',online);
    request('/api/matches').then(r=>{
      if(cancelled)return;
      const match=r.matches.find((item:any)=>item.id==='demo');
      if(match&&(last.current>match.seq||match.seq-last.current>80)){last.current=0;setBoard(null);setBalls([]);setLastSync('')}
      if(match&&last.current===0){last.current=Math.max(0,match.seq-80)}
    }).catch(()=>{}).finally(()=>{if(!cancelled&&socket.current===null)connect()});
    return()=>{cancelled=true;window.clearTimeout(timer);window.clearTimeout(stale);socket.current?.close();window.removeEventListener('offline',offline);window.removeEventListener('online',online)};
  },[]);
  useEffect(()=>{
    if(!board||!lastSync||!balls.length)return;
    try{localStorage.setItem(CACHE_KEY,JSON.stringify({seq:balls[0].seq,board,balls,timestamp:lastSync}))}catch{/* Storage quota exceeded. */}
  },[board,balls,lastSync]);
  useEffect(()=>()=>recognition.current?.abort(),[]);
  useEffect(()=>{if(!moment)return;const timer=window.setTimeout(()=>setMoment(null),2400);return()=>window.clearTimeout(timer)},[moment]);
  useEffect(()=>chatEnd.current?.scrollIntoView({block:'nearest'}),[messages]);
  useEffect(()=>{
    if(!modal)return;
    const previous=document.activeElement as HTMLElement|null;
    const keydown=(event:KeyboardEvent)=>{
      if(event.key==='Escape'){setModal(false);return}
      if(event.key!=='Tab')return;
      const focusable=Array.from(document.querySelectorAll<HTMLElement>('.dialog button:not(:disabled),.dialog input:not(:disabled)'));
      const first=focusable[0],lastElement=focusable[focusable.length-1];
      if(event.shiftKey&&document.activeElement===first){event.preventDefault();lastElement?.focus()}
      else if(!event.shiftKey&&document.activeElement===lastElement){event.preventDefault();first?.focus()}
    };
    document.addEventListener('keydown',keydown);
    return()=>{document.removeEventListener('keydown',keydown);previous?.focus()};
  },[modal]);
  const act=async(fn:()=>Promise<void>)=>{setPending(true);setError('');try{await fn()}catch(e:any){setError(e.message)}finally{setPending(false)}};
  const sign=()=>act(async()=>{const r=await request('/api/auth/'+(signup?'signup':'login'),{email,password,...(signup?{name}:{})});sessionStorage.setItem('krikbuzz-auth',JSON.stringify(r));setAuth(r);setModal(false);setSignup(false);setPassword('')});
  const requireAuth=(fn:()=>Promise<void>)=>auth?act(fn):setModal(true);
  const nextOver=nextPredictionOver(board);
  useEffect(()=>{
    if(!auth){setPersonal([]);setPrediction('');return}
    let active=true;
    request(MATCH+'/predictions',undefined,auth.token).then(r=>{
      if(!active)return;
      setPersonal(r.predictions);
      const p=r.predictions.find((p:any)=>p.cycle===board?.cycle&&p.innings===board?.innings&&p.over===nextOver);
      if(p)setPrediction(p.cycle+'-'+p.innings+'-'+p.over+'-'+p.bucket);
    }).catch(()=>{});
    return()=>{active=false};
  },[auth,board?.cycle,board?.innings,nextOver,leaders]);
  const choose=(bucket:string)=>requireAuth(async()=>{const p=await request(MATCH+'/predictions',{innings:board.innings,cycle:board.cycle,over:nextOver,bucket},auth.token);setPrediction(board.cycle+'-'+board.innings+'-'+nextOver+'-'+bucket);setPersonal(old=>[{...p,points:null},...old])});
  const send=()=>requireAuth(async()=>{await request(MATCH+'/chat',{text:chat},auth.token);setChat('')});
  const ask=()=>act(async()=>{const r=await request(MATCH+'/ask',{question});setAnswer(r.answer+' · Ball #'+r.seq);setAnswerSource(r.source==='ai_tool'?'AI-selected match statistic':'Stored match data')});
  const dictate=()=>{
    if(!VoiceRecognition)return;
    if(listening){recognition.current?.abort();setListening(false);return}
    const listener=new VoiceRecognition();
    recognition.current=listener;
    listener.lang='en-IN';listener.interimResults=false;
    listener.onresult=e=>setQuestion(e.results[0][0].transcript);
    listener.onerror=e=>{setError('Voice input unavailable ('+e.error+'). You can type your question.');setListening(false)};
    listener.onend=()=>setListening(false);
    try{listener.start();setListening(true)}catch{setError('Voice input unavailable. Type your question instead.')}
  };
  useEffect(()=>{
    if(!pushSupported)return;
    request('/api/push/config').then(r=>setPushKey(r.public_key)).catch(()=>{});
    navigator.serviceWorker.getRegistration().then(reg=>reg?.pushManager.getSubscription()).then(sub=>setSubscribed(Boolean(sub))).catch(()=>{});
  },[pushSupported]);
  const togglePush=()=>requireAuth(async()=>{
    if(!subscribed&&Notification.permission!=='granted'&&await Notification.requestPermission()!=='granted')throw new Error('Notification permission is required.');
    const registration=await navigator.serviceWorker.getRegistration();
    if(!registration)throw new Error('Refresh the page once to activate notifications.');
    let sub=await registration.pushManager.getSubscription();
    if(sub){
      await request('/api/push/unsubscribe',{endpoint:sub.endpoint},auth.token);
      await sub.unsubscribe();setSubscribed(false);setPushMessage('Wicket alerts disabled.');return;
    }
    if(!pushKey)throw new Error('Wicket notifications are not configured.');
    const padded=pushKey.replace(/-/g,'+').replace(/_/g,'/').padEnd(Math.ceil(pushKey.length/4)*4,'=');
    const key=Uint8Array.from(atob(padded),c=>c.charCodeAt(0));
    sub=await registration.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:key});
    try{await request('/api/push/subscribe',sub.toJSON(),auth.token)}catch(e){await sub.unsubscribe();throw e}
    setSubscribed(true);setPushMessage('Wicket alerts enabled on this device.');
  });
  const overNumber=board?Math.max(1,Math.floor(board.legal_balls/6)+Number(board.over_started)):1;
  const thisOver=balls.filter(b=>b.over===overNumber&&b.scoreboard?.cycle===board?.cycle&&b.scoreboard?.innings===board?.innings).slice().reverse();
  const nav=['Live feed','Scorecard','Predictions','Fan chat','Ask the match'];
  const activePrediction=board&&prediction.startsWith(board.cycle+'-'+board.innings+'-'+nextOver+'-');
  return <><header><div className="brand"><span className="mark"><Activity size={23}/></span><div>KRIKBUZZ<span>LIVE</span><small>MATCH CENTRE</small></div></div><div className="header-right">{auth&&<span className="account-name" title={auth.user.name}>{auth.user.name}</span>}<span role="status" aria-label={'Connection: '+status} className={'connection '+(status==='Live'?'online':'')}>● {status}</span><button onClick={()=>auth?(setAuth(null),sessionStorage.removeItem('krikbuzz-auth')):setModal(true)}><LogIn size={16}/>{auth?'Sign out':'Sign in'}</button></div></header>
  <main><div className="eyeline"><Radio size={15}/> LIVE MATCHES <ChevronRight size={15}/> <span>T20 · Demo league</span></div>
  <section className="hero">{moment&&<div key={moment.seq} className={'moment '+moment.kind} aria-hidden="true">{moment.text}</div>}<div className="hero-top"><span className="live-tag">{status==='Live'?'● LIVE':'● STALE'}</span><span>SIMULATED T20 · MATCH {board?.cycle||'—'}</span></div>
    {lastSync&&<p className="sync-status">{status==='Live'?'Last delivery':'Cached score · last synchronized'} {new Date(lastSync).toLocaleTimeString()}</p>}
    {board?<><div className="score-main"><div><div className="team">{board.batting_team} <small>vs {board.bowling_team}</small></div><div className="score" aria-live={announce?'polite':'off'} aria-atomic="true">{board.runs}<span>/{board.wickets}</span> <small>({board.overs} ov)</small></div><div className="match-state">{board.result||('Innings '+board.innings+(board.target?' · Target '+board.target:' · First innings'))}</div></div><div className="rates"><div><small>RUN RATE</small><strong>{board.run_rate.toFixed(2)}</strong></div><div><small>EXTRAS</small><strong>{board.extras}</strong></div>{board.required_rate!=null&&<div><small>REQ. RATE</small><strong>{board.required_rate}</strong></div>}</div></div>
    <div className="match-detail-row"><span>{board.target?`Chase: ${Math.max(0,board.target-board.runs)} runs needed`:`${120-board.legal_balls} legal balls remaining`}</span><button type="button" className="text-button" aria-pressed={announce} onClick={()=>setAnnounce(!announce)}>{announce?'Mute score announcements':'Announce score updates'}</button></div><div className="progress" role="progressbar" aria-label="Innings legal deliveries" aria-valuemin={0} aria-valuemax={120} aria-valuenow={board.legal_balls}><span style={{width:(board.legal_balls/120*100)+'%'}}/></div><div className="recent"><small>LAST BALLS</small>{board.recent.map((b:string,i:number)=><span key={i} className={'ball '+(b==='W'?'wicket':b==='4'||b==='6'?'boundary':'')}>{b}</span>)}</div></>:<div className="skeleton">Waiting for the first live delivery…</div>}</section>
  <nav aria-label="Match navigation">{nav.map(n=><button aria-current={tab===n?'page':undefined} className={tab===n?'active':''} key={n} onClick={()=>setTab(n)}>{n}</button>)}</nav>
  {error&&<div className="notice" role="alert">{error}<button onClick={()=>setError('')}>Dismiss</button></div>}
  <div className="grid" data-tab={tab}><div className="primary">
    {(tab==='Live feed'||tab==='Scorecard')&&<section className="panel"><h2>{tab==='Scorecard'?'Batting scorecard':'At the crease'} <ArrowUpRight size={17}/></h2>{board?<><table><thead><tr><th>Batter</th><th>R</th><th>B</th><th>4s</th><th>6s</th></tr></thead><tbody>{board.batters.filter((p:any,i:number)=>tab==='Scorecard'||i===board.striker||i===board.non_striker).map((p:any)=><tr key={p.name}><td>{p.name}{tab==='Scorecard'&&<small className="batter-status">{p.status}</small>}</td><td>{p.runs}</td><td>{p.balls}</td><td>{p.fours}</td><td>{p.sixes}</td></tr>)}</tbody></table><h3>Bowling</h3><table><thead><tr><th>Bowler</th><th>O</th><th>R</th><th>W</th></tr></thead><tbody>{board.bowlers.filter((p:any)=>tab==='Scorecard'||p.name===board.bowler).map((p:any)=><tr key={p.name}><td>{p.name}</td><td>{Math.floor(p.balls/6)}.{p.balls%6}</td><td>{p.runs}</td><td>{p.wickets}</td></tr>)}</tbody></table></>:<p>Awaiting scorecard.</p>}</section>}
    {board&&(tab==='Live feed'||tab==='Scorecard')&&<Insights board={board} thisOver={thisOver} overNumber={overNumber}/>}
    {tab==='Scorecard'&&<section className="panel highlights"><h2>Innings highlights</h2>{summaries.length?summaries.map(item=><article key={item.cycle+'-'+item.innings}><div className="summary-heading"><strong>{item.team} | Match {item.cycle}, innings {item.innings}</strong><small>{item.ai_generated?'AI-assisted':'Factual fallback'}</small></div><ul>{item.lines.map((line,i)=><li key={i}>{line}</li>)}</ul></article>):<p>Highlights appear when an innings finishes.</p>}</section>}
    {tab==='Live feed'&&<section className="panel feed"><h2><Zap size={19}/> Ball-by-ball commentary <span className="muted">LATEST FIRST</span></h2>{balls.length===0?<p>Waiting for live events.</p>:balls.slice(0,earlier?80:12).map(ball=><article key={ball.seq}><div className="over">{ball.over}<small>OVER</small></div><span className={'ball '+(ball.outcome==='W'?'wicket':ball.outcome==='4'||ball.outcome==='6'?'boundary':'')}>{ball.outcome}</span><div><strong>{ball.bowler} to {ball.batter}</strong><p>{ball.commentary||'Commentary on the way…'}</p>{ball.commentary&&<small>{ball.ai_generated?'AI-assisted':'Factual fallback'}</small>}</div><small>#{ball.seq}</small></article>)}{balls.length>12&&<button className="history-toggle" aria-expanded={earlier} onClick={()=>setEarlier(!earlier)}>{earlier?'Show recent deliveries':`Show ${balls.length-12} earlier deliveries`}</button>}</section>}
    {(tab==='Predictions')&&<section className="panel"><h2>Prediction rules</h2><p>Pick the next over's run bucket before its first delivery. Earn 10 points for a correct prediction and 3 points for an adjacent bucket.</p><h3>Your predictions</h3>{personal.length?<table><thead><tr><th>Match / innings / over</th><th>Bucket</th><th>Points</th></tr></thead><tbody>{personal.map(p=><tr key={p.id}><td>{p.cycle} / {p.innings} / {p.over}</td><td>{p.bucket}</td><td>{p.points===null?'Pending':p.points}</td></tr>)}</tbody></table>:<p>{auth?'No predictions yet.':'Sign in to see your prediction history.'}</p>}</section>}
    {tab==='Fan chat'&&<section className="panel"><h2>Match chat</h2><div className="messages" aria-label="Fan chat history">{messages.length===0&&<p className="empty-state">Start the conversation by sharing a cricket thought.</p>}{messages.map(m=><div key={m.id}><strong>{m.name}</strong><p>{m.text}</p><small>{new Date(m.timestamp).toLocaleTimeString()}</small></div>)}<div ref={chatEnd}/></div><form onSubmit={e=>{e.preventDefault();send()}}><input value={chat} onChange={e=>setChat(e.target.value)} placeholder="Join the conversation" aria-label="Chat message" maxLength={500}/><button aria-label="Send chat message" disabled={pending||!chat||status!=='Live'}><Send size={18}/></button></form></section>}
    {tab==='Ask the match'&&<section className="panel"><h2>Ask the match</h2><p>Ask about the score, run rate, any player, the partnership, wickets or the chase.</p><div className="question-suggestions">{['What is the current run rate?','Who is the top scorer?','How many extras?','What is the partnership?','Who is winning?'].map(prompt=><button key={prompt} type="button" onClick={()=>setQuestion(prompt)}>{prompt}</button>)}</div><form onSubmit={e=>{e.preventDefault();ask()}}><input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Who is the top scorer?" aria-label="Question"/>{VoiceRecognition&&<button type="button" onClick={dictate} aria-label={listening?'Stop voice input':'Start voice input'} aria-pressed={listening}><Mic size={18}/></button>}<button disabled={!question||pending||status==='Offline'}>Ask</button></form>{listening&&<p role="status">Listening…</p>}{answer&&<div className="answer-card"><small>{answerSource}</small><p role="status">{answer}</p>{'speechSynthesis' in window&&<button onClick={()=>{window.speechSynthesis.cancel();window.speechSynthesis.speak(new SpeechSynthesisUtterance(answer))}}><Volume2 size={16}/> Read answer aloud</button>}</div>}</section>}
  </div><aside><section className="panel prediction-panel"><h2><Zap size={18}/> Next over prediction</h2><small className="muted">INNINGS {board?.innings||'—'} · OVER {nextOver}</small><p>How many runs will be scored?</p>{board&&board.status==='live'&&nextOver<=20&&<p className="prediction-window">{board.over_started?((6-board.legal_balls%6)%6||6)+' legal balls until the next over':'Closes on the next delivery'}</p>}<div className="buckets">{['0-5','6-10','11+'].map(b=><button key={b} disabled={!board||nextOver>20||board.status!=='live'||pending||activePrediction||status!=='Live'} onClick={()=>choose(b)}>{b}<small>RUNS</small></button>)}</div><p className="muted">{activePrediction?'Prediction submitted · Pending':auth?'10 pts correct · 3 pts adjacent':'Sign in to submit a prediction'}</p></section>
  <section className="panel"><h2><Trophy size={18}/> Live leaderboard</h2>{leaders.length?leaders.slice(0,10).map(l=><div className="rank" key={l.user_id}><span>{l.rank}</span><strong>{l.name}{auth?.user?.id===l.user_id?' (you)':''}<small className="leader-accuracy">{l.correct}/{l.predictions} correct · {l.accuracy}%</small></strong><span>{l.points} pts</span></div>):<p className="muted">No scored predictions yet.</p>}{auth&&leaders.findIndex(l=>l.user_id===auth.user.id)>=10&&<p>Your rank: {leaders.find(l=>l.user_id===auth.user.id)?.rank}</p>}</section><section className="panel"><h2><Bell size={18}/> Wicket alerts</h2><p>Receive an alert on this device when a wicket falls.</p>{pushSupported&&pushKey?<button className="accent" disabled={pending} onClick={togglePush}>{subscribed?<BellOff size={16}/>:<Bell size={16}/>} {subscribed?'Disable alerts':'Enable alerts'}</button>:<p className="muted">{pushSupported?'Alerts are currently unavailable.':'This browser does not support push notifications.'}</p>}{pushMessage&&<p role="status">{pushMessage}</p>}</section><section className="panel"><h2><MessageCircle size={18}/> Fan zone</h2><p>Talk cricket with other fans.</p><button className="accent" onClick={()=>setTab('Fan chat')}>Open chat <ChevronRight size={16}/></button></section><section className="panel"><h2><Activity size={18}/> Match intelligence</h2><p>Explore the facts behind the score.</p><button className="accent" onClick={()=>setTab('Ask the match')}>Ask a question <ChevronRight size={16}/></button></section></aside></div></main>
  {modal&&<div className="overlay" onClick={()=>setModal(false)}><section role="dialog" aria-modal="true" aria-label="Sign in" className="dialog" onClick={e=>e.stopPropagation()}><h2>{signup?'Create your fan account':'Welcome back'} <button onClick={()=>setModal(false)} aria-label="Close">×</button></h2><form onSubmit={e=>{e.preventDefault();sign()}}>{signup&&<input autoFocus placeholder="Name" aria-label="Name" value={name} onChange={e=>setName(e.target.value)} required/>}<input autoFocus={!signup} type="email" placeholder="Email" aria-label="Email" value={email} onChange={e=>setEmail(e.target.value)} required/><input type="password" placeholder={signup?'Password (at least 8 characters)':'Password'} minLength={signup?8:undefined} aria-label="Password" value={password} onChange={e=>setPassword(e.target.value)} required/><button className="accent" disabled={pending}>{signup?'Sign up':'Sign in'}</button></form>{error&&<p role="alert">{error}</p>}<button onClick={()=>setSignup(!signup)}>{signup?'Already registered? Sign in':'New here? Create account'}</button></section></div>}</>;
}
createRoot(document.getElementById('root')!).render(<App/>);
if(import.meta.env.PROD&&'serviceWorker' in navigator){
  window.addEventListener('load',()=>{navigator.serviceWorker.register('/sw.js').catch(()=>{})});
}

