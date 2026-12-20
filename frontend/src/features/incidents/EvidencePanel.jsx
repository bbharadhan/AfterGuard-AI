import { useEffect, useState } from 'react';

import { incidentsApi } from '../../api/client.js';

const categories = [
  ['screenshot', 'Screenshot'],
  ['email', 'Email'],
  ['transaction_record', 'Transaction record'],
  ['device_record', 'Device record'],
  ['other', 'Other'],
];

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function EvidencePanel({ incidentId, incidentType }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function loadEvidence() {
    setLoading(true);
    try {
      setItems(await incidentsApi.evidence(incidentId));
      setError('');
    } catch (loadError) {
      setError(loadError.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;
    incidentsApi.evidence(incidentId)
      .then((result) => { if (active) setItems(result); })
      .catch((loadError) => { if (active) setError(loadError.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [incidentId]);

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const file = form.elements.namedItem('file').files?.[0];
    if (!file || typeof file === 'string' || !file.name || !file.size) {
      setError('Choose a file to organize.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError('Files must be 10 MB or smaller.');
      return;
    }

    setBusy(true);
    setError('');
    try {
      await incidentsApi.uploadEvidence(incidentId, file, {
        category: form.elements.namedItem('category').value,
        label: form.elements.namedItem('label').value,
        note: form.elements.namedItem('note').value,
      });
      form.reset();
      await loadEvidence();
    } catch (uploadError) {
      setError(uploadError.message);
    } finally {
      setBusy(false);
    }
  }

  async function download(item) {
    setError('');
    try {
      const blob = await incidentsApi.downloadEvidence(incidentId, item.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = item.original_filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (downloadError) {
      setError(downloadError.message);
    }
  }

  return (
    <section className="evidence-section" aria-labelledby="evidence-title">
      <div className="recovery-heading">
        <div>
          <p className="eyebrow">Incident records</p>
          <h2 id="evidence-title">Evidence</h2>
        </div>
        <span className="record-count">{items.length} {items.length === 1 ? 'file' : 'files'}</span>
      </div>
      <p className="evidence-caution">Attach a screenshot of a transaction, account warning, call log, or message here. You can also add an original email (.eml) or transaction record. Files stay with this incident and are not sent to AI. Do not upload passwords, one-time codes, or full payment credentials. APKs, archives, and executable files are not accepted.</p>
      {error && <p className="workspace-error" role="alert">{error}</p>}
      <form className="evidence-form" onSubmit={submit}>
        <label className="field-group">
          File
          <input aria-label="Evidence file" name="file" type="file" accept=".png,.jpg,.jpeg,.webp,.pdf,.txt,.csv,.eml" required />
          <span className="field-help">PNG, JPG, WebP, PDF, TXT, CSV, or EML · up to 10 MB</span>
        </label>
        <label className="field-group">
          Category
          <select aria-label="Evidence category" name="category" defaultValue={incidentType ? 'screenshot' : 'other'}>
            {categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label className="field-group">
          Label <span className="optional-label">Optional</span>
          <input aria-label="Evidence label" name="label" maxLength="120" placeholder="For example, first alert" />
        </label>
        <label className="field-group">
          Note <span className="optional-label">Optional</span>
          <textarea aria-label="Evidence note" name="note" maxLength="400" placeholder="Brief context; do not include credentials." />
        </label>
        <button className="primary-button small-button" disabled={busy} type="submit">
          {busy ? 'Saving file…' : 'Add evidence'}
        </button>
      </form>
      {loading ? <p className="empty-state" role="status">Loading evidence…</p> : items.length === 0 ? (
        <p className="empty-state">Evidence you add to this incident will appear here.</p>
      ) : (
        <ul className="evidence-list">
          {items.map((item) => (
            <li className="evidence-item" key={item.id}>
              <div>
                <strong>{item.label || item.original_filename}</strong>
                <span>{item.category.replaceAll('_', ' ')} · {formatSize(item.size_bytes)} · {new Date(item.created_at).toLocaleString()}</span>
                {item.note && <p>{item.note}</p>}
              </div>
              <button className="quiet-button" onClick={() => download(item)} type="button">Download</button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
