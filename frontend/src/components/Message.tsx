import React from 'react';
import { User, Bot, FileText } from 'lucide-react';
import { Message as MessageType } from '../types/chat';

interface MessageProps {
  message: MessageType;
  isStreaming?: boolean;
}

export const Message: React.FC<MessageProps> = ({ message, isStreaming }) => {
  const isUser = message.role === 'user';
  const agentColor = message.agent_id ? getAgentColor(message.agent_id) : '#888';

  return (
    <div className={`flex gap-3 mb-4 message-enter ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div
          className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
          style={{ backgroundColor: agentColor }}
        >
          <Bot size={18} className="text-white" />
        </div>
      )}

      <div
        className={`max-w-[70%] rounded-2xl px-4 py-3 ${
          isUser
            ? 'bg-blue-600 text-white rounded-br-sm'
            : 'bg-zinc-800 text-zinc-100 rounded-bl-sm'
        }`}
      >
        {!isUser && message.agent_name && (
          <div
            className="text-xs font-semibold mb-1 opacity-70"
            style={{ color: agentColor }}
          >
            {message.agent_name}
            {isStreaming && (
              <span className="ml-2 animate-pulse">typing...</span>
            )}
          </div>
        )}

        <div className="whitespace-pre-wrap break-words text-sm leading-relaxed">
          {message.content || (
            <span className="italic opacity-50">Empty message</span>
          )}
        </div>

        {message.files && message.files.length > 0 && (
          <div className="mt-2 pt-2 border-t border-white/10">
            {message.files.map((file, idx) => (
              <div key={idx} className="flex items-center gap-2 text-xs opacity-70">
                <FileText size={14} />
                <span>{file.filename}</span>
              </div>
            ))}
          </div>
        )}

        <div className="text-xs opacity-40 mt-1">
          {new Date(message.timestamp).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </div>
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-full bg-blue-600 flex items-center justify-center flex-shrink-0">
          <User size={18} className="text-white" />
        </div>
      )}
    </div>
  );
};

// Agent color mapping (should match backend)
const AGENT_COLORS: Record<string, string> = {
  'claude-cli': '#d97757',
  'gemini': '#4285f4',
  'anthropic': '#cc785c',
  'openai': '#10a37f',
  'openrouter': '#8b5cf6',
};

function getAgentColor(agentId: string): string {
  return AGENT_COLORS[agentId] || '#888';
}

export default Message;
