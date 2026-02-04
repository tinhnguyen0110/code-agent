'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Session } from '@/lib/types';
import { ChatWindow } from '@/components/chat/ChatWindow';
import { Plus, MessageSquare, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/lib/utils';

// Temporary inline Layout component until fully implemented
function ChatLayout({
    sessions,
    activeSessionId,
    onSelectSession,
    onNewSession,
    onDeleteSession,
    children
}: any) {
    return (
        <div className="flex h-[calc(100vh-64px)] overflow-hidden bg-white">
            {/* Sessions Sidebar */}
            <div className="w-72 border-r border-gray-100 bg-gray-50/50 flex flex-col">
                <div className="p-4">
                    <Button
                        className="w-full bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm"
                        onClick={onNewSession}
                    >
                        <Plus className="mr-2 h-4 w-4" />
                        New Session
                    </Button>
                </div>

                <div className="px-4 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wider">
                    History
                </div>

                <div className="flex-1 overflow-y-auto px-2 space-y-1 scrollbar-thin scrollbar-thumb-gray-200">
                    {sessions?.map((s: Session) => (
                        <div key={s.id} className="group relative flex items-center">
                            <button
                                onClick={() => onSelectSession(s.id)}
                                className={cn(
                                    "w-full text-left px-3 py-2.5 text-sm rounded-lg flex items-center space-x-3 transition-all pr-8",
                                    activeSessionId === s.id
                                        ? "bg-white text-indigo-600 shadow-sm border border-gray-100 font-medium"
                                        : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                                )}
                            >
                                <MessageSquare className={cn("h-4 w-4 flex-shrink-0", activeSessionId === s.id ? "text-indigo-500" : "text-gray-400")} />
                                <div className="flex-1 truncate">
                                    <span>Session {s.id.slice(0, 8)}</span>
                                </div>
                            </button>
                            <button
                                onClick={(e) => {
                                    e.stopPropagation();
                                    if (confirm('Delete this session?')) onDeleteSession(s.id);
                                }}
                                className="absolute right-2 p-1 text-gray-400 hover:text-red-600 rounded opacity-0 group-hover:opacity-100 transition-opacity"
                                title="Delete Session"
                            >
                                <Trash2 className="h-3 w-3" />
                            </button>
                        </div>
                    ))}

                    {sessions?.length === 0 && (
                        <div className="text-center py-8 text-xs text-gray-400">
                            No recent sessions
                        </div>
                    )}
                </div>
            </div>

            {/* Main Area */}
            <div className="flex-1 min-w-0 bg-white shadow-sm flex flex-col">
                {children}
            </div>
        </div>
    );
}

export default function ChatPage() {
    const queryClient = useQueryClient();
    const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

    // Fetch sessions
    const { data: sessions } = useQuery({
        queryKey: ['sessions'],
        queryFn: () => api.get<Session[]>('/api/sessions'),
    });

    // Create session mutation
    const createMutation = useMutation({
        mutationFn: () => api.post<{ id: string }>('/api/sessions', {}),
        onSuccess: (data) => {
            queryClient.invalidateQueries({ queryKey: ['sessions'] });
            setActiveSessionId(data.id);
        }
    });

    // Delete session mutation
    const deleteMutation = useMutation({
        mutationFn: (id: string) => api.delete(`/api/sessions/${id}`),
        onSuccess: (_, deletedId) => {
            queryClient.invalidateQueries({ queryKey: ['sessions'] });
            if (activeSessionId === deletedId) {
                setActiveSessionId(null);
            }
        }
    });

    return (
        <div className="h-[calc(100vh-80px)]">
            {/* Adjusted height to fit within RootLayout's main area padding */}
            <ChatLayout
                sessions={sessions || []}
                activeSessionId={activeSessionId}
                onSelectSession={setActiveSessionId}
                onNewSession={() => createMutation.mutate()}
                onDeleteSession={(id: string) => deleteMutation.mutate(id)}
            >
                {activeSessionId ? (
                    <ChatWindow key={activeSessionId} sessionId={activeSessionId} />
                ) : (
                    <div className="flex h-full items-center justify-center text-gray-400">
                        Select or create a session to start chatting.
                    </div>
                )}
            </ChatLayout>
        </div>
    );
}
