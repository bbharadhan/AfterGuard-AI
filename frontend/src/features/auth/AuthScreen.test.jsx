import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import AuthScreen from './AuthScreen.jsx';

afterEach(cleanup);

describe('AuthScreen', () => {
  it('submits sign-in credentials through the authentication callback', async () => {
    const onAuthenticate = vi.fn().mockResolvedValue(undefined);
    render(<AuthScreen onAuthenticate={onAuthenticate} />);

    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'person@example.com' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'a-private-test-password' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    await waitFor(() => expect(onAuthenticate).toHaveBeenCalledWith({
      mode: 'login',
      email: 'person@example.com',
      password: 'a-private-test-password',
    }));
  });

  it('requires a twelve-character password for account creation', () => {
    render(<AuthScreen onAuthenticate={vi.fn()} registrationEnabled />);
    fireEvent.click(screen.getByRole('button', { name: 'Create a local account' }));

    expect(screen.getByLabelText('Password').getAttribute('minlength')).toBe('12');
  });
});
