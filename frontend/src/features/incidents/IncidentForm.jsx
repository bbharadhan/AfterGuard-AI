import { useState } from 'react';

const accountSignals = [
  ['unexpected_sign_in_alert', 'Unexpected sign-in alert'],
  ['password_reset_notice', 'Password reset notice'],
  ['recovery_info_changed', 'Recovery details changed'],
  ['unrecognized_activity', 'Activity you do not recognize'],
  ['account_access_lost', 'You lost access'],
  ['other', 'Something else'],
];

function selectBoolean(value) {
  if (value === true) return 'yes';
  if (value === false) return 'no';
  return '';
}

function asSelectValue(value) {
  return value === 'yes' ? true : value === 'no' ? false : null;
}

function toLocalDateTime(value) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function buildPayload(type, form) {
  const details = { notes: form.notes.trim() || null };
  if (type === 'account_compromise') {
    details.account_category = form.accountCategory;
    details.signs = form.signs;
    details.still_has_access = asSelectValue(form.stillHasAccess);
    details.account_identifier = form.accountIdentifier.trim() || null;
    details.account_provider = form.accountProvider.trim() || null;
    details.alert_message = form.alertMessage.trim() || null;
  } else if (type === 'suspicious_application') {
    details.source = form.source;
    details.app_name = form.appName.trim() || null;
    details.still_installed = asSelectValue(form.stillInstalled);
    details.granted_sms_or_accessibility_access = asSelectValue(form.grantedAccess);
  } else if (type === 'unauthorized_transaction') {
    details.payment_channel = form.paymentChannel;
    details.status = form.transactionStatus;
    details.contacted_financial_provider = asSelectValue(form.contactedProvider);
    details.sending_bank = form.sendingBank.trim() || null;
    details.receiving_bank = form.receivingBank.trim() || null;
  } else if (type === 'unexpected_credit') {
    details.payment_channel = form.paymentChannel;
    details.receiving_bank = form.receivingBank.trim() || null;
    details.sender_details = form.senderDetails.trim() || null;
  } else if (type === 'spam_call') {
    details.caller_identifier = form.callerIdentifier.trim() || null;
    details.caller_claim = form.callerClaim.trim() || null;
    details.is_threatening = asSelectValue(form.isThreatening);
  } else {
    details.channel = form.messageChannel;
    details.sender_identifier = form.senderIdentifier.trim() || null;
    details.message_text = form.messageText.trim() || null;
    details.is_threatening = asSelectValue(form.isThreatening);
  }

  return {
    incident_type: type,
    summary: form.summary.trim(),
    occurred_at: form.occurredAt ? new Date(form.occurredAt).toISOString() : null,
    details,
  };
}

function initialForm(type, incident) {
  const details = incident?.details || {};
  return {
    summary: incident?.summary || '',
    occurredAt: toLocalDateTime(incident?.occurred_at),
    accountCategory: details.account_category || 'email',
    signs: details.signs || [],
    stillHasAccess: selectBoolean(details.still_has_access),
    accountIdentifier: details.account_identifier || '',
    accountProvider: details.account_provider || '',
    alertMessage: details.alert_message || '',
    source: details.source || 'unknown',
    appName: details.app_name || '',
    stillInstalled: selectBoolean(details.still_installed),
    grantedAccess: selectBoolean(details.granted_sms_or_accessibility_access),
    paymentChannel: details.payment_channel || 'card',
    transactionStatus: details.status || 'unknown',
    contactedProvider: selectBoolean(details.contacted_financial_provider),
    sendingBank: details.sending_bank || '',
    receivingBank: details.receiving_bank || '',
    senderDetails: details.sender_details || '',
    callerIdentifier: details.caller_identifier || '',
    callerClaim: details.caller_claim || '',
    messageChannel: details.channel || 'sms',
    senderIdentifier: details.sender_identifier || '',
    messageText: details.message_text || '',
    isThreatening: selectBoolean(details.is_threatening),
    notes: details.notes || '',
    incidentType: type,
  };
}

function RequiredMark() {
  return <span aria-hidden="true" className="required-mark">*</span>;
}

