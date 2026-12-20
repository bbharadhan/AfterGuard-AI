import { useCallback, useEffect, useState } from 'react';

import { authApi, incidentsApi } from './api/client.js';
import AuthScreen from './features/auth/AuthScreen.jsx';
import IncidentDetail from './features/incidents/IncidentDetail.jsx';
import IncidentForm from './features/incidents/IncidentForm.jsx';

const incidentTypes = [
  {
    number: '01',
    id: 'account_compromise',
    title: 'Email or account compromise',
    detail: 'Someone may have accessed an email, social, or other online account.',
  },
  {
    number: '02',
    id: 'suspicious_application',
    title: 'Suspicious app installation',
    detail: 'An unfamiliar application or APK may have been installed on a device.',
  },
  {
    number: '03',
    id: 'unauthorized_transaction',
    title: 'Unauthorized transaction',
    detail: 'Report an unfamiliar payment and follow the provider and regulator steps.',
  },
  {
    number: '04',
    id: 'unexpected_credit',
    title: 'Unexpected money received',
    detail: 'Report an unfamiliar credit and get safe steps from the bank that received it.',
  },
  {
    number: '05',
    id: 'spam_call',
    title: 'Spam or suspicious call',
    detail: 'Record unwanted calls, impersonation, or threatening calls.',
  },
  {
    number: '06',
    id: 'spam_message',
    title: 'Spam or threatening message',
    detail: 'Keep SMS, email, WhatsApp, or social messages and get reporting steps.',
  },
];

const incidentTitles = {
  account_compromise: 'Email or account compromise',
  suspicious_application: 'Suspicious app installation',
  unauthorized_transaction: 'Unauthorized transaction',
  unexpected_credit: 'Unexpected money received',
  spam_call: 'Spam or suspicious call',
  spam_message: 'Spam or threatening message',
};

