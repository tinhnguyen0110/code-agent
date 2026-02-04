'use client';

import { useState, useEffect, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Prompt } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card, CardContent } from '@/components/ui/Card';
import Editor from '@monaco-editor/react';
import { ArrowLeft, Save, Eye } from 'lucide-react';

interface PromptFormProps {
    initialData?: Prompt;
    isNew?: boolean;
}

const DEFAULT_PROMPT: Prompt = {
    name: '',
    content: '',
};

export function PromptForm({ initialData, isNew = false }: PromptFormProps) {
    const router = useRouter();
    const queryClient = useQueryClient();
    const [formData, setFormData] = useState<Prompt>(initialData || DEFAULT_PROMPT);
    const [isSaving, setIsSaving] = useState(false);
    const [testVariables, setTestVariables] = useState<Record<string, string>>({});

    useEffect(() => {
        if (initialData) {
            setFormData(initialData);
        }
    }, [initialData]);

    // Extract variables like {{variable_name}}
    const extractedVariables = useMemo(() => {
        const regex = /\{\{([^}]+)\}\}/g;
        const matches = Array.from(formData.content.matchAll(regex)).map(m => m[1].trim());
        return Array.from(new Set(matches));
    }, [formData.content]);

    // Preview content with replaced variables
    const previewContent = useMemo(() => {
        let content = formData.content;
        extractedVariables.forEach(v => {
            content = content.replace(new RegExp(`\\{\\{\\s*${v}\\s*\\}\\}`, 'g'), testVariables[v] || `[${v}]`);
        });
        return content;
    }, [formData.content, extractedVariables, testVariables]);

    const saveMutation = useMutation({
        mutationFn: async (data: Prompt) => {
            if (isNew) {
                return api.post(`/api/prompts/${data.name}`, data);
            } else {
                return api.put(`/api/prompts/${data.name}`, data);
            }
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['prompts'] });
            router.push('/prompts');
        },
        onError: (error: any) => {
            alert(`Error saving prompt: ${error.message}`);
        },
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        setIsSaving(true);
        saveMutation.mutate(formData);
        setIsSaving(false);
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
                        {isNew ? 'Create Prompt' : `Edit Prompt: ${formData.name}`}
                    </h1>
                </div>
                <div className="flex items-center space-x-2">
                    <Button variant="outline" onClick={() => router.back()}>
                        Cancel
                    </Button>
                    <Button onClick={handleSubmit} disabled={saveMutation.isPending}>
                        <Save className="mr-2 h-4 w-4" />
                        {saveMutation.isPending ? 'Saving...' : 'Save Prompt'}
                    </Button>
                </div>
            </div>

            <div className="flex-1 grid grid-cols-1 lg:grid-cols-2 gap-6 min-h-0">

                {/* Left: Editor */}
                <div className="flex flex-col space-y-4 h-full">
                    <Card className="flex-shrink-0">
                        <CardContent className="p-4">
                            <label className="text-sm font-medium leading-none mb-2 block">Name</label>
                            <Input
                                disabled={!isNew}
                                value={formData.name}
                                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                                placeholder="e.g. code-review"
                            />
                        </CardContent>
                    </Card>

                    <Card className="flex-1 flex flex-col min-h-0">
                        <div className="p-4 border-b bg-gray-50">
                            <h3 className="font-semibold text-sm">Template Editor (Markdown)</h3>
                        </div>
                        <div className="flex-1 p-0">
                            <Editor
                                height="100%"
                                defaultLanguage="markdown"
                                value={formData.content}
                                onChange={(value) => setFormData({ ...formData, content: value || '' })}
                                options={{
                                    minimap: { enabled: false },
                                    wordWrap: 'on',
                                    padding: { top: 16, bottom: 16 }
                                }}
                            />
                        </div>
                    </Card>
                </div>

                {/* Right: Preview & Variables */}
                <div className="flex flex-col space-y-4 h-full">
                    {extractedVariables.length > 0 && (
                        <Card className="flex-shrink-0">
                            <CardContent className="p-4 space-y-2">
                                <h3 className="text-sm font-semibold mb-2">Test Variables</h3>
                                <div className="grid grid-cols-2 gap-2">
                                    {extractedVariables.map(v => (
                                        <div key={v}>
                                            <label className="text-xs text-muted-foreground block mb-1">{v}</label>
                                            <Input
                                                size={10}
                                                placeholder={`Value for ${v}`}
                                                value={testVariables[v] || ''}
                                                onChange={(e) => setTestVariables({ ...testVariables, [v]: e.target.value })}
                                                className="h-8 text-xs"
                                            />
                                        </div>
                                    ))}
                                </div>
                            </CardContent>
                        </Card>
                    )}

                    <Card className="flex-1 flex flex-col min-h-0 bg-gray-50">
                        <div className="p-4 border-b flex items-center space-x-2">
                            <Eye className="h-4 w-4" />
                            <h3 className="font-semibold text-sm">Live Preview</h3>
                        </div>
                        <div className="flex-1 p-6 overflow-auto prose prose-sm max-w-none dark:prose-invert">
                            <pre className="whitespace-pre-wrap font-sans text-sm">{previewContent}</pre>
                        </div>
                    </Card>
                </div>

            </div>
        </div>
    );
}