function BooleanSelect({ id, label, onChange, value }) {
  return (
    <div className="field-group">
      <label htmlFor={id}>{label} <span className="optional-label">Optional</span></label>
      <select id={id} onChange={(event) => onChange(event.target.value)} value={value}>
        <option value="">Not sure</option>
        <option value="yes">Yes</option>
        <option value="no">No</option>
      </select>
    </div>
  );
}

export default function IncidentForm({ type, incident, onCancel, onSave }) {
  const [form, setForm] = useState(() => initialForm(type, incident));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [transactionImage, setTransactionImage] = useState(null);
  const editing = Boolean(incident);
  const typeLabels = {
    account_compromise: 'Email or online account compromise',
    suspicious_application: 'Suspicious application installation',
    unauthorized_transaction: 'Unauthorized financial transaction',
    unexpected_credit: 'Unexpected money received',
    spam_call: 'Spam or suspicious call',
    spam_message: 'Spam or threatening message',
  };

  function update(name, value) {
    setForm((current) => ({ ...current, [name]: value }));
  }

  function toggleSignal(signal) {
    setForm((current) => ({
      ...current,
      signs: current.signs.includes(signal)
        ? current.signs.filter((item) => item !== signal)
        : [...current.signs, signal],
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (type === 'account_compromise' && form.signs.length === 0) {
      setError('Select at least one sign you have noticed.');
      return;
    }
    if (transactionImage && transactionImage.size > 10 * 1024 * 1024) {
      setError('The screenshot must be 10 MB or smaller.');
      return;
    }
    if (transactionImage && !/\.(png|jpe?g|webp)$/i.test(transactionImage.name)) {
      setError('Choose a PNG, JPG, or WebP image.');
      return;
    }
    setBusy(true);
    setError('');
    try {
      await onSave(buildPayload(type, form), transactionImage);
    } catch (saveError) {
      setError(saveError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="workspace-card" aria-labelledby="incident-form-title">
      <div className="workspace-heading">
        <div>
          <p className="eyebrow">{editing ? 'Update your record' : 'New incident'}</p>
          <h1 id="incident-form-title">{typeLabels[type]}</h1>
        </div>
        <button className="quiet-button" onClick={onCancel} type="button">Cancel</button>
      </div>
      <form className="stack-form incident-form" onSubmit={handleSubmit}>
        <div className="field-group">
          <label htmlFor="incident-summary">Short summary <RequiredMark /></label>
          <input id="incident-summary" maxLength={160} minLength={3} onChange={(event) => update('summary', event.target.value)} required value={form.summary} />
          <span className="field-help">Do not include passwords, verification codes, or account or payment numbers.</span>
        </div>
        <div className="field-group">
          <label htmlFor="incident-time">When did you notice it? <span className="optional-label">Optional</span></label>
          <input id="incident-time" onChange={(event) => update('occurredAt', event.target.value)} type="datetime-local" value={form.occurredAt} />
        </div>

        {type === 'account_compromise' && (
          <>
            <div className="field-group">
              <label htmlFor="account-category">Kind of account <RequiredMark /></label>
              <select id="account-category" onChange={(event) => update('accountCategory', event.target.value)} required value={form.accountCategory}>
                <option value="email">Email</option>
                <option value="social_media">Social media</option>
                <option value="cloud">Cloud storage</option>
                <option value="financial">Financial</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="account-provider">Email or social platform <span className="optional-label">Optional</span></label>
              <input id="account-provider" maxLength={120} onChange={(event) => update('accountProvider', event.target.value)} placeholder="For example, Gmail or Instagram" value={form.accountProvider} />
            </div>
            <div className="field-group">
              <label htmlFor="account-identifier">Affected email address or social account <span className="optional-label">Optional</span></label>
              <input id="account-identifier" autoComplete="off" maxLength={254} onChange={(event) => update('accountIdentifier', event.target.value)} value={form.accountIdentifier} />
              <span className="field-help">This stays in your incident record and is not sent to AI assistance.</span>
            </div>
              <fieldset aria-required="true" className="signal-fieldset">
              <legend>What have you noticed? Select all that apply. <RequiredMark /></legend>
              <div className="check-grid">
                {accountSignals.map(([value, label]) => (
                  <label className="check-option" key={value}>
                    <input checked={form.signs.includes(value)} onChange={() => toggleSignal(value)} type="checkbox" />
                    <span>{label}</span>
                  </label>
                ))}
              </div>
            </fieldset>
            <BooleanSelect id="account-access" label="Can you still access the account?" onChange={(value) => update('stillHasAccess', value)} value={form.stillHasAccess} />
            <div className="field-group">
              <label htmlFor="alert-message">Text of the security alert <span className="optional-label">Optional</span></label>
              <textarea id="alert-message" maxLength={4000} onChange={(event) => update('alertMessage', event.target.value)} placeholder="Paste only the relevant alert text." rows={5} value={form.alertMessage} />
              <span className="field-help">Remove passwords, sign-in codes, recovery links, and payment details. This text stays in your record and is not sent to AI. You can attach a screenshot or .eml file under Evidence after saving.</span>
            </div>
          </>
        )}

        {type === 'suspicious_application' && (
          <>
            <div className="field-group">
              <label htmlFor="app-source">Where did the app come from? <RequiredMark /></label>
              <select id="app-source" onChange={(event) => update('source', event.target.value)} required value={form.source}>
                <option value="unknown">Not sure</option>
                <option value="official_app_store">Official app store</option>
                <option value="direct_download">Direct download or APK</option>
                <option value="message_link">A link in a message</option>
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="app-name">App name <span className="optional-label">Optional</span></label>
              <input id="app-name" maxLength={120} onChange={(event) => update('appName', event.target.value)} value={form.appName} />
            </div>
            <BooleanSelect id="app-installed" label="Is it still installed?" onChange={(value) => update('stillInstalled', value)} value={form.stillInstalled} />
            <BooleanSelect id="app-access" label="Did it request SMS or accessibility access?" onChange={(value) => update('grantedAccess', value)} value={form.grantedAccess} />
          </>
        )}

        {type === 'unauthorized_transaction' && (
          <>
            <div className="field-group">
              <label htmlFor="payment-channel">Payment type <RequiredMark /></label>
              <select id="payment-channel" onChange={(event) => update('paymentChannel', event.target.value)} required value={form.paymentChannel}>
                <option value="card">Card</option>
                <option value="bank_transfer">Bank transfer</option>
                <option value="upi">UPI</option>
                <option value="digital_wallet">Digital wallet</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="transaction-status">Transaction status <RequiredMark /></label>
              <select id="transaction-status" onChange={(event) => update('transactionStatus', event.target.value)} required value={form.transactionStatus}>
                <option value="unknown">Not sure</option>
                <option value="pending">Pending</option>
                <option value="completed">Completed</option>
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="sending-bank">Bank or provider that sent the payment <RequiredMark /></label>
              <input id="sending-bank" maxLength={120} onChange={(event) => update('sendingBank', event.target.value)} placeholder="Enter its name, or type Not sure" required value={form.sendingBank} />
            </div>
            <div className="field-group">
              <label htmlFor="receiving-bank">Receiving bank or payee bank <span className="optional-label">If known</span></label>
              <input id="receiving-bank" maxLength={120} onChange={(event) => update('receivingBank', event.target.value)} value={form.receivingBank} />
              <span className="field-help">Your bank can advise how to report it if the receiving bank is unknown. Do not enter account numbers or UPI PINs.</span>
            </div>
            <BooleanSelect id="provider-contacted" label="Have you contacted your financial provider?" onChange={(value) => update('contactedProvider', value)} value={form.contactedProvider} />
            <p className="field-help">After saving, attach a transaction screenshot under Evidence. The recovery plan explains how to complain to your bank first and when RBI CMS may be used as an escalation.</p>
            <div className="field-group">
              <label htmlFor="transaction-image">Transaction screenshot <span className="optional-label">Optional</span></label>
              <input accept="image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp" id="transaction-image" onChange={(event) => setTransactionImage(event.target.files?.[0] || null)} type="file" />
              <span className="field-help">PNG, JPG, or WebP · up to 10 MB. The image is saved as private evidence with this incident, not sent to AI. Remove account numbers, balances, or authentication codes where possible.</span>
            </div>
          </>
        )}

        {type === 'unexpected_credit' && (
          <>
            <div className="field-group">
              <label htmlFor="payment-channel">How did the credit arrive? <RequiredMark /></label>
              <select id="payment-channel" onChange={(event) => update('paymentChannel', event.target.value)} required value={form.paymentChannel}>
                <option value="card">Card or bank credit</option>
                <option value="bank_transfer">Bank transfer</option>
                <option value="upi">UPI</option>
                <option value="digital_wallet">Digital wallet</option>
                <option value="other">Other or not sure</option>
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="receiving-bank">Bank or provider where the money appeared <RequiredMark /></label>
              <input id="receiving-bank" maxLength={120} onChange={(event) => update('receivingBank', event.target.value)} placeholder="Your receiving bank or payment provider" required value={form.receivingBank} />
            </div>
            <div className="field-group">
              <label htmlFor="sender-details">Sender name or details shown <span className="optional-label">Optional</span></label>
              <input autoComplete="off" id="sender-details" maxLength={254} onChange={(event) => update('senderDetails', event.target.value)} value={form.senderDetails} />
              <span className="field-help">This stays in your incident record and is not sent to AI. Do not enter an account number here.</span>
            </div>
            <p className="field-help">AfterGuard does not store the amount or transaction reference. Verify the credit in your own bank app or statement. Do not transfer the money to a caller or follow QR code or payment-request instructions; use your bank’s official process.</p>
          </>
        )}

        {type === 'spam_call' && (
          <>
            <div className="field-group">
              <label htmlFor="caller-identifier">Caller number or caller ID <span className="optional-label">Optional</span></label>
              <input autoComplete="off" id="caller-identifier" maxLength={80} onChange={(event) => update('callerIdentifier', event.target.value)} value={form.callerIdentifier} />
            </div>
            <div className="field-group">
              <label htmlFor="caller-claim">What did the caller say? <span className="optional-label">Optional</span></label>
              <textarea id="caller-claim" maxLength={2000} onChange={(event) => update('callerClaim', event.target.value)} rows={4} value={form.callerClaim} />
              <span className="field-help">Do not include passwords, OTPs, or payment credentials. This text is kept in your record and not sent to AI.</span>
            </div>
            <BooleanSelect id="call-threatening" label="Did the caller threaten or intimidate you?" onChange={(value) => update('isThreatening', value)} value={form.isThreatening} />
            <p className="field-help">You can attach a call-log screenshot under Evidence after saving.</p>
          </>
        )}

        {type === 'spam_message' && (
          <>
            <div className="field-group">
              <label htmlFor="message-channel">Where did you receive it? <RequiredMark /></label>
              <select id="message-channel" onChange={(event) => update('messageChannel', event.target.value)} required value={form.messageChannel}>
                <option value="sms">SMS</option>
                <option value="email">Email</option>
                <option value="whatsapp">WhatsApp</option>
                <option value="social_media">Social media message</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div className="field-group">
              <label htmlFor="message-sender">Sender number, address, or handle <span className="optional-label">Optional</span></label>
              <input autoComplete="off" id="message-sender" maxLength={254} onChange={(event) => update('senderIdentifier', event.target.value)} value={form.senderIdentifier} />
            </div>
            <div className="field-group">
              <label htmlFor="message-text">Message text <span className="optional-label">Optional</span></label>
              <textarea id="message-text" maxLength={4000} onChange={(event) => update('messageText', event.target.value)} rows={5} value={form.messageText} />
              <span className="field-help">Remove passwords, sign-in codes, and payment details. Do not open links or attachments. This text is kept in your record and not sent to AI; you can attach a screenshot under Evidence.</span>
            </div>
            <BooleanSelect id="message-threatening" label="Does it contain a threat, blackmail, or intimidation?" onChange={(value) => update('isThreatening', value)} value={form.isThreatening} />
          </>
        )}

        <div className="field-group">
          <label htmlFor="incident-notes">Notes <span className="optional-label">Optional</span></label>
          <textarea id="incident-notes" maxLength={1000} onChange={(event) => update('notes', event.target.value)} rows={4} value={form.notes} />
          <span className="field-help">Do not include passwords, verification codes, card numbers, or account numbers.</span>
        </div>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-actions">
          <button className="primary-button" disabled={busy} type="submit">{busy ? 'Saving…' : editing ? 'Save updates' : 'Save incident'}</button>
          <button className="quiet-button" onClick={onCancel} type="button">Cancel</button>
        </div>
      </form>
    </section>
  );
}