export default function App() {
  const [account, setAccount] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [registrationEnabled, setRegistrationEnabled] = useState(false);
  const [authError, setAuthError] = useState('');
  const [incidents, setIncidents] = useState([]);
  const [workspaceError, setWorkspaceError] = useState('');
  const [view, setView] = useState({ type: 'list' });

  useEffect(() => {
    let active = true;
    Promise.allSettled([authApi.config(), authApi.current()])
      .then(([configResult, accountResult]) => {
        if (!active) return;
        if (configResult.status === 'fulfilled') {
          setRegistrationEnabled(configResult.value.registration_enabled);
        } else {
          setAuthError(configResult.reason.message);
        }
        if (accountResult.status === 'fulfilled') {
          setAccount(accountResult.value);
        } else if (accountResult.reason.status !== 401) {
          setAuthError(accountResult.reason.message);
        }
        setAuthChecked(true);
      });
    return () => { active = false; };
  }, []);

  const loadIncidents = useCallback(async () => {
    try {
      const records = await incidentsApi.list();
      setIncidents(records);
      setWorkspaceError('');
    } catch (error) {
      if (error.status === 401) setAccount(null);
      else setWorkspaceError(error.message);
    }
  }, []);

  useEffect(() => {
    if (account) loadIncidents();
  }, [account, loadIncidents]);

  async function authenticate({ mode, email, password }) {
    const credentials = { email, password };
    const currentAccount = mode === 'register'
      ? await authApi.register(credentials)
      : await authApi.login(credentials);
    setAuthError('');
    setAccount(currentAccount);
    setView({ type: 'list' });
  }

  async function logout() {
    try {
      await authApi.logout();
      setAccount(null);
      setIncidents([]);
      setView({ type: 'list' });
      setWorkspaceError('');
    } catch (error) {
      setWorkspaceError(error.message);
    }
  }

  async function saveNewIncident(payload, transactionImage) {
    const created = await incidentsApi.create(payload);
    let uploadError = '';
    if (transactionImage) {
      try {
        await incidentsApi.uploadEvidence(created.id, transactionImage, { category: 'screenshot', label: 'Transaction screenshot' });
      } catch (error) {
        uploadError = `The incident was saved, but the screenshot could not be attached: ${error.message} Add it from the Evidence section.`;
      }
    }
    await loadIncidents();
    setView({ type: 'detail', incident: created });
    if (uploadError) setWorkspaceError(uploadError);
  }

  async function saveIncidentUpdate(payload, transactionImage) {
    const updated = await incidentsApi.update(view.incident.id, payload);
    let uploadError = '';
    if (transactionImage) {
      try {
        await incidentsApi.uploadEvidence(updated.id, transactionImage, { category: 'screenshot', label: 'Transaction screenshot' });
      } catch (error) {
        uploadError = `Your updates were saved, but the screenshot could not be attached: ${error.message} Add it from the Evidence section.`;
      }
    }
    await loadIncidents();
    setView({ type: 'detail', incident: updated });
    if (uploadError) setWorkspaceError(uploadError);
  }

  if (!authChecked) {
    return <main className="loading-screen"><span className="loading-mark">A</span><p>Opening your private workspace…</p></main>;
  }

  if (!account) return <AuthScreen onAuthenticate={authenticate} registrationEnabled={registrationEnabled} serviceError={authError} />;

  return (
    <main className="workspace-shell">
      <header className="topbar workspace-topbar">
        <a className="brand" href="/" aria-label="AfterGuard AI home">
          <span className="brand-mark" aria-hidden="true">A</span>
          <span>AfterGuard <span className="brand-light">AI</span></span>
        </a>
        <div className="account-menu">
          <span className="account-email">{account.email}</span>
          <button className="quiet-button" onClick={logout} type="button">Sign out</button>
        </div>
      </header>

      {workspaceError && <p className="workspace-error" role="alert">{workspaceError}</p>}

      {view.type === 'form' && (
        <IncidentForm
          key={`new-${view.incidentType}`}
          onCancel={() => setView({ type: 'list' })}
          onSave={saveNewIncident}
          type={view.incidentType}
        />
      )}

      {view.type === 'edit' && (
        <IncidentForm
          incident={view.incident}
          key={`edit-${view.incident.id}`}
          onCancel={() => setView({ type: 'detail', incident: view.incident })}
          onSave={saveIncidentUpdate}
          type={view.incident.incident_type}
        />
      )}

      {view.type === 'detail' && (
        <IncidentDetail
          incident={view.incident}
          onBack={() => setView({ type: 'list' })}
          onEdit={() => setView({ type: 'edit', incident: view.incident })}
        />
      )}

      {view.type === 'list' && (
        <>
          <section className="workspace-intro">
            <p className="eyebrow">Your response workspace</p>
            <h1>Take it one step<br />at a time.</h1>
            <p>Record what you noticed. You can review and update your incident details whenever you need.</p>
          </section>

          <section className="workspace-card" aria-labelledby="new-incident-title">
            <div className="workspace-heading">
              <div>
                <p className="eyebrow">Start with the situation</p>
                <h2 id="new-incident-title">What are you dealing with?</h2>
              </div>
            </div>
            <div className="incident-list">
              {incidentTypes.map((incident) => (
                <button
                  className="incident-card"
                  key={incident.number}
                  onClick={() => setView({ type: 'form', incidentType: incident.id })}
                  type="button"
                >
                  <span className="incident-number">{incident.number}</span>
                  <span className="incident-text">
                    <span className="incident-title">{incident.title}</span>
                    <span className="incident-detail">{incident.detail}</span>
                  </span>
                  <span className="incident-arrow" aria-hidden="true">↗</span>
                </button>
              ))}
            </div>
          </section>

          <section className="records-section" aria-labelledby="records-title">
            <div className="records-heading">
              <div>
                <p className="eyebrow">Your saved records</p>
                <h2 id="records-title">Incidents</h2>
              </div>
              <span className="record-count">{incidents.length} {incidents.length === 1 ? 'record' : 'records'}</span>
            </div>
            {incidents.length === 0 ? (
              <p className="empty-state">Your saved incidents will appear here.</p>
            ) : (
              <div className="saved-incident-list">
                {incidents.map((incident) => (
                  <button className="saved-incident" key={incident.id} onClick={() => setView({ type: 'detail', incident })} type="button">
                    <span className="saved-incident-mark" aria-hidden="true">↗</span>
                    <span className="saved-incident-text">
                      <span className="incident-title">{incident.summary}</span>
                      <span className="incident-detail">{incidentTitles[incident.incident_type]} · {new Date(incident.created_at).toLocaleDateString()}</span>
                    </span>
                    <span className="incident-arrow" aria-hidden="true">→</span>
                  </button>
                ))}
              </div>
            )}
          </section>
          <footer className="reassurance workspace-reassurance">
            <span className="reassurance-icon" aria-hidden="true">i</span>
            <p>AfterGuard helps you plan your response. It can’t access your accounts, scan your device, or reverse transactions for you.</p>
          </footer>
        </>
      )}
    </main>
  );
}
