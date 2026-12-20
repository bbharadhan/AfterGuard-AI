import { useState } from 'react';

import { findBankContact, formatGmailBody, gmailComposeUrl, RBI_BANK_DIRECTORY_URL } from './bankContacts.js';

const paymentLabels = {
  card: 'Card',
  bank_transfer: 'Bank transfer',
  upi: 'UPI',
  digital_wallet: 'Digital wallet',
  other: 'Other or not specified',
};

const boldLinePrefixes = [
  'Date and time noticed:',
  'Payment channel:',
  'Sending bank/provider:',
  'Sender Account number:',
  'Receiving bank/payee (if known):',
];

function buildDraft(incident, contact) {
  const details = incident.details || {};
  const occurred = incident.occurred_at
    ? new Date(incident.occurred_at).toLocaleString()
    : '[add the date and time]';
  const sendingBank = details.sending_bank || '[your bank or payment provider]';
  const receivingBank = details.receiving_bank || '[receiving bank/payee, if known]';

  return [
    `To: ${contact?.email || `${sendingBank} customer support`}`,
    'Subject: Report of an unauthorised electronic transaction',
    '',
    'Hello,',
    '',
    'I am reporting an electronic transaction that I do not recognise.',
    `Date and time noticed: ${occurred}`,
    `Payment channel: ${paymentLabels[details.payment_channel] || 'Not specified'}`,
    `Sending bank/provider: ${sendingBank}`,
    'Sender Account number: ____________________',
    `Receiving bank/payee (if known): ${receivingBank}`,
    '',
    'Please register this as a formal unauthorised-transaction complaint and provide an acknowledgement/reference number. Please tell me what immediate steps I should take to secure the affected payment channel, what evidence you need, and how I can track the complaint.',
    '',
    'I can provide the full transaction reference through your verified support channel. Please confirm receipt of this complaint.',
    '',
    'Thank you,',
    '[Your name]',
  ].join('\n');
}

export default function TransactionComplaintDraft({ incident }) {
  const [copyStatus, setCopyStatus] = useState('');
  const contact = findBankContact(incident.details?.sending_bank);
  const draft = buildDraft(incident, contact);
  const subject = 'Report of an unauthorised electronic transaction';
  const body = formatGmailBody(draft.split('\n').slice(2).join('\n'), boldLinePrefixes);

  async function copyDraft() {
    try {
      await navigator.clipboard.writeText(draft);
      setCopyStatus('Draft copied. Review it and send it through your verified bank channel.');
    } catch {
      setCopyStatus('Copy was unavailable. Select the draft text and copy it manually.');
    }
  }

  return (
    <section className="complaint-draft" aria-labelledby="complaint-draft-title">
      <p className="eyebrow">Prepare your report</p>
      <h2 id="complaint-draft-title">Bank complaint draft</h2>
      <p>Review the draft and send it using the bank’s verified channel. The account number line is blank and is not stored in AfterGuard; fill it in only if the bank requires it. AfterGuard does not send the email. Add transaction references or attach evidence only after checking the destination on the bank’s official site.</p>
      {contact?.email ? (
        <div className="bank-contact-card">
          <p><strong>{contact.bank} customer care email:</strong> <a href={`mailto:${contact.email}`}>{contact.email}</a></p>
          <a className="quiet-button" href={gmailComposeUrl({ email: contact.email, subject, body })} rel="noreferrer" target="_blank">Open Gmail draft</a>
          <a href={contact.complaintUrl} rel="noreferrer" target="_blank">Open {contact.bank} complaint page</a>
          <span className="field-help">Confirm the address on the bank’s <a href={contact.contactUrl} rel="noreferrer" target="_blank">official contact page</a> before sending. Gmail opens a draft; review it and attach your screenshot manually if needed.</span>
        </div>
      ) : contact ? (
        <div className="bank-contact-card">
          <p>No complaint email is listed here for {contact.bank}. Use the bank’s official complaint page:</p>
          <a href={contact.complaintUrl} rel="noreferrer" target="_blank">Open {contact.bank} complaint page</a>
          <p className="field-help">AfterGuard does not guess an email address. Confirm that this is your bank’s official site before entering information.</p>
        </div>
      ) : (
        <div className="bank-contact-card">
          <p>No verified contact is configured for this bank yet.</p>
          <a href={RBI_BANK_DIRECTORY_URL} rel="noreferrer" target="_blank">Find the bank’s official grievance contact in the RBI directory</a>
          <p className="field-help">AfterGuard does not guess bank email addresses. Confirm the recipient on the bank’s official site before sending.</p>
        </div>
      )}
      <label className="field-group" htmlFor="bank-complaint-draft">Draft to review</label>
      <textarea id="bank-complaint-draft" readOnly rows={13} value={draft} />
      <button className="quiet-button" onClick={copyDraft} type="button">Copy bank complaint draft</button>
      {copyStatus && <p className="field-help" role="status">{copyStatus}</p>}
    </section>
  );
}
