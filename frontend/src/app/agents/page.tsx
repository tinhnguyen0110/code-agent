'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Agent } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import {
    Card,
    CardContent,
    CardHeader,
    CardTitle
} from '@/components/ui/Card';
import { Plus, Pencil, Trash2, Bot } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

export default function AgentListPage() {
    const router = useRouter();
    const queryClient = useQueryClient();

    // Fetch agents
    const { data: agents, isLoading, isError } = useQuery({
        queryKey: ['agents'],
        queryFn: () => api.get<Agent[]>('/api/agents'),
    });

    // Delete agent mutation
    const deleteMutation = useMutation({
        mutationFn: (name: string) => api.delete(`/api/agents/${name}`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['agents'] });
        },
    });

    if (isLoading) {
        return <div className="flex h-64 items-center justify-center">Loading agents...</div>;
    }

    if (isError) {
        return <div className="text-red-500">Error loading agents. backend might be down.</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-bold tracking-tight">Agents</h1>
                <Button onClick={() => router.push('/agents/new')}>
                    <Plus className="mr-2 h-4 w-4" />
                    Create Agent
                </Button>
            </div>

            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {agents?.map((agent) => (
                    <Card key={agent.name} className="hover:shadow-md transition-shadow">
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">
                                {agent.name}
                            </CardTitle>
                            <Bot className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold truncate">{agent.model}</div>
                            <p className="text-xs text-muted-foreground mt-1 text-gray-500">
                                Temp: {agent.temperature} | Tools: {Object.values(agent.tools || {}).filter(Boolean).length}
                            </p>

                            <div className="flex items-center justify-end space-x-2 mt-4">
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => router.push(`/agents/${agent.name}`)}
                                >
                                    <Pencil className="h-3 w-3 mr-1" />
                                    Edit
                                </Button>
                                <Button
                                    variant="destructive"
                                    size="sm"
                                    onClick={() => {
                                        if (confirm(`Delete agent ${agent.name}?`)) {
                                            deleteMutation.mutate(agent.name);
                                        }
                                    }}
                                >
                                    <Trash2 className="h-3 w-3" />
                                </Button>
                            </div>
                        </CardContent>
                    </Card>
                ))}

                {agents?.length === 0 && (
                    <div className="col-span-full text-center text-gray-500 py-10">
                        No agents found. Create your first one.
                    </div>
                )}
            </div>
        </div>
    );
}
