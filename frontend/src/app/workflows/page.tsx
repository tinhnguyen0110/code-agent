'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Workflow } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import {
    Card,
    CardContent,
    CardHeader,
    CardTitle
} from '@/components/ui/Card';
import { Plus, Pencil, Trash2, Workflow as WorkflowIcon, Play } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

export default function WorkflowListPage() {
    const router = useRouter();
    const queryClient = useQueryClient();

    // Fetch workflows
    const { data: workflows, isLoading, isError } = useQuery({
        queryKey: ['workflows'],
        queryFn: () => api.get<Workflow[]>('/api/workflows'),
    });

    // Delete workflow mutation
    const deleteMutation = useMutation({
        mutationFn: (name: string) => api.delete(`/api/workflows/${name}`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['workflows'] });
        },
    });

    // Execute workflow mutation (stub)
    const executeMutation = useMutation({
        mutationFn: (name: string) => api.post(`/api/workflows/${name}/execute`, {}),
        onSuccess: (data: any) => {
            alert(`Workflow started! Status: ${data.status}`);
        },
        onError: (error: any) => {
            alert(`Error starting workflow: ${error.message}`);
        },
    });

    if (isLoading) {
        return <div className="flex h-64 items-center justify-center">Loading workflows...</div>;
    }

    if (isError) {
        return <div className="text-red-500">Error loading workflows.</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-bold tracking-tight">Workflows</h1>
                <Button onClick={() => router.push('/workflows/new')}>
                    <Plus className="mr-2 h-4 w-4" />
                    Create Workflow
                </Button>
            </div>

            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {workflows?.map((workflow) => (
                    <Card key={workflow.name} className="hover:shadow-md transition-shadow">
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">
                                {workflow.name}
                            </CardTitle>
                            <WorkflowIcon className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                                {workflow.description || 'No description'}
                            </p>
                            <p className="text-xs font-semibold mt-2 text-blue-600">
                                {workflow.steps?.length || 0} Steps
                            </p>

                            <div className="flex items-center justify-end space-x-2 mt-4">
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="text-green-600 hover:text-green-700 hover:bg-green-50"
                                    onClick={() => executeMutation.mutate(workflow.name)}
                                >
                                    <Play className="h-3 w-3 mr-1" />
                                    Run
                                </Button>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => router.push(`/workflows/${workflow.name}`)}
                                >
                                    <Pencil className="h-3 w-3 mr-1" />
                                    Edit
                                </Button>
                                <Button
                                    variant="destructive"
                                    size="sm"
                                    onClick={() => {
                                        if (confirm(`Delete workflow ${workflow.name}?`)) {
                                            deleteMutation.mutate(workflow.name);
                                        }
                                    }}
                                >
                                    <Trash2 className="h-3 w-3" />
                                </Button>
                            </div>
                        </CardContent>
                    </Card>
                ))}

                {workflows?.length === 0 && (
                    <div className="col-span-full text-center text-gray-500 py-10">
                        No workflows found. Create your first one.
                    </div>
                )}
            </div>
        </div>
    );
}
