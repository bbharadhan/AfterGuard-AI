import { useEffect, useState } from 'react';

import { incidentsApi } from '../../api/client.js';
import EvidencePanel from './EvidencePanel.jsx';
import AiAssistancePanel from './AiAssistancePanel.jsx';
import TransactionComplaintDraft from './TransactionComplaintDraft.jsx';
import UnexpectedCreditDraft from './UnexpectedCreditDraft.jsx';

const typeLabels = {
  account_compromise: 'Email or online account compromise',
  suspicious_application: 'Suspicious application installation',
  unauthorized_transaction: 'Unauthorized financial transaction',
  unexpected_credit: 'Unexpected money received',
  spam_call: 'Spam or suspicious call',
  spam_message: 'Spam or threatening message',
};

function humanize(value) {
  if (value === null || value === undefined || value === '') return 'Not provided';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  if (Array.isArray(value)) return value.map(humanize).join(', ');
  return String(value).replaceAll('_', ' ');
}

export default function IncidentDetail({ incident, onEdit, onBack }) {
  const [plan, setPlan] = useState(null);
  const [planError, setPlanError] = useState('');
  const [savingAction, setSavingAction] = useState('');

  useEffect(() => {
    let active = true;
    setPlan(null);
    setPlanError('');
    incidentsApi.recoveryPlan(incident.id)
      .then((result) => { if (active) setPlan(result); })
      .catch((error) => { if (active) setPlanError(error.message); });
    return () => { active = false; };
  }, [incident.id]);

  async function updateAction(actionKey, status) {
    setSavingAction(actionKey);
    setPlanError('');
    try {
      setPlan(await incidentsApi.updateRecoveryAction(incident.id, actionKey, status));
    } catch (error) {
      setPlanError(error.message);
    } finally {
      setSavingAction('');
    }
  }

  function chooseGuidedAction(action) {
    const question = action.key === 'account_review_deactivation'
      ? 'Do you want to review the official deactivation settings for this social-media account?'
      : 'Do you want to block this contact using your phone or messaging app settings?';
    if (window.confirm(`${question}\n\nAfterGuard will open the guidance and mark this action as in progress. It cannot perform or verify the action.`)) {
      updateAction(action.key, 'in_progress');
    }
  }

  const detailRows = Object.entries(incident.details)
    .filter(([key, value]) => !['notes', 'alert_message', 'message_text', 'caller_claim'].includes(key) && value !== null && value !== '')
    .map(([key, value]) => [key.replaceAll('_', ' '), humanize(value)]);

  return (
    <section className="workspace-card" aria-labelledby="incident-detail-title">
      <div className="workspace-heading">
        <div>
          <p className="eyebrow">Incident record</p>
          <h1 id="incident-detail-title">{incident.summary}</h1>
          <p className="detail-type">{typeLabels[incident.incident_type]}</p>
        </div>
        <div className="form-actions compact-actions">
          <button className="primary-button small-button" onClick={onEdit} type="button">Edit details</button>
          <button className="quiet-button" onClick={onBack} type="button">Back</button>
        </div>
      </div>
      <dl className="detail-grid">
        <div><dt>Noticed</dt><dd>{incident.occurred_at ? new Date(incident.occurred_at).toLocaleString() : 'Not provided'}</dd></div>
        <div><dt>Added</dt><dd>{new Date(incident.created_at).toLocaleString()}</dd></div>
        {detailRows.map(([label, value]) => (
          <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
        ))}
      </dl>
      {incident.details.notes && (
        <div className="notes-panel">
          <h2>Notes</h2>
          <p>{incident.details.notes}</p>
        </div>
      )}
      {incident.details.alert_message && (
        <section className="notes-panel" aria-labelledby="alert-message-title">
          <h2 id="alert-message-title">Pasted security alert</h2>
          <pre className="incident-message-text">{incident.details.alert_message}</pre>
          <p className="field-help">This private incident text is not sent to AI assistance. Do not follow links or share codes contained in it.</p>
        </section>
      )}
      {incident.details.caller_claim && (
        <section className="notes-panel" aria-labelledby="caller-claim-title">
          <h2 id="caller-claim-title">What the caller said</h2>
          <pre className="incident-message-text">{incident.details.caller_claim}</pre>
          <p className="field-help">This private incident text is not sent to AI assistance.</p>
        </section>
      )}
      {incident.details.message_text && (
        <section className="notes-panel" aria-labelledby="message-text-title">
          <h2 id="message-text-title">Pasted message</h2>
          <pre className="incident-message-text">{incident.details.message_text}</pre>
          <p className="field-help">This private incident text is not sent to AI assistance. Do not follow links or share codes contained in it.</p>
        </section>
      )}
      <section className="recovery-section" aria-labelledby="recovery-title">
        <div className="recovery-heading">
          <div>
            <p className="eyebrow">Guided next steps</p>
            <h2 id="recovery-title">Recovery plan</h2>
          </div>
          {plan && <span className="record-count">{plan.actions.filter((action) => action.status === 'completed').length} of {plan.actions.length} completed</span>}
        </div>
        <p className="recovery-disclaimer">These are suggestions for you to carry out. AfterGuard does not access accounts, scan devices, contact providers, or reverse transactions.</p>
        {planError && <p className="workspace-error" role="alert">{planError}</p>}
        {!plan && !planError && <p className="empty-state" role="status">Loading recovery guidance…</p>}
        {plan && <ol className="recovery-list">
          {plan.actions.map((action) => (
            <li className="recovery-action" key={action.key}>
              <div className="recovery-action-title">
                <span className="priority-label">Priority {action.priority}</span>
                <h3>{action.title}</h3>
              </div>
              <p>{action.description}</p>
              <p className="recovery-rationale">{action.rationale}</p>
              {((action.key === 'spam_call_block_contact' || action.key === 'spam_message_block_contact')
                || (action.key === 'account_review_deactivation' && incident.details.account_category === 'social_media')) && (
                <button className="quiet-button small-button" disabled={savingAction === action.key} onClick={() => chooseGuidedAction(action)} type="button">
                  {action.key === 'account_review_deactivation' ? 'Review deactivation settings' : 'I want to block this contact'}
                </button>
              )}
              <div className="guidance-sources">
                {action.sources.map((source) => (
                  <div key={source.key}>
                    <a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
                    <span>{source.publisher} · {source.scope} · reviewed {source.reviewed_on}</span>
                  </div>
                ))}
              </div>
              <label className="progress-control">
                Progress
                <select
                  aria-label={`${action.title} progress`}
                  disabled={savingAction === action.key}
                  value={action.status}
                  onChange={(event) => updateAction(action.key, event.target.value)}
                >
                  <option value="not_started">Not started</option>
                  <option value="in_progress">In progress</option>
                  <option value="completed">Completed</option>
                  <option value="not_applicable">Not applicable</option>
                </select>
              </label>
            </li>
          ))}
        </ol>}
      </section>
      {incident.incident_type === 'unauthorized_transaction' && <TransactionComplaintDraft incident={incident} />}
      {incident.incident_type === 'unexpected_credit' && <UnexpectedCreditDraft incident={incident} />}
      <AiAssistancePanel incidentId={incident.id} />
      <EvidencePanel incidentId={incident.id} incidentType={incident.incident_type} />
      <p className="privacy-reminder">Keep passwords, verification codes, and full payment details out of incident notes.</p>
    </section>
  );
}
