import React from 'react';
import { Bot, Check, X } from 'lucide-react';
import { Agent } from '../types/chat';

interface AgentPanelProps {
  agents: Agent[];
}

export const AgentPanel: React.FC<AgentPanelProps> = ({ agents }) => {
  const getStatusIcon = (agent: Agent) => {
    if (!agent.is_enabled) {
      return <X size={14} className="text-zinc-600" />;
    }
    switch (agent.status) {
      case 'thinking':
      case 'typing':
        return (
          <span className="flex gap-0.5">
            <span className="w-1.5 h-1.5 bg-yellow-400 rounded-full animate-pulse"></span>
            <span className="w-1.5 h-1.5 bg-yellow-400 rounded-full animate-pulse delay-75"></span>
            <span className="w-1.5 h-1.5 bg-yellow-400 rounded-full animate-pulse delay-150"></span>
          </span>
        );
      case 'idle':
        return <Check size={14} className="text-green-500" />;
      default:
        return <div className="w-3 h-3 rounded-full bg-zinc-600" />;
    }
  };

  return (
    <div className="w-64 bg-zinc-900 border-l border-zinc-800 p-4 flex flex-col">
      <h2 className="text-sm font-semibold text-zinc-400 mb-4 uppercase tracking-wide">
        Team Members
      </h2>

      <div className="space-y-3 flex-1 overflow-y-auto">
        {agents.map((agent) => (
          <div
            key={agent.id}
            className={`p-3 rounded-lg border transition-all ${
              agent.is_enabled
                ? 'bg-zinc-800/50 border-zinc-700 hover:border-zinc-600'
                : 'bg-zinc-900 border-zinc-800 opacity-50'
            }`}
          >
            <div className="flex items-center gap-2 mb-2">
              <div
                className="w-6 h-6 rounded flex items-center justify-center"
                style={{ backgroundColor: agent.color }}
              >
                <Bot size={14} className="text-white" />
              </div>
              <span className="font-medium text-sm">{agent.name}</span>
              <div className="ml-auto">{getStatusIcon(agent)}</div>
            </div>

            <p className="text-xs text-zinc-500 line-clamp-2 mb-2">
              {agent.personality}
            </p>

            {agent.capabilities.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {agent.capabilities.slice(0, 3).map((cap) => (
                  <span
                    key={cap}
                    className="text-xs px-2 py-0.5 rounded-full bg-zinc-700 text-zinc-400"
                  >
                    {cap}
                  </span>
                ))}
                {agent.capabilities.length > 3 && (
                  <span className="text-xs text-zinc-600">
                    +{agent.capabilities.length - 3}
                  </span>
                )}
              </div>
            )}
          </div>
        ))}

        {agents.length === 0 && (
          <div className="text-center text-zinc-600 py-8">
            <p className="text-sm">No agents available</p>
            <p className="text-xs mt-1">Configure API keys to enable agents</p>
          </div>
        )}
      </div>

      <div className="pt-4 border-t border-zinc-800 text-xs text-zinc-600">
        <p>Agents respond naturally based on the conversation context.</p>
      </div>
    </div>
  );
};

export default AgentPanel;
