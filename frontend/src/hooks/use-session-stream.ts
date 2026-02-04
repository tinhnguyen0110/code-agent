import { useState, useEffect, useRef, useCallback } from 'react';
import { Message, MessagePart, Session } from '@/lib/types';
import { api } from '@/lib/api';

const BASE_URL = 'http://localhost:8000/api';

interface StreamState {
    status: 'idle' | 'connecting' | 'connected' | 'error';
    error?: string;
}

export function useSessionStream(sessionId: string | null) {
    const [streamState, setStreamState] = useState<StreamState>({ status: 'idle' });
    const [messages, setMessages] = useState<Message[]>([]);
    const [streamingContent, setStreamingContent] = useState<string>('');
    const [sessionStatus, setSessionStatus] = useState<'idle' | 'busy'>('idle');

    const eventSourceRef = useRef<EventSource | null>(null);

    // Initial load of messages
    useEffect(() => {
        if (!sessionId) {
            setMessages([]);
            return;
        }

        const loadHistory = async () => {
            try {
                const data = await api.get<{ messages: Message[] }>(`/api/sessions/${sessionId}/messages`);
                setMessages(data.messages || []);
            } catch (err) {
                console.error("Failed to load history", err);
            }
        };
        loadHistory();
    }, [sessionId]);

    const connect = useCallback(() => {
        if (!sessionId) return;
        if (eventSourceRef.current) eventSourceRef.current.close();

        setStreamState({ status: 'connecting' });

        // Connect to SSE
        const es = new EventSource(`${BASE_URL}/sessions/${sessionId}/stream`);
        eventSourceRef.current = es;

        es.onopen = () => {
            setStreamState({ status: 'connected' });
            console.log('SSE connected');
        };

        es.onerror = (err) => {
            console.error('SSE Error', err);
            setStreamState({ status: 'error', error: 'Connection failed' });
            es.close();
        };

        es.onmessage = (event) => {
            try {
                // SSE lines often come as "data: {...}" but EventSource handles the parsing of the format
                // The event.data is the JSON string payload
                if (!event.data || event.data === 'ping') return;

                const payload = JSON.parse(event.data);
                const { type, data } = payload;

                console.log('SSE Event:', type, data);

                if (type === 'session.status') {
                    setSessionStatus(data.status);
                    if (data.status === 'idle') {
                        setStreamingContent(''); // Clear stream buffer on idle
                        // Optionally refetch messages to ensure consistency
                        // api.get<{ messages: Message[] }>(`/api/sessions/${sessionId}/messages`)
                        //    .then(res => setMessages(res.messages || []));
                    }
                }
                else if (type === 'message.part.updated') {
                    // Handle text streaming
                    if (data.type === 'text') {
                        setStreamingContent(prev => prev + (data.text || ''));
                    }
                } else if (type === 'message.updated') {
                    // Wait for backend to send full updated message structure
                    // Or just rely on local state updates if we were optimistic
                }

            } catch (e) {
                console.error('Error parsing SSE event', e);
            }
        };

    }, [sessionId]);

    const disconnect = useCallback(() => {
        if (eventSourceRef.current) {
            eventSourceRef.current.close();
            eventSourceRef.current = null;
            setStreamState({ status: 'idle' });
        }
    }, []);

    // Auto-connect when sessionId changes
    useEffect(() => {
        if (sessionId) {
            connect();
        }
        return () => disconnect();
    }, [sessionId, connect, disconnect]);

    // Send message helper
    const sendMessage = async (text: string, model: string) => {
        if (!sessionId) return;

        // 1. Optimistic update
        const userMsg: Message = { role: 'user', parts: [{ type: 'text', text }] };
        setMessages(prev => [...prev, userMsg]);
        setSessionStatus('busy');

        try {
            await api.post(`/api/sessions/${sessionId}/messages`, {
                model: { providerID: 'opencode', modelID: model }, // Use generic ID
                parts: [{ type: 'text', text }]
            });
        } catch (err) {
            console.error('Failed to send message', err);
            alert("Failed to send message");
            setSessionStatus('idle'); // Revert
        }
    };

    const abort = async () => {
        if (!sessionId) return;
        try {
            await api.post(`/api/sessions/${sessionId}/abort`, {});
        } catch (err) {
            console.error("Failed to abort", err);
        }
    };

    return {
        streamState,
        sessionStatus,
        messages,
        streamingContent,
        sendMessage,
        abort,
        refreshMessages: async () => {
            if (sessionId) {
                const res = await api.get<{ messages: Message[] }>(`/api/sessions/${sessionId}/messages`);
                setMessages(res.messages || []);
            }
        }
    };
}
