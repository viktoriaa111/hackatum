'use client';
// The case creator: teachers build a patient from the same parameters as the generated cases
// (profile, diagnosis, complaint, facts by topic, test results). Saved cases join the patient pool.

import { useEffect, useRef, useState } from 'react';
import { CheckCircle2, Plus, Trash2 } from 'lucide-react';
import { ApiError, caseApi, caseLimits, caseTests, factCategories, type CaseDraft, type CaseSummary } from '../lib/api';

const emptyDraft = (): CaseDraft => ({
  displayName: '', age: 40, sex: 'female', diagnosis: '',
  complaint: { easy: '', hard: '' },
  facts: [{ category: 'courses', text: '', hardText: '' }],
  tests: {},
});
const errorText = (error: unknown) => error instanceof ApiError ? error.message : 'Something went wrong. Try again.';
const describe = (item: CaseSummary) => `${item.displayName}, ${item.age} · ${item.diagnosis}`;

export function CaseCreator({onPractice}: {onPractice: (item: CaseSummary) => void}) {
  const heading = useRef<HTMLHeadingElement>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [draft, setDraft] = useState<CaseDraft>(emptyDraft);
  const [template, setTemplate] = useState('');
  const [saved, setSaved] = useState<CaseSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { heading.current?.focus(); }, []);
  useEffect(() => {
    caseApi.listCases().then(list => setCases(list.cases)).catch(e => setError(errorText(e)));
  }, []);

  const own = cases.filter(item => item.custom);
  const diagnoses = [...new Set(cases.map(item => item.diagnosis))].sort();
  const update = (change: Partial<CaseDraft>) => { setSaved(null); setDraft(current => ({...current, ...change})); };
  const updateFact = (index: number, change: Partial<CaseDraft['facts'][number]>) =>
    update({facts: draft.facts.map((fact, i) => i === index ? {...fact, ...change} : fact)});
  const updateTest = (key: string, change: Partial<{text: string; abnormal: boolean}>) =>
    update({tests: {...draft.tests, [key]: {...(draft.tests[key] ?? {text: '', abnormal: false}), ...change}}});

  async function startFrom(caseId: string) {
    setTemplate(caseId); setError(null); setSaved(null);
    if (!caseId) { setDraft(emptyDraft()); return; }
    try { setDraft(await caseApi.getCase(caseId)); } catch (e) { setError(errorText(e)); }
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true); setError(null);
    try {
      const created = await caseApi.createCase(draft);
      setSaved(created);
      setCases(list => [created, ...list]);
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }

  const complete = draft.displayName.trim() && draft.diagnosis.trim() && draft.complaint.easy.trim();
  return <section className="flow creator">
    <p className="eyebrow">FOR TEACHERS</p>
    <h1 ref={heading} tabIndex={-1}>Case creator<span className="mint-dot">.</span></h1>
    <p className="subtitle">Build a patient from the same parameters as the generated cases. The AI patient answers only from what you write here, and saved cases join the patient pool for students.</p>

    <div className="info-card">
      <h3>Your cases</h3>
      {own.length === 0 ? <p className="muted small">No cases yet. The ones you save appear here.</p>
        : <ul className="creator-list">{own.map(item => <li key={item.caseId}><span>{describe(item)}</span><button type="button" className="secondary" onClick={() => onPractice(item)}>Practice</button></li>)}</ul>}
    </div>

    <form onSubmit={save}>
      <div className="info-card">
        <h3>Start from</h3>
        <label className="input-label" htmlFor="template">Copy an existing patient, then change what you need</label>
        <select id="template" value={template} onChange={e => startFrom(e.target.value)}>
          <option value="">Empty case</option>
          {cases.map(item => <option key={item.caseId} value={item.caseId}>{describe(item)}{item.custom ? ' (yours)' : ''}</option>)}
        </select>
      </div>

      <div className="info-card">
        <h3>Patient</h3>
        <div className="creator-row">
          <label><span className="input-label">Name</span><input value={draft.displayName} maxLength={caseLimits.nameMaxChars} onChange={e => update({displayName: e.target.value})} placeholder="Julia"/></label>
          <label className="narrow"><span className="input-label">Age</span><input type="number" min={1} max={110} value={draft.age} onChange={e => update({age: Number(e.target.value)})}/></label>
          <label className="narrow"><span className="input-label">Sex</span><select value={draft.sex} onChange={e => update({sex: e.target.value as CaseDraft['sex']})}><option value="female">Female</option><option value="male">Male</option></select></label>
        </div>
        <label><span className="input-label">Diagnosis (hidden from the student until the feedback)</span>
          <input list="diagnoses" value={draft.diagnosis} maxLength={caseLimits.diagnosisMaxChars} onChange={e => update({diagnosis: e.target.value})} placeholder="Asthma"/></label>
        <datalist id="diagnoses">{diagnoses.map(name => <option key={name} value={name}/>)}</datalist>
      </div>

      <div className="info-card">
        <h3>Main complaint</h3>
        <label><span className="input-label">What the patient says first</span>
          <textarea rows={2} value={draft.complaint.easy} maxLength={caseLimits.textMaxChars} onChange={e => update({complaint: {...draft.complaint, easy: e.target.value}})} placeholder="I can't seem to shake this cough."/></label>
        <label><span className="input-label">Hard mode wording (optional)</span>
          <textarea rows={2} value={draft.complaint.hard} maxLength={caseLimits.textMaxChars} onChange={e => update({complaint: {...draft.complaint, hard: e.target.value}})} placeholder="Everyday words, less detail."/></label>
      </div>

      <div className="info-card">
        <h3>Facts the patient knows</h3>
        <p className="muted small">One fact per row, in the patient’s own words. Anything you leave out, the patient doesn’t know.</p>
        {draft.facts.map((fact, index) => <div className="creator-fact" key={index}>
          <div className="creator-row">
            <select aria-label={`Topic of fact ${index + 1}`} value={fact.category} onChange={e => updateFact(index, {category: e.target.value})}>
              {factCategories.map(category => <option key={category.key} value={category.key}>{category.label}</option>)}
            </select>
            <button type="button" className="icon-button" aria-label={`Remove fact ${index + 1}`} onClick={() => update({facts: draft.facts.filter((_, i) => i !== index)})}><Trash2 size={18}/></button>
          </div>
          <textarea aria-label={`Fact ${index + 1}`} rows={2} value={fact.text} maxLength={caseLimits.textMaxChars} onChange={e => updateFact(index, {text: e.target.value})} placeholder="I've never smoked."/>
          <input aria-label={`Fact ${index + 1}, Hard mode wording`} value={fact.hardText} maxLength={caseLimits.textMaxChars} onChange={e => updateFact(index, {hardText: e.target.value})} placeholder="Hard mode wording (optional)"/>
        </div>)}
        <button type="button" className="secondary" disabled={draft.facts.length >= caseLimits.maxFacts} onClick={() => update({facts: [...draft.facts, {category: draft.facts.at(-1)?.category ?? 'courses', text: '', hardText: ''}]})}><Plus size={16}/> Add fact</button>
      </div>

      <div className="info-card">
        <h3>Test results</h3>
        <p className="muted small">Shown when the student asks for the examination by name. Leave a test blank if it isn’t available.</p>
        {caseTests.map(({key, label}) => <div className="creator-test" key={key}>
          <label htmlFor={`test-${key}`}>{label}</label>
          <input id={`test-${key}`} value={draft.tests[key]?.text ?? ''} maxLength={caseLimits.testMaxChars} onChange={e => updateTest(key, {text: e.target.value})} placeholder="Not available"/>
          <label className="creator-check"><input type="checkbox" checked={draft.tests[key]?.abnormal ?? false} onChange={e => updateTest(key, {abnormal: e.target.checked})}/>Abnormal</label>
        </div>)}
      </div>

      {saved ? <div className="summary feedback-summary correct" role="status"><CheckCircle2 size={32}/><div><h2>Case saved</h2><p>{describe(saved)} is now in the patient pool.</p><button type="button" className="primary" onClick={() => onPractice(saved)}>Practice this case</button></div></div>
        : <button className="primary full" disabled={!complete || busy}>{busy ? 'Saving…' : 'Save case'}</button>}
      {!complete && !saved && <p className="hint">Add a name, a diagnosis and the main complaint to save</p>}
      {error && <p className="error-text" role="alert">{error}</p>}
    </form>
  </section>;
}
