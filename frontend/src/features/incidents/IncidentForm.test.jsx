import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import IncidentForm from './IncidentForm.jsx';

afterEach(cleanup);

describe('IncidentForm', () => {
  it('creates a typed financial intake without collecting payment credentials', async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<IncidentForm type="unauthorized_transaction" onCancel={vi.fn()} onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/Short summary/), { target: { value: 'Unrecognized card activity' } });
    fireEvent.change(screen.getByLabelText(/Payment type/), { target: { value: 'card' } });
    fireEvent.change(screen.getByLabelText(/Transaction status/), { target: { value: 'completed' } });
    fireEvent.change(screen.getByLabelText(/Bank or provider that sent the payment/), { target: { value: 'Example Bank' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save incident' }));

    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1));
    const payload = onSave.mock.calls[0][0];
    expect(payload.incident_type).toBe('unauthorized_transaction');
    expect(payload.details).toMatchObject({ payment_channel: 'card', status: 'completed' });
    expect(payload.details).not.toHaveProperty('card_number');
    expect(payload.details).not.toHaveProperty('amount');
  });

  it('accepts an optional transaction screenshot and passes it for private evidence upload', async () => {
    const onSave = vi.fn().mockResolvedValue(undefined);
    render(<IncidentForm type="unauthorized_transaction" onCancel={vi.fn()} onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/Short summary/), { target: { value: 'Unrecognized card activity' } });
    fireEvent.change(screen.getByLabelText(/Bank or provider that sent the payment/), { target: { value: 'Example Bank' } });
    const image = new File(['image fixture'], 'transaction.png', { type: 'image/png' });
    fireEvent.change(screen.getByLabelText(/Transaction screenshot/), { target: { files: [image] } });
    fireEvent.click(screen.getByRole('button', { name: 'Save incident' }));

    await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1));
    expect(onSave.mock.calls[0][1]).toBe(image);
    expect(screen.getByText(/PNG, JPG, or WebP/)).toBeTruthy();
  });

  it('marks the sending bank as required and explains how to proceed if unknown', () => {
    render(<IncidentForm type="unauthorized_transaction" onCancel={vi.fn()} onSave={vi.fn()} />);

    expect(screen.getByLabelText(/Bank or provider that sent the payment/).required).toBe(true);
    expect(screen.getByPlaceholderText(/type Not sure/i)).toBeTruthy();
    expect(screen.getAllByText('*', { selector: '.required-mark' }).length).toBeGreaterThan(0);
  });

  it('requires at least one observed sign for account compromise', async () => {
    const onSave = vi.fn();
    render(<IncidentForm type="account_compromise" onCancel={vi.fn()} onSave={onSave} />);

    fireEvent.change(screen.getByLabelText(/Short summary/), { target: { value: 'Unexpected login activity' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save incident' }));

    expect((await screen.findByRole('alert')).textContent).toContain('Select at least one sign');
    expect(onSave).not.toHaveBeenCalled();
  });
});
