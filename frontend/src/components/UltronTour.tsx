import { useEffect, useRef, useState } from 'react';
import { Check, Mic, Square } from 'lucide-react';
import { authHeaders } from '../lib/api';
import { tx } from '../lib/uiText';

/** First-run tour of the Ultron window; step VOICE records the owner's voiceprint. */
export const VOICE = 4;
const MAX_MS = 10000;

type Clip = { blob: Blob; secs: number };
type Voice = { lines: string[]; enrolled: boolean } | null;

// What Ultron can do, grouped, with something to say for each (matches its tools).
const skills = (): Array<[string, string, string]> => [
  [tx('Everyday'), tx('Weather, web search, news, reminders, your Google Calendar, a morning brief'), tx('“Ultron, remind me at 6 to call mom”')],
  [tx('Mail'), tx('Reads your unread Gmail and drafts replies; nothing is sent until you say yes'), tx('“Ultron, any new email?”')],
  [tx('Your PC'), tx('Opens and closes apps and sites, finds and moves files, music and volume, brightness, lock, sleep, startup apps, clean temp files'), tx('“Ultron, open Spotify and turn the volume up”')],
  [tx('Screen and browser'), tx('Reads what is on your screen, drives a browser (open, click, type, read pages)'), tx('“Ultron, what is on my screen?”')],
  [tx('System'), tx('Live CPU, memory, graphics and app usage; a full system check scored in percent'), tx('“Ultron, system check please”')],
  [tx('Memory'), tx('Remembers facts you tell it, recalls or forgets them'), tx('“Ultron, remember I live in Pune”')],
  [tx('Itself'), tx('Runs its own regression tests, checks the health of your PC, and restarts itself'), tx('“Ultron, run a self test”')],
  [tx('Security'), tx('Bug-bounty recon on programs you are authorized for, with findings and a report'), tx('“Ultron, start a bug bounty on example.com”')],
  [tx('Your voice'), tx('Answers only your voice once it has learned it. Reset it any time in Settings'), tx('“Ultron, learn my voice” · “forget my voice”')],
];

/** Translated text where **bold** and [[key]] can sit anywhere in the sentence. */
function Rich({ s }: { s: string }) {
  return (
    <>
      {tx(s)
        .split(/(\*\*.+?\*\*|\[\[.+?\]\])/)
        .map((part, i) =>
          part.startsWith('**') ? <b key={i}>{part.slice(2, -2)}</b> : part.startsWith('[[') ? <kbd key={i}>{part.slice(2, -2)}</kbd> : part,
        )}
    </>
  );
}

export function UltronTour({ start, onClose }: { start: number; onClose: () => void }) {
  const [step, setStep] = useState(start);
  const [voice, setVoice] = useState<Voice>(null);
  useEffect(() => {
    fetch('/v1/ultron/voice', { headers: authHeaders() })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => d && setVoice(d))
      .catch(() => undefined);
  }, []);
  const steps = [tx('Welcome'), tx('Talking'), tx('What I can do'), tx('Your screen'), tx('Your voice'), tx('Ready')];
  const last = step === steps.length - 1;
  // Skipping or finishing without a voiceprint still asks for one (it's what keeps
  // Ultron from obeying its own voice, videos and other people). "Later" on that step closes.
  const close = () => (voice && !voice.enrolled && step !== VOICE ? setStep(VOICE) : onClose());
  return (
    <div className="jv-scrim jv-tour-scrim">
      <section className="jv-panel jv-tour" role="dialog" aria-modal="true" aria-label={tx('Setup: {name}', { name: steps[step] })}>
        <div className="jv-tour-dots" aria-hidden>
          {steps.map((s, i) => <span key={s} className={i === step ? 'on' : i < step ? 'done' : ''} />)}
        </div>
        <small className="jv-tour-count">{tx('Step {n} of {total} · {name}', { n: step + 1, total: steps.length, name: steps[step] })}</small>
        {step === 0 && (
          <>
            <h2>{tx('I’m Ultron')}</h2>
            <p>{tx('Your assistant on this PC. I answer questions, run your PC, read your mail, set reminders and check on your system, all by voice.')}</p>
            <p>{tx('This quick setup shows you around and learns your voice, so I only take orders from you. It takes about a minute.')}</p>
          </>
        )}
        {step === 1 && (
          <>
            <h2>{tx('Talking to me')}</h2>
            <ul>
              <li><Rich s='Start with **“Ultron”**, then ask. For a minute after I answer, just keep talking.' /></li>
              <li><Rich s='Press [[Space]], click the orb, or toggle **Hands-free** to listen without pressing a button.' /></li>
              <li><Rich s='Talk over me, or say **“stop”**, to cut me off.' /></li>
              <li>{tx('Prefer typing? Use the box at the bottom.')}</li>
              <li><Rich s='Anything that sends, deletes, pays or posts waits for your **“yes”**.' /></li>
            </ul>
          </>
        )}
        {step === 2 && (
          <>
            <h2>{tx('What I can do')}</h2>
            <dl className="jv-skills">
              {skills().map(([name, what, ex]) => (
                <div key={name}>
                  <dt>{name}</dt>
                  <dd>{what}<small>{ex}</small></dd>
                </div>
              ))}
            </dl>
          </>
        )}
        {step === 3 && (
          <>
            <h2>{tx('Your screen')}</h2>
            <ul>
              <li><Rich s='**Left:** the transcript of what we said.' /></li>
              <li><Rich s='**Right:** System (CPU, memory, graphics, brain speed), Now (what I’m doing) and Self test.' /></li>
              <li>{tx('Click a card’s title to fold it away.')}</li>
              <li><Rich s='**Top right:** everything I did, and Settings. Settings can reset your voice and replay this tour.' /></li>
            </ul>
          </>
        )}
        {step === VOICE && <VoiceSetup voice={voice} setVoice={setVoice} />}
        {last && (
          <>
            <h2>{tx('You’re set')}</h2>
            <p>{tx('Try saying:')}</p>
            <ul>
              <li>{tx('“Ultron, what’s the weather?”')}</li>
              <li>{tx('“Ultron, system check please.”')}</li>
              <li>{tx('“Ultron, remind me in ten minutes to stretch.”')}</li>
            </ul>
            <p><Rich s='Press [[Space]] or turn on **Hands-free** below the orb to start listening.' /></p>
          </>
        )}
        <footer className="jv-tour-foot">
          {!last && <button className="jv-reset" onClick={step === VOICE ? onClose : close}>{step === VOICE ? tx('Later') : tx('Skip setup')}</button>}
          <span />
          {step > 0 && <button className="jv-reset" onClick={() => setStep(step - 1)}>{tx('Back')}</button>}
          <button className="jv-reset jv-go" onClick={() => (last ? close() : setStep(step + 1))} autoFocus>
            {last ? tx('Finish') : tx('Next')}
          </button>
        </footer>
      </section>
    </div>
  );
}

