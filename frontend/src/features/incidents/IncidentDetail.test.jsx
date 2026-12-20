import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import IncidentDetail from './IncidentDetail.jsx';
import { incidentsApi } from '../../api/client.js';

vi.mock('../../api/client.js', () => ({
  aiApi: {
    config: vi.fn().mockResolvedValue({ configured: false, provider_label: null }),
    requestAssistance: vi.fn(),
  },
  incidentsApi: {
    evidence: vi.fn().mockResolvedValue([]),
    recoveryPlan: vi.fn(),
    updateRecoveryAction: vi.fn(),
  },
}));

const incident = {
  id: 'incident-1',
  incident_type: 'account_compromise',
  summary: 'Unexpected sign-in',
  occurred_at: null,
  created_at: '2026-12-07T00:00:00Z',
  details: { account_category: 'email', signs: ['unexpected_sign_in_alert'] },
};

const plan = {
  incident_id: incident.id,
  incident_type: incident.incident_type,
  actions: [{
    key: 'account_provider_recovery',
    priority: 1,
    title: 'Secure or recover the affected account',
    description: 'Use the provider recovery flow.',
    rationale: 'Recover account control.',
    status: 'not_started',
    updated_at: null,
    completed_at: null,
    sources: [{
      key: 'provider-help',
      title: 'Official account help',
      publisher: 'Provider',
      url: 'https://example.com/help',
      scope: 'Provider accounts',
      reviewed_on: '2026-12-07',
    }],
  }],
};

describe('IncidentDetail recovery plan', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    incidentsApi.recoveryPlan.mockResolvedValue(plan);
    incidentsApi.updateRecoveryAction.mockResolvedValue({
      ...plan,
      actions: [{ ...plan.actions[0], status: 'completed', completed_at: '2026-12-07T00:00:00Z' }],
    });
  });

  it('shows sourced guidance and persists a selected progress status', async () => {
    const user = userEvent.setup();
    render(<IncidentDetail incident={incident} onEdit={vi.fn()} onBack={vi.fn()} />);

    expect((await screen.findByText('Official account help')).getAttribute('href')).toBe('https://example.com/help');
    expect(screen.getByText(/does not access accounts, scan devices, contact providers/i)).toBeTruthy();

    await user.selectOptions(screen.getByLabelText(/affected account progress/i), 'completed');
    await waitFor(() => expect(incidentsApi.updateRecoveryAction).toHaveBeenCalledWith(
      incident.id,
      'account_provider_recovery',
      'completed',
    ));
    expect(await screen.findByText('1 of 1 completed')).toBeTruthy();
  });
});
