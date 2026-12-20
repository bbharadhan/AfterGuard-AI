import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup } from '@testing-library/react';

import AiAssistancePanel from './AiAssistancePanel.jsx';
import { aiApi } from '../../api/client.js';

vi.mock('../../api/client.js', () => ({
  aiApi: {
    config: vi.fn(),
    requestAssistance: vi.fn(),
  },
}));

describe('AiAssistancePanel', () => {
  afterEach(() => cleanup());

  beforeEach(() => {
    vi.clearAllMocks();
    aiApi.config.mockResolvedValue({ configured: true, provider_label: 'Configured AI provider' });
    aiApi.requestAssistance.mockResolvedValue({
      summary: 'A sign-in alert was reported for review.',
      answer: 'Use the provider recovery process, then review access.',
      potential_exposures: [],
      follow_up_questions: [],
      suggested_actions: [],
    });
  });

  it('requires per-request consent before sending a request', async () => {
    const user = userEvent.setup();
    render(<AiAssistancePanel incidentId="incident-1" />);
    const analyzeButton = await screen.findByRole('button', { name: 'Analyze this incident' });
    expect(analyzeButton.disabled).toBe(true);
    expect(aiApi.requestAssistance).not.toHaveBeenCalled();
    expect(screen.getByText(/Do not put identifying details or copied incident text/i)).toBeTruthy();
    await user.type(screen.getByRole('textbox', { name: 'Ask an AI question' }), 'What should I do first?');

    await user.click(screen.getByRole('checkbox'));
    await user.click(analyzeButton);

    await waitFor(() => expect(aiApi.requestAssistance).toHaveBeenCalledWith('incident-1', 'What should I do first?', true));
    expect(await screen.findByText('A sign-in alert was reported for review.')).toBeTruthy();
    expect(await screen.findByText('Use the provider recovery process, then review access.')).toBeTruthy();
  });

  it('does not show fabricated analysis when a provider is not configured', async () => {
    aiApi.config.mockResolvedValue({ configured: false, provider_label: null });
    render(<AiAssistancePanel incidentId="incident-1" />);
    expect(await screen.findByText(/No sample or mock analysis is shown/i)).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Analyze this incident' })).toBeNull();
  });

  it('requires voice consent and only sends the transcript after AI consent', async () => {
    const user = userEvent.setup();
    let recognition;
    class SpeechRecognitionFixture {
      start() { recognition = this; }
      stop() {}
      abort() {}
    }
    Object.defineProperty(window, 'SpeechRecognition', { configurable: true, value: SpeechRecognitionFixture });
    try {
      render(<AiAssistancePanel incidentId="incident-voice" />);
      await screen.findByText(/Depending on your browser, audio may be sent to its speech service/i);
      const startButton = screen.getByRole('button', { name: 'Use voice input' });
      expect(startButton.disabled).toBe(true);
      await user.click(screen.getByRole('checkbox', { name: /let my browser's speech recognition/i }));
      await user.click(startButton);
      expect(recognition).toBeTruthy();
      expect(aiApi.requestAssistance).not.toHaveBeenCalled();

      act(() => {
        recognition.onresult({ results: [[{ transcript: 'What should I do first?' }]] });
        recognition.onend();
      });
      expect(screen.getByRole('textbox', { name: 'Ask an AI question' }).value).toBe('What should I do first?');
      await user.click(screen.getByRole('checkbox', { name: /send those incident details/i }));
      await user.click(screen.getByRole('button', { name: 'Analyze this incident' }));
      await waitFor(() => expect(aiApi.requestAssistance).toHaveBeenCalledWith(
        'incident-voice',
        'What should I do first?',
        true,
      ));
    } finally {
      delete window.SpeechRecognition;
    }
  });
});