function VoiceSetup({ voice, setVoice }: { voice: Voice; setVoice: (v: Voice) => void }) {
  const lines = voice?.lines ?? [];
  const enrolled = !!voice?.enrolled;
  const setEnrolled = (e: boolean) => setVoice({ lines, enrolled: e });
  const [clips, setClips] = useState<(Clip | null)[]>([null, null, null]);
  const [rec, setRec] = useState<number | null>(null); // line being recorded
  const [secs, setSecs] = useState(0);
  const [status, setStatus] = useState('');
  const recRef = useRef<{ r: MediaRecorder; stream: MediaStream; t0: number; timer: number } | null>(null);

  useEffect(() => () => recRef.current?.stream.getTracks().forEach((t) => t.stop()), []);

  const stop = () => recRef.current?.r.state === 'recording' && recRef.current.r.stop();

  const record = async (i: number) => {
    if (rec !== null) return stop();
    setStatus('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      const r = new MediaRecorder(stream);
      const parts: Blob[] = [];
      r.ondataavailable = (e) => e.data.size && parts.push(e.data);
      const t0 = performance.now();
      r.onstop = () => {
        clearInterval(recRef.current?.timer);
        stream.getTracks().forEach((t) => t.stop());
        const s = (performance.now() - t0) / 1000;
        recRef.current = null;
        setRec(null);
        if (s < 1.5) return setStatus(tx('That was too short. Press record, read the whole sentence, then stop.'));
        setClips((c) => c.map((x, j) => (j === i ? { blob: new Blob(parts, { type: r.mimeType }), secs: s } : x)));
      };
      r.start();
      const timer = window.setInterval(() => {
        const ms = performance.now() - t0;
        setSecs(ms / 1000);
        if (ms > MAX_MS) r.stop();
      }, 100);
      recRef.current = { r, stream, t0, timer };
      setSecs(0);
      setRec(i);
    } catch (e) {
      setStatus(tx('Microphone unavailable: {why}', { why: (e as Error).message }));
    }
  };

  const save = async () => {
    const form = new FormData();
    clips.forEach((c, i) => c && form.append(`clip${i}`, c.blob, `clip${i}.webm`));
    setStatus(tx('Learning your voice…'));
    try {
      const r = await fetch('/v1/ultron/voice', { method: 'POST', headers: authHeaders(), body: form });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(d.detail || `error ${r.status}`);
      setEnrolled(true);
      setClips([null, null, null]);
      setStatus(tx('Done. From now on I only take orders from your voice.'));
    } catch (e) {
      setStatus(tx('Couldn’t save it: {why}', { why: (e as Error).message }));
    }
  };

  const forget = async () => {
    await fetch('/v1/ultron/voice', { method: 'DELETE', headers: authHeaders() }).catch(() => undefined);
    setEnrolled(false);
    setStatus(tx('Forgotten. I answer any voice until you record again.'));
  };

  const next = clips.findIndex((c) => !c);
  return (
    <>
      <h2>{tx('Your voice')}</h2>
      <p>
        {enrolled
          ? tx('I already know your voice. Record again to replace it.')
          : tx('Read each sentence out loud in your normal voice. I use them to tell you apart from my own voice, videos and other people.')}
      </p>
      <ol className="jv-voice">
        {(lines.length ? lines : ['…', '…', '…']).map((line, i) => (
          <li key={i} className={rec === i ? 'rec' : clips[i] ? 'ok' : i === next ? 'next' : ''}>
            <span className="jv-voice-line">“{line}”</span>
            <button
              className="jv-icon"
              onClick={() => void record(i)}
              disabled={!lines.length || (rec !== null && rec !== i)}
              aria-label={rec === i ? tx('Stop recording') : clips[i] ? tx('Record again') : tx('Record')}
            >
              {rec === i ? <Square size={16} /> : clips[i] ? <Check size={16} /> : <Mic size={16} />}
            </button>
            {rec === i && <small className="jv-voice-rec">{tx('● Recording {s} s · click to stop', { s: secs.toFixed(1) })}</small>}
          </li>
        ))}
      </ol>
      <div className="jv-voice-actions">
        <button className="jv-reset jv-go" onClick={() => void save()} disabled={next !== -1 || rec !== null}>
          {tx('Save as my voice')}
        </button>
        {enrolled && <button className="jv-reset" onClick={() => void forget()}>{tx('Reset my voice')}</button>}
      </div>
      <p className="jv-voice-status" role="status">{status}</p>
    </>
  );
}
