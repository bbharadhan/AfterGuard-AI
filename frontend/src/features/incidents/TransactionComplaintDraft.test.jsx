import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import TransactionComplaintDraft from './TransactionComplaintDraft.jsx';

afterEach(cleanup);

describe('TransactionComplaintDraft', () => {
  it('prepares a user-reviewed complaint for the sending bank without submitting it', () => {
    const incident = {
      occurred_at: '2026-12-08T09:00:00Z',
      details: {
        payment_channel: 'upi',
        sending_bank: 'Example Bank A',
        receiving_bank: 'Example Bank B',
      },
    };
    render(<TransactionComplaintDraft incident={incident} />);

    const draft = screen.getByLabelText('Draft to review').value;
    expect(draft).toContain('To: Example Bank A customer support');
    expect(draft).toContain('Sender Account number: ____________________');
    expect(draft).toContain('Receiving bank/payee (if known): Example Bank B');
    expect(screen.getByText(/AfterGuard does not send the email/i)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Copy bank complaint draft' })).toBeTruthy();
  });

  it('copies the draft only when the user selects the copy button', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText } });
    render(<TransactionComplaintDraft incident={{ details: {} }} />);

    fireEvent.click(screen.getByRole('button', { name: 'Copy bank complaint draft' }));

    expect((await screen.findByRole('status')).textContent).toMatch(/Draft copied/);
    expect(writeText).toHaveBeenCalledOnce();
  });

  it('prefills Gmail with a verified SBI customer care email and complaint summary', () => {
    render(<TransactionComplaintDraft incident={{ details: { sending_bank: 'State Bank of India', payment_channel: 'upi' } }} />);

    expect(screen.getByText('contactcentre@sbi.co.in')).toBeTruthy();
    const gmailLink = screen.getByRole('link', { name: 'Open Gmail draft' });
    const url = new URL(gmailLink.href);
    expect(url.searchParams.get('to')).toBe('contactcentre@sbi.co.in');
    expect(url.searchParams.get('su')).toMatch(/unauthorised electronic transaction/i);
    const body = url.searchParams.get('body');
    expect(body).toContain('𝗦𝗲𝗻𝗱𝗶𝗻𝗴 𝗯𝗮𝗻𝗸/𝗽𝗿𝗼𝘃𝗶𝗱𝗲𝗿: 𝗦𝘁𝗮𝘁𝗲 𝗕𝗮𝗻𝗸 𝗼𝗳 𝗜𝗻𝗱𝗶𝗮');
    expect(body).toContain('𝗦𝗲𝗻𝗱𝗲𝗿 𝗔𝗰𝗰𝗼𝘂𝗻𝘁 𝗻𝘂𝗺𝗯𝗲𝗿: ____________________');
    expect(body).toContain('𝗗𝗮𝘁𝗲 𝗮𝗻𝗱 𝘁𝗶𝗺𝗲 𝗻𝗼𝘁𝗶𝗰𝗲𝗱:');
    expect(body).toContain('𝗣𝗮𝘆𝗺𝗲𝗻𝘁 𝗰𝗵𝗮𝗻𝗻𝗲𝗹:');
    expect(body).toContain('𝗥𝗲𝗰𝗲𝗶𝘃𝗶𝗻𝗴 𝗯𝗮𝗻𝗸/𝗽𝗮𝘆𝗲𝗲 (𝗶𝗳 𝗸𝗻𝗼𝘄𝗻):');
    expect(body).toContain('𝗦𝗲𝗻𝗱𝗲𝗿 𝗔𝗰𝗰𝗼𝘂𝗻𝘁 𝗻𝘂𝗺𝗯𝗲𝗿:');
  });

  it('does not guess an email address for an unlisted bank', () => {
    render(<TransactionComplaintDraft incident={{ details: { sending_bank: 'Example Credit Union' } }} />);

    expect(screen.queryByRole('link', { name: 'Open Gmail draft' })).toBeNull();
    expect(screen.getByRole('link', { name: /Find the bank’s official grievance contact in the RBI directory/ })).toBeTruthy();
  });
});
