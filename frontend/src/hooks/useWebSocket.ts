import { useEffect, useRef, useState, useCallback } from 'react';
import { WSMessage, AgentResponse, AgentStatusUpdate } from '../types/chat';

interface UseWebSocketOptions {
  onMessage?: (message: WSMessage) => void;
  onAgentResponse?: (response: AgentResponse) => void;
  onAgentStatus?: (status: AgentStatusUpdate) => void;
  onError?: (error: string) => void;
  onConnect?: () => void;
  onDisconnect?: () => void;
}

interface UseWebSocketReturn {
  sendMessage: (message: any) => void;
  sendUserMessage: (content: string, files?: any[]) => void;
  connected: boolean;
  connecting: boolean;
}

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

export function useWebSocket(
  sessionId: string | null,
  options: UseWebSocketOptions = {}
): UseWebSocketReturn {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>();

  const {
    onMessage,
    onAgentResponse,
    onAgentStatus,
    onError,
    onConnect,
    onDisconnect,
  } = options;

  const connect = useCallback(() => {
    if (!sessionId || wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    setConnecting(true);

    try {
      const ws = new WebSocket(`${WS_URL}/ws/${sessionId}`);

      ws.onopen = () => {
        setConnected(true);
        setConnecting(false);
        onConnect?.();
      };

      ws.onmessage = (event) => {
        try {
          const message: WSMessage = JSON.parse(event.data);

          // Route to specific handler
          if (message.type === 'agent_message') {
            onAgentResponse?.(message.data as AgentResponse);
          } else if (message.type === 'agent_status') {
            onAgentStatus?.(message.data as AgentStatusUpdate);
          } else if (message.type === 'error') {
            onError?.(message.data.error || 'Unknown error');
          }

          onMessage?.(message);
        } catch (e) {
          console.error('Error parsing WebSocket message:', e);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        onError?.('Connection error');
      };

      ws.onclose = () => {
        setConnected(false);
        setConnecting(false);
        onDisconnect?.();

        // Attempt reconnection after delay
        if (sessionId) {
          reconnectTimeoutRef.current = setTimeout(() => {
            connect();
          }, 3000);
        }
      };

      wsRef.current = ws;
    } catch (e) {
      setConnecting(false);
      onError?.('Failed to connect');
    }
  }, [sessionId, onConnect, onDisconnect, onError, onMessage, onAgentResponse, onAgentStatus]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnected(false);
  }, []);

  const sendMessage = useCallback((message: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  }, []);

  const sendUserMessage = useCallback((content: string, files: any[] = []) => {
    sendMessage({
      type: 'user_message',
      content,
      files,
    });
  }, [sendMessage]);

  // Auto-connect when sessionId changes
  useEffect(() => {
    if (sessionId) {
      connect();
    } else {
      disconnect();
    }

    return () => {
      disconnect();
    };
  }, [sessionId, connect, disconnect]);

  return {
    sendMessage,
    sendUserMessage,
    connected,
    connecting,
  };
}
