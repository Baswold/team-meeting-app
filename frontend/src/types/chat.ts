/** Message role */
export type MessageRole = 'user' | 'agent' | 'system';

/** Agent status */
export type AgentStatus = 'idle' | 'thinking' | 'typing' | 'offline';

/** File attachment */
export interface FileAttachment {
  filename: string;
  content_type: string;
  size: number;
  content_preview: string;
  file_path?: string;
}

/** A chat message */
export interface Message {
  id: string;
  role: MessageRole;
  agent_id?: string;
  agent_name?: string;
  content: string;
  files: FileAttachment[];
  timestamp: string;
  is_complete: boolean;
}

/** Agent info */
export interface Agent {
  id: string;
  name: string;
  personality: string;
  capabilities: string[];
  color: string;
  status: AgentStatus;
  is_enabled: boolean;
}

/** Chat session */
export interface Session {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
  messages: Message[];
  agents: Agent[];
  is_active: boolean;
}

/** WebSocket message types */
export interface WSMessage {
  type: string;
  data: any;
  session_id?: string;
}

/** Agent response via WebSocket */
export interface AgentResponse {
  agent_id: string;
  agent_name: string;
  content: string;
  is_complete: boolean;
  error?: string;
}

/** Agent status update via WebSocket */
export interface AgentStatusUpdate {
  agent_id: string;
  status: AgentStatus;
}

/** Streaming message state */
export interface StreamingMessage {
  agent_id: string;
  agent_name: string;
  content: string;
  isComplete: boolean;
}
