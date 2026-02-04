'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Prompt } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import {
    Card,
    CardContent,
    CardHeader,
    CardTitle
} from '@/components/ui/Card';
import { Plus, Pencil, Trash2, MessageSquare } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

export default function PromptListPage() {
    const router = useRouter();
    const queryClient = useQueryClient();

    // Fetch prompts
    const { data: prompts, isLoading, isError } = useQuery({
        queryKey: ['prompts'],
        queryFn: () => api.get<Prompt[]>('/api/prompts'),
    });

    // Delete prompt mutation
    const deleteMutation = useMutation({
        mutationFn: (name: string) => api.delete(`/api/prompts/${name}`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['prompts'] });
        },
    });

    if (isLoading) {
        return <div className="flex h-64 items-center justify-center">Loading prompts...</div>;
    }

    if (isError) {
        return <div className="text-red-500">Error loading prompts.</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-bold tracking-tight">Prompts</h1>
                <Button onClick={() => router.push('/prompts/new')}>
                    <Plus className="mr-2 h-4 w-4" />
                    Create Prompt
                </Button>
            </div>

            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {prompts?.map((prompt) => (
                    <Card key={prompt.name} className="hover:shadow-md transition-shadow">
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">
                                {prompt.name}
                            </CardTitle>
                            <MessageSquare className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <p className="text-xs text-muted-foreground mt-1 line-clamp-3">
                                {prompt.content}
                            </p>

                            <div className="flex items-center justify-end space-x-2 mt-4">
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => router.push(`/prompts/${prompt.name}`)}
                                >
                                    <Pencil className="h-3 w-3 mr-1" />
                                    Edit
                                </Button>
                                <Button
                                    variant="destructive"
                                    size="sm"
                                    onClick={() => {
                                        if (confirm(`Delete prompt ${prompt.name}?`)) {
                                            deleteMutation.mutate(prompt.name);
                                        }
                                    }}
                                >
                                    <Trash2 className="h-3 w-3" />
                                </Button>
                            </div>
                        </CardContent>
                    </Card>
                ))}

                {prompts?.length === 0 && (
                    <div className="col-span-full text-center text-gray-500 py-10">
                        No prompts found. Create your first one.
                    </div>
                )}
            </div>
        </div>
    );
}
