'use client';

import { useEffect, useRef, useState } from 'react';
import { Activity, Baby, Brain, CheckCircle2, ChevronLeft, ClipboardList, Droplet, Ear, Eye, GraduationCap, Hand, Heart, House, Info, Leaf, Mail, PersonStanding, Send, ShieldCheck, Sparkles, Stethoscope, User, Accessibility, Footprints, Microscope, Bone, Dna, Scan, Syringe, Scissors, Ribbon, ShieldPlus, TestTubes, Apple, Venus, Siren, Volume2, VolumeX, Play, Square, RotateCcw, Captions, CaptionsOff, type LucideIcon } from 'lucide-react';
import { api, ApiError, limits, usingDemoBackend, type AssessmentRequest, type CreateSessionResponse, type Difficulty, type Feedback, type PatientReply, type TestOption, type TurnRequest } from '../lib/api';
import { createVoicePlayer, type AudioState, type VoicePlayer } from '../lib/voice/player';
import type { PlaybackOutcome, PlaybackReport } from '../lib/voice/report';
import { DEFAULT_CHARS_PER_SECOND, measuredRate, splitWords, wordsToShow } from '../lib/voice/reveal';

type Screen = 'home' | 'preparation' | 'interview' | 'diagnosis' | 'feedback' | 'profile';
/** `id` is the reply ID ('opening' or the turn ID) for patient messages. Test results are shown but never spoken. */
type Message = { id: string; speaker: 'patient' | 'student' | 'order' | 'result'; text: string; label?: string; audioUrl?: string | null };
type Busy = null | 'starting' | 'thinking' | 'ordering' | 'ending' | 'submitting';
function Lungs({size = 32}: {size?: number}) { return <svg width={size} height={size} viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M14 4v10l-4 4m8-14v10l4 4M12 10C9 7 4 15 3 22c-1 7 7 5 10 2V12m7-2c3-3 8 5 9 12 1 7-7 5-10 2V12M14 12h4"/></svg>; }
const fields: {name: string; icon: LucideIcon | typeof Lungs; color: string}[] = [
 {name:'Pulmonology',icon:Lungs,color:'mint'}, {name:'Cardiology',icon:Heart,color:'rose'}, {name:'Neurology',icon:Brain,color:'lavender'}, {name:'Endocrinology',icon:Activity,color:'sand'}, {name:'Urology',icon:Droplet,color:'blue'}, {name:'Dermatology',icon:Hand,color:'peach'}, {name:'Pediatrics',icon:Baby,color:'sand'}, {name:'Orthopedics',icon:PersonStanding,color:'mint'}, {name:'Ophthalmology',icon:Eye,color:'blue'}, {name:'Otolaryngology',icon:Ear,color:'peach'}, {name:'Psychiatry',icon:Brain,color:'lavender'}, {name:'Hematology',icon:Droplet,color:'rose'}, {name:'Infectious diseases',icon:Microscope,color:'mint'}, {name:'Sports medicine',icon:Footprints,color:'blue'}, {name:'Rehabilitation',icon:Accessibility,color:'lavender'},
 {name:'Rheumatology',icon:Bone,color:'peach'},
 {name:'Radiology',icon:Scan,color:'blue'},
 {name:'General surgery',icon:Scissors,color:'mint'},
 {name:'Anesthesiology',icon:Syringe,color:'lavender'},
 {name:'Oncology',icon:Ribbon,color:'rose'},
 {name:'Immunology',icon:ShieldPlus,color:'mint'},
 {name:'Medical genetics',icon:Dna,color:'lavender'},
 {name:'Pathology',icon:TestTubes,color:'blue'},
 {name:'Clinical nutrition',icon:Apple,color:'sand'},
 {name:'Gynecology',icon:Venus,color:'rose'},
 {name:'Emergency medicine',icon:Siren,color:'peach'},
 {name:'Family medicine',icon:Stethoscope,color:'mint'}
];
const difficulties: {value: Difficulty; label: string; description: string}[] = [
 {value:'easy',label:'Easy',description:'Clearer, fuller answers.'},
 {value:'hard',label:'Hard',description:'Everyday words and shorter answers. Ask precise follow-up questions.'},
];
const emptyAssessment: AssessmentRequest = {workingDiagnosis:'',rationale:'',nextStep:''};
const errorText = (error: unknown) => error instanceof ApiError ? error.message : 'Something went wrong. Try again.';

function DemoBanner({source}: {source?: 'llm' | 'random'}) {
 if (!usingDemoBackend) return null;
 return <p className="demo-banner" role="note"><Info size={16} aria-hidden="true"/>{source==='llm'
  ?<span><strong>AI patient prototype.</strong> A random Synthea patient. Patient replies use this case’s history. Requested test results come from the record. Not clinically reviewed.</span>
  :<span><strong>Demo data.</strong> A random Synthea patient. Answers are picked at random from this patient’s history and don’t depend on your question.</span>}</p>;
}

const finalOutcomes: readonly AudioState[] = ['played', 'stopped', 'blocked', 'unavailable'];
/** Without sound after this long, the whole reply is shown so the student is never kept waiting. */
const SUBTITLE_FALLBACK_MS = 2000;

/** The small voice line under a patient message: status plus play, stop or replay. */
function VoiceControls({state, onPlay, onStop}: {state: AudioState | undefined; onPlay: () => void; onStop: () => void}) {
 if (state==='loading') return <span className="voice-row" role="status"><Volume2 size={14} aria-hidden="true"/>Preparing voice…<button type="button" className="voice-button" onClick={onStop} aria-label="Stop the patient’s voice"><Square size={12}/>Stop</button></span>;
 if (state==='playing') return <span className="voice-row" role="status"><Volume2 size={14} aria-hidden="true"/>Speaking…<button type="button" className="voice-button" onClick={onStop} aria-label="Stop the patient’s voice"><Square size={12}/>Stop</button></span>;
 if (state==='blocked') return <span className="voice-row"><button type="button" className="voice-button strong" onClick={onPlay}><Play size={12}/>Play reply</button><span>Your browser paused autoplay.</span></span>;
 if (state==='unavailable') return <span className="voice-row" role="status"><VolumeX size={14} aria-hidden="true"/>Audio unavailable<button type="button" className="voice-button" onClick={onPlay}><RotateCcw size={12}/>Try again</button></span>;
 return <span className="voice-row"><button type="button" className="voice-button" onClick={onPlay} aria-label="Play this reply again"><RotateCcw size={12}/>{state===undefined?'Play':'Replay'}</button></span>;
}

export default function Page() {
 const [screen,setScreen] = useState<Screen>('home');
 const [difficulty,setDifficulty] = useState<Difficulty | null>(null);
 const [session,setSession] = useState<CreateSessionResponse | null>(null);
 const [messages,setMessages] = useState<Message[]>([]);
 const [input,setInput] = useState('');
 const [selectedTestKey,setSelectedTestKey] = useState<string | null>(null);
 const [testOrderError,setTestOrderError] = useState<string | null>(null);
 const [assessment,setAssessment] = useState<AssessmentRequest>(emptyAssessment);
 const [feedback,setFeedback] = useState<Feedback | null>(null);
 const [busy,setBusy] = useState<Busy>(null);
 const [error,setError] = useState<string | null>(null);
 const [leaveOpen,setLeaveOpen] = useState(false);
 const [greeting,setGreeting] = useState('Welcome back');
 const [audioStates,setAudioStates] = useState<Record<string, AudioState>>({});
 const [muted,setMuted] = useState(false);
 // Synced subtitles: reply ID → number of words shown so far. A reply that is not in here is shown in full.
 const [revealed,setRevealed] = useState<Record<string, number>>({});
 const [synced,setSynced] = useState(true);
 const syncedRef = useRef(true);
 const replyWords = useRef(new Map<string, string[]>());
 const charsPerSecond = useRef(DEFAULT_CHARS_PER_SECOND);
 const player = useRef<VoicePlayer | null>(null);
 const mutedRef = useRef(false);
 // Per reply: question sent → text shown, and text shown → first sound. Sent to /api/voice-log once.
 const timings = useRef(new Map<string, {questionToTextMs?: number; textToSoundMs?: number}>());
 // The session the screen is showing. Replies that arrive after leaving it are ignored.
 const currentSession = useRef<string | null>(null);
 const bottom = useRef<HTMLDivElement>(null);
 const heading = useRef<HTMLHeadingElement>(null);
 const dialog = useRef<HTMLDialogElement>(null);
 const testPicker = useRef<HTMLDialogElement>(null);
 const pendingTestOrders = useRef(new Map<string, string>());
 useEffect(() => { const update = () => { const h = new Date().getHours(); setGreeting(h>=5&&h<12?'Good morning':h>=12&&h<17?'Good afternoon':'Good evening'); }; update(); const id=setInterval(update,60000); return () => clearInterval(id); },[]);
 useEffect(() => {heading.current?.focus(); window.scrollTo(0,0); setError(null);},[screen]);
 useEffect(() => { if (screen==='interview') bottom.current?.scrollIntoView({block:'nearest'}); },[messages,busy,screen,revealed]);
 useEffect(() => {if(leaveOpen) dialog.current?.showModal(); else dialog.current?.close();},[leaveOpen]);
 useEffect(() => {
  const voice = createVoicePlayer({
   audio: new Audio(),
   onState: (key, state) => {
    setAudioStates(states => ({...states, [key]: state}));
    // Stopped, blocked, failed or finished: the whole reply is shown at once.
    if (state!=='loading' && state!=='playing') showFullText(key);
    if (finalOutcomes.includes(state)) reportPlayback(key, state as PlaybackOutcome);
   },
   onFinished: (key, seconds) => {
    const words = replyWords.current.get(key);
    const rate = words && measuredRate(words, seconds);
    if (rate) charsPerSecond.current = rate;
   },
   onFirstSound: (key, ms) => { const timing = timings.current.get(key); if (timing) timing.textToSoundMs = ms; },
  });
  player.current = voice;
  const stop = () => voice.stop();
  window.addEventListener('pagehide', stop);
  return () => { window.removeEventListener('pagehide', stop); voice.stop(); player.current = null; };
 },[]);
 // While words are being revealed, follow the audio position on every frame.
 const revealing = Object.keys(revealed).length > 0;
 useEffect(() => {
  if (!revealing) return;
  let frame = 0;
  const tick = () => {
   setRevealed(current => {
    let next: Record<string, number> | null = null;
    for (const [id, shown] of Object.entries(current)) {
     const seconds = player.current?.position(id);
     const words = replyWords.current.get(id);
     if (seconds==null || !words) continue;
     const count = wordsToShow(words, seconds, charsPerSecond.current);
     if (count > shown) { next ??= {...current}; next[id] = count; }
    }
    return next ?? current;
   });
   frame = requestAnimationFrame(tick);
  };
  frame = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(frame);
 },[revealing]);
 // Leaving the interview screen (end, leave, navigation) always silences the patient.
 useEffect(() => { if (screen!=='interview') player.current?.stop(); },[screen]);

 const thinking = busy==='thinking';
 const ordering = busy==='ordering';
 const testOptions = session?.availableTests;
 const selectedTest = testOptions?.find(option=>option.test===selectedTestKey);
 const name = session?.patient.displayName ?? 'the patient';
 const initial = session?.patient.displayName.charAt(0) ?? 'P';
 const assessmentComplete = Object.values(assessment).every(value => value.trim());

 function openPulmonology() { setDifficulty(null); setScreen('preparation'); }
 function reportPlayback(replyId: string, outcome: PlaybackOutcome) {
  const timing = timings.current.get(replyId);
  if (!timing) return; // only the first automatic play of a reply is measured
  timings.current.delete(replyId);
  const report: PlaybackReport = {replyId, outcome, ...timing};
  void fetch('/api/voice-log',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(report),keepalive:true}).catch(()=>{});
 }
 /** Shows a patient reply, then reads it aloud unless the voice is muted or unavailable. */
 function showReply(id: string, reply: PatientReply, questionToTextMs?: number) {
  setMessages(m=>[...m,{id,speaker:'patient',text:reply.text,audioUrl:reply.audioUrl}]);
  if (!reply.audioUrl || mutedRef.current) return;
  timings.current.set(id, questionToTextMs===undefined ? {} : {questionToTextMs});
  replyWords.current.set(id, splitWords(reply.text));
  if (syncedRef.current) {
   setRevealed(current => ({...current, [id]: 0}));
   setTimeout(() => { if (player.current?.position(id)==null) showFullText(id); }, SUBTITLE_FALLBACK_MS);
  }
  player.current?.play(id, reply.audioUrl);
 }
 function showFullText(id: string) {
  setRevealed(current => { if (!(id in current)) return current; const next = {...current}; delete next[id]; return next; });
 }
 function playReply(message: Message) { if (message.audioUrl) player.current?.play(message.id, message.audioUrl); }
 function toggleSynced() {
  const next = !syncedRef.current;
  syncedRef.current = next; setSynced(next);
  if (!next) setRevealed({});
 }
 function toggleMuted() {
  const next = !mutedRef.current;
  mutedRef.current = next; setMuted(next);
  if (next) player.current?.stop();
 }
 async function start() {
  if(!difficulty||busy)return;
  player.current?.unlock();
  setBusy('starting'); setError(null);
  try {
   const created = await api.createSession({difficulty});
   currentSession.current = created.sessionId;
   pendingTestOrders.current.clear();
   timings.current.clear(); replyWords.current.clear(); charsPerSecond.current = DEFAULT_CHARS_PER_SECOND;
   setAudioStates({}); setRevealed({}); setMessages([]);
   setSession(created); showReply('opening', created.opening);
   setAssessment(emptyAssessment); setFeedback(null); setInput('');
   setScreen('interview');
  } catch (e) { setError(errorText(e)); } finally { setBusy(null); }
 }
 function send(e: React.FormEvent) {
  e.preventDefault();
  const text = input.trim();
  if(!text||busy||!session)return;
  const clientTurnId = crypto.randomUUID();
  setMessages(m=>[...m,{id:clientTurnId,speaker:'student',text}]);
  setInput('');
  void sendTurn({clientTurnId,text});
 }
 function openTestPicker() {
  if (busy) return;
  setSelectedTestKey(null);
  setTestOrderError(null);
  testPicker.current?.showModal();
 }
 function orderTest(e: React.FormEvent) {
  e.preventDefault();
  if (!selectedTest || busy || !session) return;
  const testKey = selectedTest.test;
  // Reuse the ID if the previous response was lost after the order was recorded.
  const clientTurnId = pendingTestOrders.current.get(testKey) ?? crypto.randomUUID();
  pendingTestOrders.current.set(testKey, clientTurnId);
  void sendTurn({clientTurnId,testKey}, selectedTest);
 }
 async function sendTurn(request: TurnRequest, order?: TestOption) {
  if (!session || busy) return;
  const sessionId = session.sessionId;
  player.current?.stop();
  if (!order) player.current?.unlock();
  const sentAt = performance.now();
  setBusy(order?'ordering':'thinking');
  setError(null);
  if (order) setTestOrderError(null);
  try {
   const reply = await api.sendTurn(sessionId, request);
   if (currentSession.current!==sessionId) return;
   const testResults = reply.results ?? [];
   const results: Message[] = testResults
    .filter(result=>!order || result.test===order.test)
    .map((result,index)=>({id:`${reply.turnId}-result-${index}`,speaker:'result',label:result.label,text:result.text}));
   if (order) {
    if (!results.length) {
     setTestOrderError('No result came back for this test. Try again.');
     return;
    }
    pendingTestOrders.current.delete(order.test);
    setMessages(m=>[...m,{id:request.clientTurnId,speaker:'order',text:`Ordered ${order.label}`},...results]);
    testPicker.current?.close();
   } else {
    if (reply.patient.text) showReply(reply.turnId, reply.patient, performance.now()-sentAt);
    if (results.length) setMessages(m=>[...m,...results]);
   }
  } catch (e) {
   if (currentSession.current!==sessionId) return;
   if (order) setTestOrderError(errorText(e));
   else setError(errorText(e));
  }
  finally { if(currentSession.current===sessionId) setBusy(null); }
 }
 async function endExamination() {
  if(!session||busy)return;
  setBusy('ending'); setError(null);
  try { await api.endSession(session.sessionId); setScreen('diagnosis'); }
  catch (e) { setError(errorText(e)); } finally { setBusy(null); }
 }
 async function submitAssessment(e: React.FormEvent) {
  e.preventDefault();
  if(!session||busy||!assessmentComplete)return;
  setBusy('submitting'); setError(null);
  try {
   const result = await api.submitAssessment(session.sessionId,{workingDiagnosis:assessment.workingDiagnosis.trim(),rationale:assessment.rationale.trim(),nextStep:assessment.nextStep.trim()});
   setFeedback(result.feedback); setScreen('feedback');
  } catch (e) { setError(errorText(e)); } finally { setBusy(null); }
 }
 function leave() {currentSession.current=null;setBusy(null);setLeaveOpen(false);setScreen('preparation');}
 const activeSession=['interview','diagnosis','feedback'].includes(screen);
 const errorMessage = error && <p className="error-text" role="alert">{error}</p>;
 return <div className="app-shell">
  <aside className="sidebar"><a className="brand" href="/" onClick={e=>{e.preventDefault();if(screen==='interview')setLeaveOpen(true);else if(!activeSession)setScreen('home');}}><img className="brand-logo" src="/branding/vip-logo.svg" alt="VIP logo" width={56} height={56} /><span className="brand-text"><span><b>V</b>irtual</span><span><b>I</b>nterview</span><span><b>P</b>atient</span></span></a><div className="nav-label">YOUR WORKSPACE</div><nav aria-label="Main navigation"><button disabled={activeSession} className={screen!=='profile'?'nav-item selected':'nav-item'} onClick={()=>setScreen('home')}><House size={20}/>Practice</button><button disabled={activeSession} className={screen==='profile'?'nav-item selected':'nav-item'} onClick={()=>setScreen('profile')}><User size={20}/>Profile</button></nav><div className="sidebar-note"><Leaf size={23}/><h3>A little practice.<br/>A lot more confidence.</h3><p>Build your clinical conversation skills, one patient at a time.</p></div><button type="button" className="student" disabled={activeSession} onClick={()=>setScreen('profile')} aria-label="Open Max Mustermann’s profile"><span className="avatar">MM</span><span>Max Mustermann<small>Medical student</small></span></button></aside>
  <div className="workspace"><header className="topbar"><span>Learning space <span className="slash">/</span> {screen==='profile'?'Your profile':'Clinical practice'}{(screen==='preparation'||activeSession)&&<><span className="slash">/</span><span aria-current="page">Pulmonology</span></>}</span></header>
  <main className={screen==='interview'?'main interview-main':'main'}>
  {screen==='home'&&<><div className="welcome"><div><p className="eyebrow">LET’S KEEP LEARNING</p><h1 ref={heading} tabIndex={-1}>{greeting},<br/>Max<span className="mint-dot">.</span></h1><p className="subtitle">Your next patient is a new opportunity to learn.</p></div><div className="welcome-symbol"><Stethoscope size={66} strokeWidth={1.2}/></div></div><button type="button" className="daily-banner" onClick={openPulmonology}><span className="banner-icon"><ClipboardList size={28}/></span><span><span className="banner-title">Today’s medical examination</span><span className="banner-description">Start a randomly chosen examination</span></span><Sparkles className="banner-spark" size={26}/></button><div className="section-heading"><div><h2>Medical fields</h2><p>Choose where you’d like to practice.</p></div><span className="muted small">{fields.length} specialties</span></div><div className="field-grid">{fields.map(({name,icon:Icon,color},index)=><button key={name} disabled={index!==0} className={`field-card ${color} ${index===0?'available':''}`} onClick={openPulmonology} aria-label={`${name}${index===0?' — start practice':' — coming soon'}`}><span className="field-status">{index===0?'AVAILABLE':'COMING SOON'}</span><Icon size={34}/><span className="field-name">{name}</span>{index===0&&<span className="field-action">Start practicing</span>}</button>)}</div><p className="home-note"><ShieldCheck size={16}/> A safe space to learn. A simulated patient in every session.</p></>}
  {screen==='preparation'&&<section className="flow"><button className="back" onClick={()=>setScreen('home')}><ChevronLeft size={18}/>Medical fields</button><div className="specialty-label"><Lungs size={22}/>Pulmonology</div><h1 ref={heading} tabIndex={-1}>Prepare your practice<span className="mint-dot">.</span></h1><p className="large-muted">You’ll meet a randomly chosen patient.</p><div className="preparation-panel"><div className="section-heading"><h2>Choose difficulty</h2></div><div role="radiogroup" aria-label="Choose difficulty">{difficulties.map(d=><button key={d.value} role="radio" aria-checked={difficulty===d.value} className={`difficulty ${difficulty===d.value?'chosen':''}`} onClick={()=>setDifficulty(d.value)}><span className="radio">{difficulty===d.value&&<span/>}</span><span><strong>{d.label}</strong><small>{d.description}</small></span></button>)}</div><button className="primary full" disabled={!difficulty||busy==='starting'} onClick={start}>{busy==='starting'?'Finding a patient…':'Start examination'}</button>{!difficulty&&<p className="hint">Select one patient behavior to continue</p>}{errorMessage}</div></section>}
  {screen==='interview'&&session&&<section className="interview"><div className="interview-heading"><button className="icon-button" aria-label="Leave examination" onClick={()=>setLeaveOpen(true)}><ChevronLeft/></button><h1 ref={heading} tabIndex={-1}>Patient interview</h1><button className="end-button" disabled={busy!==null} onClick={endExamination}>{busy==='ending'?'Ending…':'End examination'}</button></div><div className="patient-bar"><span className="patient-avatar">{initial}</span><div><strong>{session.patient.displayName}</strong><small>{session.patient.age} years · {session.patient.sex==='female'?'Female':'Male'}</small></div><span className="level">{session.difficulty==='easy'?'Easy':'Hard'}</span>{session.opening.audioUrl&&<button type="button" className="icon-button voice-toggle captions" aria-pressed={synced} aria-label={synced?'Show replies instantly instead of with the voice':'Show replies word by word with the voice'} title={synced?'Subtitles synced with the voice':'Text shown instantly'} onClick={toggleSynced}>{synced?<Captions size={18}/>:<CaptionsOff size={18}/>}</button>}{session.opening.audioUrl&&<button type="button" className="icon-button voice-toggle mute" aria-pressed={muted} aria-label={muted?'Turn the patient’s voice on':'Mute the patient’s voice'} title={muted?'Voice off':'Voice on'} onClick={toggleMuted}>{muted?<VolumeX size={18}/>:<Volume2 size={18}/>}</button>}</div><DemoBanner source={session.replySource}/>{!session.opening.audioUrl&&<p className="voice-note" role="note"><VolumeX size={16} aria-hidden="true"/>The patient’s voice is off on this server, so replies are shown as text only.</p>}<div className="conversation" role="log" aria-label="Conversation"><p className="conversation-label">PULMONOLOGY PRACTICE</p>{messages.map(m=>m.speaker==='result'
   ?<div className="message result" key={m.id}><span className="bubble-avatar" aria-hidden="true"><ClipboardList size={14}/></span><div><small>Test result · {m.label}</small><p>{m.text}</p></div></div>
   :<div className={`message ${m.speaker==='order'?'student':m.speaker}`} key={m.id}><span className="bubble-avatar">{m.speaker==='patient'?initial:'S'}</span><div><small>{m.speaker==='patient'?session.patient.displayName:'You'}</small>{revealed[m.id]===undefined?<p>{m.text}</p>:<p><span aria-hidden="true">{(replyWords.current.get(m.id) ?? []).slice(0,revealed[m.id]).join('') || '…'}</span><span className="sr-only">{m.text}</span></p>}{m.speaker==='patient'&&m.audioUrl&&<VoiceControls state={audioStates[m.id]} onPlay={()=>playReply(m)} onStop={()=>player.current?.stop()}/>}</div></div>)}
   {thinking&&<p className="thinking" role="status">{session.patient.displayName} is thinking<span>…</span></p>}
   <div ref={bottom}/></div>
   {errorMessage}
   <form className="composer" onSubmit={send}>
    {testOptions&&<button type="button" className="order-test-button" aria-haspopup="dialog" aria-controls="test-picker" disabled={busy!==null&&!ordering} onClick={openTestPicker}>
     <TestTubes size={16} aria-hidden="true"/>Order test
    </button>}
    <label className="sr-only" htmlFor="question">Ask {name} a question</label>
    <input id="question" autoComplete="off" maxLength={limits.turnTextMaxChars} placeholder={testOptions?'Ask a question…':`Ask ${name} a question or request a test…`} value={input} onChange={e=>setInput(e.target.value)}/>
    <button aria-label="Send message" disabled={!input.trim()||busy!==null}><Send size={20}/></button>
   </form>
   {testOptions&&<dialog id="test-picker" className="test-picker" ref={testPicker} aria-labelledby="test-picker-title" onCancel={e=>{if (ordering) e.preventDefault();}}>
    <h2 id="test-picker-title">Order a test</h2>
    <form onSubmit={orderTest}>
     {testOptions.length>0?<fieldset className="test-options" disabled={ordering}>
      <legend>Available tests for this patient</legend>
      <div className="test-options-list">
       {testOptions.map(option=><label className="test-option" key={option.test}>
        <input type="radio" name="test-option" value={option.test} checked={selectedTestKey===option.test} onChange={()=>{setSelectedTestKey(option.test);setTestOrderError(null);}}/>
        {option.label}
       </label>)}
      </div>
     </fieldset>:<p>No tests are available for this patient.</p>}
     {testOrderError&&<p className="error-text" role="alert">{testOrderError}</p>}
     <span className="sr-only" role="status">{ordering?'Ordering test…':''}</span>
     <div className="dialog-actions">
      <button type="button" className="secondary" disabled={ordering} onClick={()=>testPicker.current?.close()}>Cancel</button>
      {testOptions.length>0&&<button type="submit" className="primary" disabled={!selectedTest} aria-disabled={ordering}>{ordering?'Ordering…':'Order selected test'}</button>}
     </div>
    </form>
   </dialog>}
  </section>}
  {screen==='diagnosis'&&<section className="flow"><p className="eyebrow">YOUR ASSESSMENT · 2 OF 3</p><progress value={2} max={3}/><h1 ref={heading} tabIndex={-1}>What’s your<br/>assessment?</h1><p className="subtitle">Use your own words.</p><div className="summary"><span className="eyebrow">INTERVIEW SUMMARY</span><p>You asked {name} {messages.filter(m=>m.speaker==='student').length} questions about their symptoms and history.</p></div><form onSubmit={submitAssessment}><label className="input-label" htmlFor="working-diagnosis">Working diagnosis</label><textarea id="working-diagnosis" value={assessment.workingDiagnosis} onChange={e=>setAssessment(a=>({...a,workingDiagnosis:e.target.value}))} placeholder="What do you think is most likely?" rows={2} maxLength={limits.workingDiagnosisMaxChars}/><label className="input-label assessment-field" htmlFor="rationale">Brief rationale</label><textarea id="rationale" value={assessment.rationale} onChange={e=>setAssessment(a=>({...a,rationale:e.target.value}))} placeholder="Which findings from the interview support it?" rows={4} maxLength={limits.rationaleMaxChars}/><label className="input-label assessment-field" htmlFor="next-step">Recommended next step</label><textarea id="next-step" value={assessment.nextStep} onChange={e=>setAssessment(a=>({...a,nextStep:e.target.value}))} placeholder="Which test or treatment would you recommend?" rows={3} maxLength={limits.nextStepMaxChars}/><button className="primary full" disabled={!assessmentComplete||busy!==null}>{busy==='submitting'?'Submitting…':'Submit assessment'}</button>{!assessmentComplete&&<p className="hint">Fill in all three fields to continue</p>}{errorMessage}</form></section>}
  {screen==='feedback'&&feedback&&<section className="flow"><p className="eyebrow">PRACTICE FEEDBACK · 3 OF 3</p><progress value={3} max={3}/><h1 ref={heading} tabIndex={-1}>Every conversation<br/>is progress.</h1><div className={`summary feedback-summary${feedback.diagnosisMatches?' correct':''}`}><CheckCircle2 size={32}/><div><h2>Practice feedback</h2><p>{feedback.summary}</p></div></div><DemoBanner source={session?.replySource}/><div className="info-card"><h3>Your assessment</h3><p><strong>Working diagnosis:</strong> {assessment.workingDiagnosis}</p><p><strong>Rationale:</strong> {assessment.rationale}</p><p><strong>Next step:</strong> {assessment.nextStep}</p></div><div className="info-card"><h3>Expected diagnosis</h3><p>{feedback.expectedDiagnosis}</p></div><div className="info-card"><h3>Key findings</h3><ul>{feedback.keyFindings.map(item=><li key={item}>{item}</li>)}</ul></div>
   {!!feedback.testsReviewed?.length&&<section className="info-card tests-reviewed" aria-labelledby="tests-reviewed-title">
    <h3 id="tests-reviewed-title">Tests reviewed</h3>
    <dl>{feedback.testsReviewed.map(result=><div key={result.test}><dt>{result.label}</dt><dd>{result.text}</dd></div>)}</dl>
   </section>}
   {feedback.strengths.length>0&&<div className="info-card"><h3>What went well</h3><ul>{feedback.strengths.map(item=><li key={item}>{item}</li>)}</ul></div>}{feedback.improvements.length>0&&<div className="info-card"><h3>What to work on</h3><ul>{feedback.improvements.map(item=><li key={item}>{item}</li>)}</ul></div>}<button className="primary full" onClick={()=>{currentSession.current=null;setSession(null);setDifficulty(null);setScreen('home');}}>Back to medical fields</button></section>}
  {screen==='profile'&&<section className="flow"><p className="eyebrow">YOUR WORKSPACE</p><h1 ref={heading} tabIndex={-1}>Profile</h1><div className="profile-card"><span className="profile-avatar">MM</span><h2>Max Mustermann</h2><p>Medical student</p></div><div className="info-card profile-details"><h3>Student details</h3>{[{icon:Mail,label:'Email',value:'max.mustermann@example.com'},{icon:GraduationCap,label:'Semester',value:'3rd semester'},{icon:Stethoscope,label:'Program',value:'Medicine'}].map(({icon:Icon,label,value})=><div className="profile-row" key={label}><Icon size={22}/><div><small>{label}</small><p>{value}</p></div></div>)}</div><p className="hint">Demo profile information</p></section>}
  </main><footer>VIP Practice <span>Learn with curiosity. Practice with confidence.</span></footer></div>
  <dialog ref={dialog} onCancel={()=>setLeaveOpen(false)}><h2>Leave this examination?</h2><p>Your conversation progress will be lost. You’ll return to the difficulty selection screen.</p><div className="dialog-actions"><button className="secondary" onClick={()=>setLeaveOpen(false)}>Keep examining</button><button className="primary" onClick={leave}>Leave examination</button></div></dialog>
 </div>;
}
