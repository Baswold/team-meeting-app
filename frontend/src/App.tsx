import React, { useState, useEffect, useCallback } from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import { ChatDisplay } from './components/ChatDisplay';
import { ChatInput } from './components/ChatInput';
import { AgentPanel } from './components/AgentPanel';
import { Message, Agent, FileAttachment, AgentResponse, AgentStatusUpdate } from './types/chat';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

function App() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [streamingMessages, setStreamingMessages] = useState<Map<string, { content: string; agentName: string }>>(new Map());
  const [agentStatuses, setAgentStatuses] = useState<Map<string, string>>(new Map());
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);

  // Fetch agents on mount
  useEffect(() => {
    fetch(`${API_BASE}/api/agents`)
      .then((res) => res.json())
      .then((data: Agent[]) => setAgents(data))
      .catch((err) => console.error('Failed to fetch agents:', err));

    // Create or load session
    const savedSession = localStorage.getItem('team-meeting-session');
    if (savedSession) {
      setSessionId(savedSession);
      loadSession(savedSession);
    } else {
      createNewSession();
    }
  }, []);

  const createNewSession = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: 'New Conversation' }),
      });
      const session = await res.json();
      setSessionId(session.id);
      localStorage.setItem('team-meeting-session', session.id);
    } catch (err) {
      console.error('Failed to create session:', err);
    }
  };

  const loadSession = async (id: string) => {
    try {
      const res = await fetch(`${API_BASE}/api/sessions/${id}`);
      if (res.ok) {
        const session = await res.json();
        setMessages(session.messages || []);
      }
    } catch (err) {
      console.error('Failed to load session:', err);
    }
  };

  // WebSocket handlers
  const handleAgentResponse = useCallback((response: AgentResponse) => {
    setStreamingMessages((prev) => {
      const next = new Map(prev);
      if (response.is_complete) {
        // Move to permanent messages
        next.delete(response.agent_id);
        setMessages((prevMessages) => [
          ...prevMessages,
          {
            id: `${response.agent_id}-${Date.now()}`,
            role: 'agent',
            agent_id: response.agent_id,
            agent_name: response.agent_name,
            content: response.content,
            files: [],
            timestamp: new Date().toISOString(),
            is_complete: true,
          },
        ]);
      } else {
        // Update streaming content
        next.set(response.agent_id, {
          content: response.content,
          agentName: response.agent_name,
        });
      }
      return next;
    });
  }, []);

  const handleAgentStatus = useCallback((update: AgentStatusUpdate) => {
    setAgentStatuses((prev) => {
      const next = new Map(prev);
      if (update.status === 'idle') {
        next.delete(update.agent_id);
      } else {
        next.set(update.agent_id, update.status);
      }
      return next;
    });

    // Also update the agents list status
    setAgents((prevAgents) =>
      prevAgents.map((a) =>
        a.id === update.agent_id ? { ...a, status: update.status } : a
      )
    );
  }, []);

  const { sendUserMessage, connected, connecting } = useWebSocket(sessionId, {
    onAgentResponse: handleAgentResponse,
    onAgentStatus: handleAgentStatus,
  });

  const handleSendMessage = async (content: string, files: File[] = []) => {
    if (!sessionId) return;

    // Upload files first
    const uploadedFiles: FileAttachment[] = [];
    for (const file of files) {
      try {
        const formData = new FormData();
        formData.append('file', file);
        const res = await fetch(`${API_BASE}/api/upload`, {
          method: 'POST',
          body: formData,
        });
        if (res.ok) {
          uploadedFiles.push(await res.json());
        }
      } catch (err) {
        console.error('Failed to upload file:', err);
      }
    }

    // Add user message immediately
    setMessages((prev) => [
      ...prev,
      {
        id: `user-${Date.now()}`,
        role: 'user',
        content,
        files: uploadedFiles,
        timestamp: new Date().toISOString(),
        is_complete: true,
      },
    ]);

    // Send via WebSocket
    sendUserMessage(content, uploadedFiles);
  };

  const startNewConversation = () => {
    localStorage.removeItem('team-meeting-session');
    setMessages([]);
    setStreamingMessages(new Map());
    setAgentStatuses(new Map());
    createNewSession();
  };

  return (
    <div className="h-screen flex flex-col bg-[#0f0f0f] text-zinc-100">
      {/* Header */}
      <header className="h-14 border-b border-zinc-800 flex items-center justify-between px-4 bg-zinc-900/50">
        <div className="flex items-center gap-3">
          <h1 className="text-lg font-semibold">Team Meeting</h1>
          {connecting && (
            <span className="text-xs text-yellow-500">Connecting...</span>
          )}
          {connected && (
            <span className="text-xs text-green-500 flex items-center gap-1">
              <span className="w-2 h-2 bg-green-500 rounded-full"></span>
              Connected
            </span>
          )}
        </div>
        <button
          onClick={startNewConversation}
          className="text-sm px-3 py-1.5 bg-zinc-800 hover:bg-zinc-700 rounded-lg transition-colors"
        >
          New Chat
        </button>
      </header>

      {/* Main content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Chat area */}
        <div className="flex-1 flex flex-col min-w-0">
          <ChatDisplay
            messages={messages}
            streamingMessages={streamingMessages}
            agentStatuses={agentStatuses}
          />
          <ChatInput
            onSendMessage={handleSendMessage}
            disabled={!connected || connecting}
          />
        </div>

        {/* Agent panel */}
        <AgentPanel agents={agents} />
      </div>
    </div>
  );
}

export default App;
