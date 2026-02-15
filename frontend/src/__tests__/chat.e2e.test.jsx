import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom/extend-expect';
import App from '../App';

// Mock fetch to return a streaming response
function createStreamResponse(chunks){
  let i = 0;
  return {
    body: {
      getReader: () => ({
        read: async () => {
          if(i >= chunks.length) return { done: true, value: undefined };
          const text = chunks[i++];
          const encoder = new TextEncoder();
          return { done: false, value: encoder.encode(text) };
        }
      })
    }
  };
}

test('chat panel streams assistant text and tool result', async () => {
  const streamChunks = [
    'Hello, I found the device.',
    ' More details...\n==TOOL_RESULT==\n',
    JSON.stringify({plugin:'kea', action:'reserve', result:{status:'ok'}})
  ];

  global.fetch = jest.fn(() => Promise.resolve(createStreamResponse(streamChunks)));

  render(<App />);

  // enter text in input
  const input = screen.getByPlaceholderText('Type or voice-type a command');
  fireEvent.change(input, { target: { value: 'Reserve printer' } });
  const btn = screen.getByText('Send');
  fireEvent.click(btn);

  // await for assistant to appear
  await waitFor(() => expect(screen.getByText(/assistant:/i)).toBeInTheDocument());
  // await for tool result
  await waitFor(() => expect(screen.getByText(/tool:/i)).toBeInTheDocument());
});
