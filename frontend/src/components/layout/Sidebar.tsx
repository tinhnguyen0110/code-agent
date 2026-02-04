'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
    Bot,
    Terminal,
    MessageSquare,
    Workflow,
    Settings,
    Home,
    MessageCircle
} from 'lucide-react';
import { cn } from '@/lib/utils';

const navigation = [
    { name: 'Dashboard', href: '/', icon: Home },
    { name: 'Chat', href: '/chat', icon: MessageCircle }, // Added Chat Link
    { name: 'Agents', href: '/agents', icon: Bot },
    { name: 'Skills', href: '/skills', icon: Terminal },
    { name: 'Prompts', href: '/prompts', icon: MessageSquare },
    { name: 'Workflows', href: '/workflows', icon: Workflow },
];

export function Sidebar() {
    const pathname = usePathname();

    return (
        <div className="flex h-full w-64 flex-col border-r bg-gray-900 text-white">
            <div className="flex h-16 items-center px-6 font-bold text-xl tracking-tight">
                OpenCode Studio
            </div>
            <nav className="flex-1 space-y-1 px-2 py-4">
                {navigation.map((item) => {
                    const isActive = pathname === item.href;
                    return (
                        <Link
                            key={item.name}
                            href={item.href}
                            className={cn(
                                'group flex items-center rounded-md px-2 py-2 text-sm font-medium transition-colors',
                                isActive
                                    ? 'bg-gray-800 text-white'
                                    : 'text-gray-300 hover:bg-gray-800 hover:text-white'
                            )}
                        >
                            <item.icon
                                className={cn('mr-3 h-5 w-5 flex-shrink-0', isActive ? 'text-white' : 'text-gray-400 group-hover:text-white')}
                                aria-hidden="true"
                            />
                            {item.name}
                        </Link>
                    );
                })}
            </nav>
            <div className="border-t border-gray-800 p-4">
                <div className="text-xs text-gray-500">Phase 4: Chat UI</div>
            </div>
        </div>
    );
}
