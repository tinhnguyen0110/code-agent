'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Agent } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card, CardContent } from '@/components/ui/Card';
import Editor from '@monaco-editor/react';
import { ArrowLeft, Save } from 'lucide-react';

interface AgentFormProps {
    initialData?: Agent;
    isNew?: boolean;
}

const DEFAULT_AGENT: Agent = {
    name: '',
    model: 'opencode/minimax-m2.1-free',
    temperature: 0.0,
    maxIterations: 20,
    systemPrompt: '',
    tools: {},
    permissions: {},
};

export function AgentForm({ initialData, isNew = false }: AgentFormProps) {
    const router = useRouter();
    const queryClient = useQueryClient();
    const [formData, setFormData] = useState<Agent>(initialData || DEFAULT_AGENT);
    const [isSaving, setIsSaving] = useState(false);

    useEffect(() => {
        if (initialData) {
            setFormData(initialData);
        }
    }, [initialData]);

    const saveMutation = useMutation({
        mutationFn: async (data: Agent) => {
            if (isNew) {
                return api.post(`/api/agents/${data.name}`, data);
            } else {
                return api.put(`/api/agents/${data.name}`, data);
            }
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['agents'] });
            router.push('/agents');
        },
        onError: (error: any) => {
            alert(`Error saving agent: ${error.message}`);
        },
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        setIsSaving(true);
        saveMutation.mutate(formData);
        setIsSaving(false);
    };

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div className="flex items-center space-x-4">
                    <Button variant="ghost" size="icon" onClick={() => router.back()}>
                        <ArrowLeft className="h-5 w-5" />
                    </Button>
                    <h1 className="text-2xl font-bold tracking-tight">
                        {isNew ? 'Create Agent' : `Edit Agent: ${formData.name}`}
                    </h1>
                </div>
                <div className="flex items-center space-x-2">
                    <Button variant="outline" onClick={() => router.back()}>
                        Cancel
                    </Button>
                    <Button onClick={handleSubmit} disabled={saveMutation.isPending}>
                        <Save className="mr-2 h-4 w-4" />
                        {saveMutation.isPending ? 'Saving...' : 'Save Agent'}
                    </Button>
                </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-3">
                {/* Left Column: Metadata */}
                <div className="lg:col-span-1 space-y-6">
                    <Card>
                        <CardContent className="p-6 space-y-4">
                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Name</label>
                                <Input
                                    disabled={!isNew} // Name is ID, cannot change on edit
                                    value={formData.name}
                                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                                    placeholder="e.g. coder-agent"
                                />
                            </div>

                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Model</label>
                                <Input
                                    value={formData.model}
                                    onChange={(e) => setFormData({ ...formData, model: e.target.value })}
                                    placeholder="Provider/Model ID"
                                />
                            </div>

                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Temperature ({formData.temperature})</label>
                                <input
                                    type="range"
                                    min="0"
                                    max="1"
                                    step="0.1"
                                    className="w-full"
                                    value={formData.temperature}
                                    onChange={(e) => setFormData({ ...formData, temperature: parseFloat(e.target.value) })}
                                />
                            </div>

                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Max Iterations</label>
                                <Input
                                    type="number"
                                    value={formData.maxIterations}
                                    onChange={(e) => setFormData({ ...formData, maxIterations: parseInt(e.target.value) })}
                                />
                            </div>
                        </CardContent>
                    </Card>
                </div>

                {/* Right Column: Prompt Editor */}
                <div className="lg:col-span-2">
                    <Card className="h-full min-h-[500px] flex flex-col">
                        <div className="p-4 border-b">
                            <h3 className="font-semibold">System Prompt</h3>
                        </div>
                        <div className="flex-1 p-0">
                            <Editor
                                height="100%"
                                defaultLanguage="markdown"
                                value={formData.systemPrompt}
                                onChange={(value) => setFormData({ ...formData, systemPrompt: value || '' })}
                                options={{
                                    minimap: { enabled: false },
                                    scrollBeyondLastLine: false,
                                    wordWrap: 'on',
                                    padding: { top: 16, bottom: 16 }
                                }}
                            />
                        </div>
                    </Card>
                </div>
            </div>
        </div>
    );
}
