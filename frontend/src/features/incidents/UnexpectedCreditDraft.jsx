import { useState } from 'react';

import { findBankContact, formatGmailBody, gmailComposeUrl, RBI_BANK_DIRECTORY_URL } from './bankContacts.js';

const paymentLabels = {
  card: 'Card',
  bank_transfer: 'Bank transfer',
  upi: 'UPI',
  digital_wallet: 'Digital wallet',
  other: 'Other or not specified',
};

const boldLines = [
  'Date and time noticed:',
  'Payment channel:',
  'Bank that received the credit:',
  'Sender details shown:',
  'Amount:',
  'Transaction reference:',
];

function buildDraft(incident, contact) {
  const details = incident.details || {};
  const occurred = incident.occurred_at
    ? new Date(incident.occurred_at).toLocaleString()
    : '[add the date and time]';
  const receivingBank = details.receiving_bank || '[your receiving bank/provider]';

  return [
    `To: ${contact?.email || `${receivingBank} customer care`}`,
    'Subject: Report of an unexpected credit to my account',
    '',
    'Hello,',
    '',
    'I noticed an incoming credit in my account that I do not recognize. Please verify its source and advise me on the correct way to handle it.',
    `Date and time noticed: ${occurred}`,
    `Payment channel: ${paymentLabels[details.payment_channel] || 'Not specified'}`,
    `Bank that received the credit: ${receivingBank}`,
    `Sender details shown: ${details.sender_details || '[add if shown in your bank record]'}`,
    'Amount: ____________________',
    'Transaction reference: ____________________',
    '',
    'Please register this report, provide an acknowledgement/reference number, and tell me the bank-approved process for investigating or returning a mistaken credit. I will not transfer these funds to another account based only on an unsolicited call or message.',
    '',
    'Thank you,',
    '[Your name]',
  ].join('\n');
}

export default function UnexpectedCreditDraft({ incident }) {
  const [copyStatus, setCopyStatus] = useState('');
  const details = incident.details || {};
  const contact = findBankContact(details.receiving_bank);
  const draft = buildDraft(incident, contact);
  const subject = 'Report of an unexpected credit to my account';
  const body = formatGmailBody(draft.split('\n').slice(2).join('\n'), boldLines);

  async function copyDraft() {
    try {
      await navigator.clipboard.writeText(draft);
      setCopyStatus('Draft copied. Verify the contact and send it through your bank’s official channel.');
    } catch {
      setCopyStatus('Copy was unavailable. Select the draft text and copy it manually.');
    }
  }

  return (
    <section className="complaint-draft" aria-labelledby="unexpected-credit-draft-title">
      <p className="eyebrow">Prepare your report</p>
      <h2 id="unexpected-credit-draft-title">Unexpected credit report draft</h2>
      <p>This draft goes to the bank where the money appeared. Amount and transaction reference remain blank and are not stored in AfterGuard; add them only in the bank’s verified channel if requested. AfterGuard does not send the email.</p>
      {contact?.email ? (
        <div className="bank-contact-card">
          <p><strong>{contact.bank} customer care email:</strong> <a href={`mailto:${contact.email}`}>{contact.email}</a></p>
          <a className="quiet-button" href={gmailComposeUrl({ email: contact.email, subject, body })} rel="noreferrer" target="_blank">Open Gmail draft</a>
          <a href={contact.complaintUrl} rel="noreferrer" target="_blank">Open {contact.bank} complaint page</a>
          <span className="field-help">Confirm the address on the bank’s <a href={contact.contactUrl} rel="noreferrer" target="_blank">official contact page</a>. Review the message and attach your screenshot manually if needed.</span>
        </div>
      ) : contact ? (
        <div className="bank-contact-card">
          <p>No complaint email is listed here for {contact.bank}. Use its official complaint page:</p>
          <a href={contact.complaintUrl} rel="noreferrer" target="_blank">Open {contact.bank} complaint page</a>
          <p className="field-help">Confirm that this is your bank’s official site before entering information.</p>
        </div>
      ) : (
        <div className="bank-contact-card">
          <p>No verified contact is configured for this bank yet.</p>
          <a href={RBI_BANK_DIRECTORY_URL} rel="noreferrer" target="_blank">Find the bank’s official grievance contact in the RBI directory</a>
          <p className="field-help">AfterGuard does not guess bank email addresses. Confirm the recipient on the bank’s official site before sending.</p>
        </div>
      )}
      <label className="field-group" htmlFor="unexpected-credit-draft">Draft to review</label>
      <textarea id="unexpected-credit-draft" readOnly rows={15} value={draft} />
      <button className="quiet-button" onClick={copyDraft} type="button">Copy unexpected credit draft</button>
      {copyStatus && <p className="field-help" role="status">{copyStatus}</p>}
    </section>
  );
}
