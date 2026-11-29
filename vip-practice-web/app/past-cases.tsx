'use client';
// Past cases: the student's finished interviews, to revise what went well and what was missed.

import { useEffect, useRef, useState } from 'react';
import { CheckCircle2, ChevronLeft, CircleHelp, Play, Trash2, XCircle } from 'lucide-react';
import { keyFindingCoverage, pastCaseStats, type PastCase } from '../lib/past-cases';

const dateText = (iso: string) => new Date(iso).toLocaleString('en-GB', {day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'});
const level = (item: PastCase) => item.difficulty === 'easy' ? 'Easy' : 'Hard';
const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`;

function Verdict({item}: {item: PastCase}) {
  const matches = item.feedback.diagnosisMatches;
  if (matches === true) return <span className="past-badge correct"><CheckCircle2 size={15} aria-hidden="true"/>Correct diagnosis</span>;
  if (matches === false) return <span className="past-badge missed"><XCircle size={15} aria-hidden="true"/>Different diagnosis</span>;
  return <span className="past-badge"><CircleHelp size={15} aria-hidden="true"/>Not graded</span>;
}

type Props = {
  cases: PastCase[];
  onPracticeAgain: (item: PastCase) => void;
  onDelete: (id: string) => void;
  onClear: () => void;
  onStart: () => void;
};

export function PastCases({cases, onPracticeAgain, onDelete, onClear, onStart}: Props) {
  const [openId, setOpenId] = useState<string | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const open = cases.find(item => item.id === openId) ?? null;
  useEffect(() => { heading.current?.focus(); window.scrollTo(0, 0); }, [openId]);

  if (open) return <CaseDetail item={open} heading={heading} onBack={() => setOpenId(null)} onPracticeAgain={onPracticeAgain}
    onDelete={() => { if (window.confirm(`Delete this case with ${open.patient.displayName} from your history?`)) { onDelete(open.id); setOpenId(null); } }}/>;

  const stats = pastCaseStats(cases);
  return <section className="flow past">
    <p className="eyebrow">YOUR PRACTICE</p>
    <h1 ref={heading} tabIndex={-1}>Past cases<span className="mint-dot">.</span></h1>
    <p className="subtitle">Look back at every patient you examined: your note, the feedback, and the key findings you found or missed.</p>
    {cases.length === 0 ? <div className="info-card past-empty">
      <p>No finished cases yet. When you submit a visit note, the case appears here.</p>
      <button type="button" className="primary" onClick={onStart}>Start practising</button>
    </div> : <>
      <dl className="past-stats">
        <div><dt>Cases</dt><dd>{stats.total}</dd></div>
        <div><dt>Correct diagnoses</dt><dd>{stats.correct}</dd></div>
        <div><dt>On Hard</dt><dd>{stats.hard}</dd></div>
      </dl>
      <ul className="past-list">{cases.map(item => <li key={item.id}>
        <button type="button" className="past-row" onClick={() => setOpenId(item.id)}>
          <span className="past-row-main">
            <strong>{item.patient.displayName}, {item.patient.age} · {item.patient.sex}</strong>
            <small>{dateText(item.finishedAt)} · {item.specialty} · {level(item)}</small>
            <small>{plural(item.questionCount, 'question')} · {plural(item.results.length, 'test')}</small>
          </span>
          <Verdict item={item}/>
        </button>
      </li>)}</ul>
      <p className="hint">Saved in this browser only. <button type="button" className="link-button" onClick={() => { if (window.confirm('Delete all past cases from this browser?')) onClear(); }}>Clear history</button></p>
    </>}
  </section>;
}

function CaseDetail({item, heading, onBack, onPracticeAgain, onDelete}: {item: PastCase; heading: React.RefObject<HTMLHeadingElement | null>; onBack: () => void; onPracticeAgain: (item: PastCase) => void; onDelete: () => void}) {
  const {feedback, visitNote: note} = item;
  const coverage = keyFindingCoverage(feedback.keyFindings, item.results);
  const missed = coverage.filter(entry => !entry.seen).length;
  return <section className="flow past">
    <button className="back" onClick={onBack}><ChevronLeft size={18}/>Past cases</button>
    <p className="eyebrow">{item.specialty.toUpperCase()} · {level(item).toUpperCase()}</p>
    <h1 ref={heading} tabIndex={-1}>{item.patient.displayName}, {item.patient.age}<span className="mint-dot">.</span></h1>
    <p className="subtitle">{dateText(item.finishedAt)} · {plural(item.questionCount, 'question')} · {plural(item.results.length, 'test')}</p>

    <div className={`summary feedback-summary${feedback.diagnosisMatches ? ' correct' : ''}`}>
      {feedback.diagnosisMatches === false ? <XCircle size={32}/> : <CheckCircle2 size={32}/>}
      <div><h2>{feedback.diagnosisMatches === true ? 'You found the diagnosis' : feedback.diagnosisMatches === false ? 'The diagnosis was different' : 'Practice feedback'}</h2><p>{feedback.summary}</p></div>
    </div>

    <dl className="past-compare">
      <div><dt>Your diagnosis</dt><dd>{note.workingDiagnosis} <small>({note.diagnosisCertainty})</small></dd></div>
      <div><dt>Expected diagnosis</dt><dd>{feedback.expectedDiagnosis}</dd></div>
    </dl>

    {feedback.strengths.length > 0 && <div className="info-card"><h3>What went well</h3><ul>{feedback.strengths.map(text => <li key={text}>{text}</li>)}</ul></div>}
    {feedback.improvements.length > 0 && <div className="info-card"><h3>What to work on</h3><ul>{feedback.improvements.map(text => <li key={text}>{text}</li>)}</ul></div>}

    <div className="info-card">
      <h3>Key findings</h3>
      {missed > 0 && <p className="muted small">You missed {plural(missed, 'key finding')} because you didn’t request that test.</p>}
      <ul className="past-coverage">{coverage.map(({finding, seen}) => <li key={finding} className={seen ? 'seen' : 'missed'}>
        {seen ? <CheckCircle2 size={16} aria-label="Found"/> : <XCircle size={16} aria-label="Missed"/>}<span>{finding}</span>
      </li>)}</ul>
    </div>

    <div className="info-card tests-reviewed">
      <h3>Tests you requested</h3>
      {item.results.length ? <dl>{item.results.map(result => <div key={result.test}><dt>{result.label}</dt><dd>{result.text}</dd></div>)}</dl>
        : <p className="muted small">You didn’t request any tests.</p>}
    </div>

    <div className="info-card note-text">
      <h3>Your visit note</h3>
      {note.history && <p><strong>History:</strong> {note.history}</p>}
      <p><strong>Diagnosis:</strong> {note.workingDiagnosis} ({note.diagnosisCertainty})</p>
      {note.differentials && <p><strong>Differential diagnoses:</strong> {note.differentials}</p>}
      <p><strong>Assessment:</strong> {note.rationale}</p>
      <p><strong>Plan:</strong> {note.nextStep}</p>
    </div>

    {item.myNotes.trim() && <div className="info-card note-text"><h3>My notes</h3><p>{item.myNotes.trim()}</p></div>}

    <details className="info-card past-transcript">
      <summary>Conversation ({plural(item.questionCount, 'question')})</summary>
      <ol>{item.messages.map((message, index) => <li key={index} className={`past-message ${message.speaker}`}>
        <small>{message.speaker === 'patient' ? item.patient.displayName : message.speaker === 'result' ? (message.label ?? 'Result') : 'You'}</small>
        <p>{message.text}</p>
      </li>)}</ol>
    </details>

    <div className="past-actions">
      {item.caseId && <button type="button" className="primary" onClick={() => onPracticeAgain(item)}><Play size={16}/> Practice this patient again</button>}
      <button type="button" className="secondary danger" onClick={onDelete}><Trash2 size={16}/> Delete from history</button>
    </div>
  </section>;
}
