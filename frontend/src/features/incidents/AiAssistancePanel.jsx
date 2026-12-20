import { useEffect, useRef, useState } from 'react';

import { aiApi } from '../../api/client.js';

export default function AiAssistancePanel({ incidentId }) {
  const recognitionRef = useRef(null);
  const voiceTimeoutRef = useRef(null);
  const [question, setQuestion] = useState('');
  const [configuration, setConfiguration] = useState(null);
  const [configError, setConfigError] = useState('');
  const [consented, setConsented] = useState(false);
  const [voiceConsent, setVoiceConsent] = useState(false);
  const [listening, setListening] = useState(false);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const voiceSupported = typeof window !== 'undefined'
    && Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);

  useEffect(() => {
    let active = true;
    aiApi.config()
      .then((value) => { if (active) setConfiguration(value); })
      .catch((configErrorValue) => { if (active) setConfigError(configErrorValue.message); });
    return () => {
      active = false;
      recognitionRef.current?.abort();
      recognitionRef.current = null;
      window.clearTimeout(voiceTimeoutRef.current);
    };
  }, []);

  useEffect(() => {
    recognitionRef.current?.abort();
    recognitionRef.current = null;
    window.clearTimeout(voiceTimeoutRef.current);
    voiceTimeoutRef.current = null;
    setListening(false);
    setConsented(false);
    setVoiceConsent(false);
    setQuestion('');
    setResult(null);
    setError('');
  }, [incidentId]);

  async function analyze() {
    setBusy(true);
    setError('');
    setResult(null);
    try {
      setResult(await aiApi.requestAssistance(incidentId, question.trim(), true));
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  function startVoiceInput() {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!voiceConsent || !Recognition) return;
    const recognition = new Recognition();
    recognition.lang = navigator.language || 'en-US';
    recognition.interimResults = false;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      if (recognitionRef.current !== recognition) return;
      const transcript = Array.from(event.results)
        .map((result) => result[0]?.transcript || '')
        .join(' ')
        .trim();
      if (transcript) {
        setQuestion((current) => `${current}${current.trim() ? '\n' : ''}${transcript}`.slice(0, 1000));
        setConsented(false);
        setResult(null);
      }
    };
    recognition.onerror = () => {
      if (recognitionRef.current !== recognition) return;
      setError('Voice input stopped. Try again or type your question.');
      setListening(false);
      window.clearTimeout(voiceTimeoutRef.current);
      voiceTimeoutRef.current = null;
      recognitionRef.current = null;
    };
    recognition.onend = () => {
      window.clearTimeout(voiceTimeoutRef.current);
      voiceTimeoutRef.current = null;
      setListening(false);
      if (recognitionRef.current === recognition) recognitionRef.current = null;
    };
    recognitionRef.current = recognition;
    setError('');
    setListening(true);
    try {
      recognition.start();
      voiceTimeoutRef.current = window.setTimeout(() => recognition.stop(), 30_000);
    } catch {
      setListening(false);
      recognitionRef.current = null;
      setError('Voice input could not start. Try again or type your question.');
    }
  }

  function stopVoiceInput() {
    recognitionRef.current?.stop();
  }

  return (
    <section className="ai-section" aria-labelledby="ai-assistance-title">
      <div className="recovery-heading">
        <div>
          <p className="eyebrow">Optional analysis</p>
          <h2 id="ai-assistance-title">AI assistance</h2>
        </div>
      </div>
      <p className="ai-description">Get a plain-language summary, possible exposure areas, follow-up questions, and relevant steps from AfterGuard's official guidance catalogue. AI output can be wrong and is not a confirmed finding.</p>
      <label className="field-group ai-question-label">
        Ask a question <span className="optional-label">Optional</span>
        <textarea
          aria-label="Ask an AI question"
          maxLength="1000"
          placeholder="For example, what should I secure first? Don't include passwords, codes, or full payment numbers."
          value={question}
          onChange={(event) => {
            setQuestion(event.target.value);
            setConsented(false);
            setResult(null);
          }}
        />
      </label>
      {voiceSupported ? (
        <div className="voice-input">
          <p>Voice input uses your browser's speech recognition for one short message (up to 30 seconds). Depending on your browser, audio may be sent to its speech service. The transcript is added here and is not sent to AfterGuard's AI until you separately consent and request analysis.</p>
          <label className="ai-consent">
            <input
              type="checkbox"
              checked={voiceConsent}
              disabled={listening}
              onChange={(event) => setVoiceConsent(event.target.checked)}
            />
            <span>I agree to let my browser's speech recognition process audio while I use voice input.</span>
          </label>
          {listening ? (
            <button className="quiet-button" onClick={stopVoiceInput} type="button">Stop listening</button>
          ) : (
            <button className="quiet-button" disabled={!voiceConsent} onClick={startVoiceInput} type="button">Use voice input</button>
          )}
        </div>
      ) : (
        <p className="field-help voice-unavailable">Voice input is not supported in this browser. You can type your question.</p>
      )}
      {configError && <p className="workspace-error" role="alert">{configError}</p>}
      {configuration && !configuration.configured && (
        <p className="empty-state">AI assistance is unavailable until an administrator configures an AI provider. No sample or mock analysis is shown.</p>
      )}
      {configuration?.configured && (
        <>
          <div className="ai-privacy-notice">
            <strong>What will be sent</strong>
          <p>Incident type, allowlisted structured observations, occurrence time, recovery-step status, and the question typed here or transcribed from voice input will be sent to the configured model provider. Account identifiers, alert/message/call text, bank names, sender IDs, incident title, notes, app name, evidence metadata, and uploaded evidence are excluded. Do not put identifying details or copied incident text in your question. The provider's data handling policy applies.</p>
          </div>
          <label className="ai-consent">
            <input
              type="checkbox"
              checked={consented}
              onChange={(event) => setConsented(event.target.checked)}
            />
            <span>I agree to send those incident details to the configured AI provider for this request.</span>
          </label>
          <button className="primary-button small-button" disabled={!consented || busy || listening} onClick={analyze} type="button">
            {busy ? 'Preparing assistance…' : 'Analyze this incident'}
          </button>
        </>
      )}
      {error && <p className="workspace-error" role="alert">{error}</p>}
      {result && (
        <div className="ai-result" aria-live="polite">
          <p className="ai-generated-label">AI-generated · verify details and guidance</p>
          <h3>Answer and next steps</h3>
          <p>{result.answer}</p>
          <h3>Incident summary</h3>
          <p>{result.summary}</p>
          {result.potential_exposures.length > 0 && <>
            <h3>Potential exposure areas</h3>
            <ul>{result.potential_exposures.map((item) => (
              <li key={item.key}><strong>{item.label}</strong><span>{item.explanation}</span></li>
            ))}</ul>
          </>}
          {result.follow_up_questions.length > 0 && <>
            <h3>Questions to consider</h3>
            <ul>{result.follow_up_questions.map((item, index) => <li key={`${index}-${item.question}`}>{item.question}</li>)}</ul>
          </>}
          {result.suggested_actions.length > 0 && <>
            <h3>Relevant recovery steps</h3>
            <ol>{result.suggested_actions.map((action) => (
              <li key={action.key}>
                <strong>Priority {action.priority}: {action.title} · {action.status.replaceAll('_', ' ')}</strong>
                <span>{action.reason}</span>
                {action.sources.map((source) => (
                  <a key={source.key} href={source.url} target="_blank" rel="noreferrer">
                    {source.title} · {source.scope}
                  </a>
                ))}
              </li>
            ))}</ol>
          </>}
          <p className="ai-footer">This is a possible interpretation of the information provided. AfterGuard did not verify the incident or perform any recovery action.</p>
        </div>
      )}
    </section>
  );
}
