import React, { useEffect, useRef } from 'react';
import { Message as MessageType } from '../types/chat';
import { Message } from './Message';

interface ChatDisplayProps {
  messages: MessageType[];
  streamingMessages: Map<string, { content: string; agentName: string }>;
  agentStatuses: Map<string, string>;
}

export const ChatDisplay: React.FC<ChatDisplayProps> = ({
  messages,
  streamingMessages,
  agentStatuses,
}) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessages]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.length === 0 && (
        <div className="h-full flex flex-col items-center justify-center text-zinc-500">
          <div className="text-4xl mb-4">💬</div>
          <p className="text-lg">Start a conversation with your AI team</p>
          <p className="text-sm mt-2">They'll respond naturally to what you say</p>
        </div>
      )}

      {messages.map((message) => (
        <Message key={message.id} message={message} />
      ))}

      {/* Streaming messages */}
      {Array.from(streamingMessages.entries()).map(([agentId, data]) => (
        <Message
          key={`streaming-${agentId}`}
          message={{
            id: `streaming-${agentId}`,
            role: 'agent',
            agent_id: agentId,
            agent_name: data.agentName,
            content: data.content,
            files: [],
            timestamp: new Date().toISOString(),
            is_complete: false,
          }}
          isStreaming={true}
        />
      ))}

      {/* Typing indicators */}
      {Array.from(agentStatuses.entries())
        .filter(([_, status]) => status === 'thinking' || status === 'typing')
        .map(([agentId, status]) => (
          <div key={`typing-${agentId}`} className="flex gap-3 mb-4">
            <div className="w-8 h-8 rounded-full bg-zinc-700 flex items-center justify-center">
              <div className="flex gap-1">
                <span className="typing-dot w-2 h-2 bg-zinc-400 rounded-full"></span>
                <span className="typing-dot w-2 h-2 bg-zinc-400 rounded-full"></span>
                <span className="typing-dot w-2 h-2 bg-zinc-400 rounded-full"></span>
              </div>
            </div>
            <div className="bg-zinc-800 rounded-2xl rounded-bl-sm px-4 py-3 text-sm text-zinc-500">
              {status === 'thinking' ? 'Thinking...' : 'Typing...'}
            </div>
          </div>
        ))}

      <div ref={messagesEndRef} />
    </div>
  );
};

export default ChatDisplay;
