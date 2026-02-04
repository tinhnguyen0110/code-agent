'use client';

import { useState, useEffect, useRef } from 'react';
import { useSessionStream } from '@/hooks/use-session-stream';
import { MessageBubble } from './MessageBubble';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Send, Square, Activity, AlertCircle } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ChatWindowProps {
    sessionId: string;
}

export function ChatWindow({ sessionId }: ChatWindowProps) {
    const {
        messages,
        streamingContent,
        sessionStatus,
        streamState,
        sendMessage,
        abort,
        refreshMessages
    } = useSessionStream(sessionId);

    const [input, setInput] = useState('');
    const bottomRef = useRef<HTMLDivElement>(null);

    // Auto-scroll to bottom
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages, streamingContent]);

    // Sync messages when status goes idle (generation done)
    useEffect(() => {
        if (sessionStatus === 'idle') {
            refreshMessages();
        }
    }, [sessionStatus, refreshMessages]);

    const handleSend = () => {
        if (!input.trim()) return;
        sendMessage(input, 'opencode/minimax-m2.1-free');
        setInput('');
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    }

    return (
        <div className="flex flex-col h-full bg-white relative">

            {/* Header / Status Bar */}
            <div className="h-12 border-b border-gray-100 flex items-center justify-between px-6 bg-white z-10">
                <div className="flex items-center space-x-2 text-sm text-gray-500">
                    <span className="font-semibold text-gray-900">Session:</span>
                    <span className="font-mono text-xs bg-gray-100 px-2 py-0.5 rounded text-gray-600">{sessionId.slice(0, 8)}...</span>
                </div>
                <div className="flex items-center space-x-3">
                    {streamState.status === 'error' && (
                        <span className="flex items-center text-xs text-red-600 bg-red-50 px-2 py-1 rounded-full">
                            <AlertCircle className="h-3 w-3 mr-1" />
                            Disconnected
                        </span>
                    )}
                    <div className="flex items-center space-x-1.5 bg-gray-50 px-3 py-1 rounded-full border border-gray-100">
                        <div className={cn("h-2 w-2 rounded-full", {
                            'bg-green-500': sessionStatus === 'idle',
                            'bg-amber-500 animate-pulse': sessionStatus === 'busy',
                            'bg-red-500': streamState.status === 'error'
                        })} />
                        <span className="text-xs font-medium text-gray-600 capitalize">{sessionStatus}</span>
                    </div>
                </div>
            </div>

            {/* Messages Area */}
            <div className="flex-1 overflow-y-auto scroll-smooth">
                <div className="max-w-4xl mx-auto py-8">
                    {messages.length === 0 && (
                        <div className="flex h-full min-h-[400px] flex-col items-center justify-center text-gray-400 space-y-4">
                            <div className="h-16 w-16 bg-gray-50 rounded-2xl flex items-center justify-center transform rotate-3">
                                <Activity className="h-8 w-8 text-indigo-500" />
                            </div>
                            <div className="text-center">
                                <h3 className="text-lg font-semibold text-gray-900">OpenCode Studio</h3>
                                <p className="text-sm mt-1">Ready to assist. Type a message below.</p>
                            </div>
                        </div>
                    )}

                    {messages.map((msg, i) => (
                        <MessageBubble key={i} message={msg} />
                    ))}

                    {/* Streaming Preview Bubble */}
                    {sessionStatus === 'busy' && streamingContent && (
                        <MessageBubble
                            message={{
                                role: 'assistant',
                                parts: [{ type: 'text', text: streamingContent }]
                            }}
                            isStreaming={true}
                        />
                    )}

                    {/* Status Indicator (Thinking) */}
                    {sessionStatus === 'busy' && !streamingContent && (
                        <div className="px-8 py-4">
                            <div className="flex items-center space-x-2 text-gray-400 text-sm animate-pulse">
                                <div className="h-2 w-2 bg-indigo-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                                <div className="h-2 w-2 bg-indigo-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                                <div className="h-2 w-2 bg-indigo-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                                <span className="ml-2 font-medium">Processing...</span>
                            </div>
                        </div>
                    )}

                    <div ref={bottomRef} className="h-4" />
                </div>
            </div>

            {/* Input Area */}
            <div className="flex-shrink-0 p-6 bg-white border-t border-gray-100 z-20">
                <div className="max-w-3xl mx-auto">
                    <div className="relative flex items-center bg-white rounded-2xl shadow-sm border border-gray-200 focus-within:shadow-md focus-within:border-indigo-300 transition-all p-2 gap-2">

                        {/* Styled Input */}
                        <Input
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={handleKeyDown}
                            placeholder="Message OpenCode..."
                            className="flex-1 border-0 bg-transparent shadow-none focus-visible:ring-0 text-base py-3 px-4 h-auto placeholder:text-gray-400 min-h-[44px]"
                            disabled={sessionStatus === 'busy'}
                            autoFocus
                        />

                        {/* Action Component */}
                        <div className="flex items-center space-x-2 pr-1">
                            {/* Optional Attachment Button placeholder 
                             <Button variant="ghost" size="icon" className="text-gray-400 hover:text-gray-600">
                                 <Paperclip className="h-5 w-5" />
                             </Button>
                             */}

                            {sessionStatus === 'busy' ? (
                                <Button
                                    variant="destructive"
                                    size="icon"
                                    onClick={abort}
                                    className="h-9 w-9 rounded-xl opacity-90 hover:opacity-100 transition-opacity"
                                    title="Abort generation"
                                >
                                    <Square className="h-4 w-4 fill-current" />
                                </Button>
                            ) : (
                                <Button
                                    onClick={handleSend}
                                    disabled={!input.trim()}
                                    size="icon"
                                    className={cn(
                                        "h-9 w-9 rounded-xl transition-all duration-300 transform",
                                        input.trim()
                                            ? "bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm hover:scale-105"
                                            : "bg-gray-100 text-gray-300"
                                    )}
                                >
                                    <Send className="h-4 w-4 ml-0.5" />
                                </Button>
                            )}
                        </div>
                    </div>
                    <div className="text-center mt-3">
                        <p className="text-[10px] text-gray-400">
                            AI can make mistakes. Please verify important coding tasks.
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
}
