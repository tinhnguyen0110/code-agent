'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Workflow, Agent } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card, CardContent } from '@/components/ui/Card';
import { ArrowLeft, Save, Plus, X } from 'lucide-react';
import Editor from '@monaco-editor/react';

interface WorkflowFormProps {
    initialData?: Workflow;
    isNew?: boolean;
}

const DEFAULT_WORKFLOW: Workflow = {
    name: '',
    description: '',
    steps: [],
};

export function WorkflowForm({ initialData, isNew = false }: WorkflowFormProps) {
    const router = useRouter();
    const queryClient = useQueryClient();
    const [name, setName] = useState('');
    const [description, setDescription] = useState('');
    const [jsonConfig, setJsonConfig] = useState(JSON.stringify(DEFAULT_WORKFLOW, null, 2));
    const [isSaving, setIsSaving] = useState(false);

    useEffect(() => {
        if (initialData) {
            setName(initialData.name);
            setDescription(initialData.description);
            setJsonConfig(JSON.stringify(initialData, null, 2));
        }
    }, [initialData]);

    const saveMutation = useMutation({
        mutationFn: async (data: Workflow) => {
            // Ensure name in body matches name in state
            const payload = { ...data, name };
            if (isNew) {
                return api.post(`/api/workflows/${name}`, payload);
            } else {
                return api.put(`/api/workflows/${name}`, payload);
            }
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['workflows'] });
            router.push('/workflows');
        },
        onError: (error: any) => {
            alert(`Error saving workflow: ${error.message}`);
        },
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const parsed = JSON.parse(jsonConfig);
            setIsSaving(true);
            saveMutation.mutate(parsed);
            setIsSaving(false);
        } catch (e) {
            alert("Invalid JSON configuration");
        }
    };

    return (
        <div className="space-y-6 h-[calc(100vh-100px)] flex flex-col">
            {/* Header */}
            <div className="flex items-center justify-between flex-shrink-0">
                <div className="flex items-center space-x-4">
                    <Button variant="ghost" size="icon" onClick={() => router.back()}>
                        <ArrowLeft className="h-5 w-5" />
                    </Button>
                    <h1 className="text-2xl font-bold tracking-tight">
                        {isNew ? 'Create Workflow' : `Edit Workflow: ${name}`}
                    </h1>
                </div>
                <div className="flex items-center space-x-2">
                    <Button variant="outline" onClick={() => router.back()}>
                        Cancel
                    </Button>
                    <Button onClick={handleSubmit} disabled={saveMutation.isPending}>
                        <Save className="mr-2 h-4 w-4" />
                        {saveMutation.isPending ? 'Saving...' : 'Save Workflow'}
                    </Button>
                </div>
            </div>

            <div className="flex-1 grid grid-cols-1 gap-6 min-h-0">
                <div className="flex flex-col space-y-4 h-full">
                    <Card className="flex-shrink-0">
                        <CardContent className="p-4 space-y-4">
                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Name</label>
                                <Input
                                    disabled={!isNew}
                                    value={name}
                                    onChange={(e) => {
                                        setName(e.target.value);
                                        // Update JSON as well for convenience, though user can edit JSON directly
                                        try {
                                            const current = JSON.parse(jsonConfig);
                                            current.name = e.target.value;
                                            setJsonConfig(JSON.stringify(current, null, 2));
                                        } catch (e) { }
                                    }}
                                    placeholder="e.g. daily-report"
                                />
                            </div>
                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Description</label>
                                <Input
                                    value={description}
                                    onChange={(e) => {
                                        setDescription(e.target.value);
                                        try {
                                            const current = JSON.parse(jsonConfig);
                                            current.description = e.target.value;
                                            setJsonConfig(JSON.stringify(current, null, 2));
                                        } catch (e) { }
                                    }}
                                    placeholder="Workflow description"
                                />
                            </div>
                        </CardContent>
                    </Card>

                    <Card className="flex-1 flex flex-col min-h-0">
                        <div className="p-4 border-b bg-gray-50 flex justify-between items-center">
                            <h3 className="font-semibold text-sm">Workflow Configuration (JSON)</h3>
                            <span className="text-xs text-gray-500">Visual editor coming in Phase 6</span>
                        </div>
                        <div className="flex-1 p-0">
                            <Editor
                                height="100%"
                                defaultLanguage="json"
                                value={jsonConfig}
                                onChange={(value) => setJsonConfig(value || '')}
                                options={{
                                    minimap: { enabled: false },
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
