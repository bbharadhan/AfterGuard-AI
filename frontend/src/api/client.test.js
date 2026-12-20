import { afterEach, describe, expect, it, vi } from 'vitest';
import { incidentsApi } from './client';

describe('evidence upload request', () => {
  afterEach(() => vi.restoreAllMocks());

  it('sends encoded evidence metadata in headers, not the URL', async () => {
    const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      status: 201,
      ok: true,
      json: async () => ({ id: 'evidence-1' }),
    });
    const file = new File(['content'], 'account alert.pdf', { type: 'application/pdf' });

    await incidentsApi.uploadEvidence('incident-1', file, {
      category: 'transaction_record',
      label: 'Alert copy',
      note: 'Received by email',
    });

    const [url, options] = fetch.mock.calls[0];
    const headers = new Headers(options.headers);
    expect(url).not.toContain('?');
    expect(headers.get('X-Evidence-Filename')).toBe('account%20alert.pdf');
    expect(headers.get('X-Evidence-Label')).toBe('Alert%20copy');
    expect(headers.get('X-Evidence-Note')).toBe('Received%20by%20email');
    expect(options.body).toBe(file);
  });
});
