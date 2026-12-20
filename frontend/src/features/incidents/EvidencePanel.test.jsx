import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import EvidencePanel from './EvidencePanel.jsx';
import { incidentsApi } from '../../api/client.js';

vi.mock('../../api/client.js', () => ({
  incidentsApi: {
    evidence: vi.fn(),
    uploadEvidence: vi.fn(),
    downloadEvidence: vi.fn(),
  },
}));

describe('EvidencePanel', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    incidentsApi.evidence.mockResolvedValue([]);
    incidentsApi.uploadEvidence.mockResolvedValue({ id: 'evidence-1' });
  });

  it('organizes and uploads selected evidence without exposing file contents', async () => {
    const user = userEvent.setup();
    render(<EvidencePanel incidentId="incident-1" />);
    await screen.findByText('Evidence you add to this incident will appear here.');

    const file = new File(['%PDF-1.7 fixture'], 'alert.pdf', { type: 'application/pdf' });
    const fileInput = screen.getByLabelText('Evidence file');
    await user.upload(fileInput, file, { applyAccept: false });
    expect(fileInput.files).toHaveLength(1);
    await user.selectOptions(screen.getByLabelText('Evidence category'), 'transaction_record');
    await user.type(screen.getByLabelText('Evidence label'), 'First alert');
    fireEvent.submit(screen.getByRole('button', { name: 'Add evidence' }).closest('form'));

    await waitFor(() => expect(incidentsApi.uploadEvidence).toHaveBeenCalledWith(
      'incident-1',
      file,
      { category: 'transaction_record', label: 'First alert', note: '' },
    ));
    expect(incidentsApi.evidence).toHaveBeenCalledTimes(2);
  });
});
