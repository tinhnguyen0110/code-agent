import { Message, MessagePart } from '@/lib/types';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { cn } from '@/lib/utils';
import { Bot, User, Terminal, CheckCircle2, Cpu } from 'lucide-react';

interface MessageBubbleProps {
    message: Message;
    isStreaming?: boolean;
}

export function MessageBubble({ message, isStreaming }: MessageBubbleProps) {
    const isUser = message.role === 'user';

    return (
        <div className={cn(
            "group flex w-full space-x-3 py-6 px-4 md:px-8 hover:bg-gray-50/50 transition-colors",
            isUser ? "bg-white" : ""
        )}>

            {/* Avatar */}
            <div className="flex-shrink-0 flex flex-col items-center">
                {isUser ? (
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gray-200 text-gray-700">
                        <User className="h-5 w-5" />
                    </div>
                ) : (
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-sm">
                        <Bot className="h-5 w-5" />
                    </div>
                )}
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0 space-y-2">
                <div className="flex items-center space-x-2">
                    <span className="text-sm font-semibold text-gray-900">
                        {isUser ? 'You' : 'OpenCode'}
                    </span>
                    <span className="text-xs text-gray-400">
                        {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                </div>

                <div className="prose prose-slate prose-sm max-w-none break-words dark:prose-invert">
                    {message.parts.map((part, idx) => (
                        <div key={idx} className="mb-2 last:mb-0">

                            {/* Text Part */}
                            {part.type === 'text' && (
                                <ReactMarkdown
                                    components={{
                                        code({ node, inline, className, children, ...props }: any) {
                                            const match = /language-(\w+)/.exec(className || '')
                                            return !inline && match ? (
                                                <div className="relative rounded-md overflow-hidden my-2 border border-gray-200 shadow-sm">
                                                    <div className="bg-gray-100 px-3 py-1.5 text-xs font-mono text-gray-600 border-b border-gray-200 flex justify-between">
                                                        <span>{match[1]}</span>
                                                        <span>Code</span>
                                                    </div>
                                                    <SyntaxHighlighter
                                                        {...props}
                                                        style={oneDark}
                                                        language={match[1]}
                                                        PreTag="div"
                                                        customStyle={{ margin: 0, borderRadius: 0 }}
                                                    >{String(children).replace(/\n$/, '')}</SyntaxHighlighter>
                                                </div>
                                            ) : (
                                                <code {...props} className={cn(className, "bg-gray-100 text-pink-600 px-1 py-0.5 rounded font-mono text-sm")}>
                                                    {children}
                                                </code>
                                            )
                                        }
                                    }}
                                >
                                    {part.text || ''}
                                </ReactMarkdown>
                            )}

                            {/* Tool Use Part */}
                            {part.type === 'tool_use' && (
                                <div className="my-2 rounded-lg border border-gray-200 bg-gray-50/50 overflow-hidden shadow-sm">
                                    <div className="bg-gray-100/50 px-3 py-2 flex items-center justify-between border-b border-gray-200">
                                        <div className="flex items-center space-x-2">
                                            <Terminal className="h-4 w-4 text-indigo-500" />
                                            <span className="text-xs font-medium text-gray-700 font-mono">
                                                Use: {part.tool_name}
                                            </span>
                                        </div>
                                    </div>
                                    <div className="p-3 font-mono text-xs text-gray-600 overflow-x-auto bg-white">
                                        <pre>{JSON.stringify(part.tool_args, null, 2)}</pre>
                                    </div>
                                </div>
                            )}

                            {/* Tool Result Part */}
                            {part.type === 'tool_result' && (
                                <div className="my-2 rounded-lg border border-emerald-200 bg-emerald-50/20 overflow-hidden shadow-sm">
                                    <div className="bg-emerald-50 px-3 py-2 flex items-center space-x-2 border-b border-emerald-100">
                                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                                        <span className="text-xs font-medium text-emerald-800 font-mono">Result</span>
                                    </div>
                                    <div className="p-3 font-mono text-xs text-gray-700 bg-white/50 overflow-x-auto max-h-60">
                                        <pre>{typeof part.result === 'string' ? part.result : JSON.stringify(part.result, null, 2)}</pre>
                                    </div>
                                </div>
                            )}

                            {/* Reasoning Part */}
                            {part.type === 'reasoning' && (
                                <div className="my-2 flex items-start space-x-2 rounded-md bg-amber-50 p-3 pr-8 text-amber-900 border border-amber-100">
                                    <Cpu className="h-4 w-4 mt-0.5 flex-shrink-0 text-amber-600" />
                                    <div className="text-xs">
                                        <span className="font-semibold block mb-1 text-amber-700">Thinking Process</span>
                                        <div className="whitespace-pre-wrap font-mono text-amber-800/80">{part.text}</div>
                                    </div>
                                </div>
                            )}

                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
