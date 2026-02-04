'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Skill, Prompt } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card, CardContent } from '@/components/ui/Card';
import { ArrowLeft, Save, Plus, X } from 'lucide-react';

interface SkillFormProps {
    initialData?: Skill;
    isNew?: boolean;
}

const DEFAULT_SKILL: Skill = {
    name: '',
    description: '',
    tools: [],
    promptTemplate: '',
    contextFiles: [],
    tags: [],
};

export function SkillForm({ initialData, isNew = false }: SkillFormProps) {
    const router = useRouter();
    const queryClient = useQueryClient();
    const [formData, setFormData] = useState<Skill>(initialData || DEFAULT_SKILL);
    const [isSaving, setIsSaving] = useState(false);
    const [newTool, setNewTool] = useState('');

    // Fetch available prompts for dropdown
    const { data: prompts } = useQuery({
        queryKey: ['prompts'],
        queryFn: () => api.get<Prompt[]>('/api/prompts'),
    });

    useEffect(() => {
        if (initialData) {
            setFormData(initialData);
        }
    }, [initialData]);

    const saveMutation = useMutation({
        mutationFn: async (data: Skill) => {
            if (isNew) {
                return api.post(`/api/skills/${data.name}`, data);
            } else {
                return api.put(`/api/skills/${data.name}`, data);
            }
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['skills'] });
            router.push('/skills');
        },
        onError: (error: any) => {
            alert(`Error saving skill: ${error.message}`);
        },
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        setIsSaving(true);
        saveMutation.mutate(formData);
        setIsSaving(false);
    };

    const addTool = () => {
        if (newTool.trim() && !formData.tools.includes(newTool.trim())) {
            setFormData({
                ...formData,
                tools: [...formData.tools, newTool.trim()]
            });
            setNewTool('');
        }
    };

    const removeTool = (tool: string) => {
        setFormData({
            ...formData,
            tools: formData.tools.filter(t => t !== tool)
        });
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
                        {isNew ? 'Create Skill' : `Edit Skill: ${formData.name}`}
                    </h1>
                </div>
                <div className="flex items-center space-x-2">
                    <Button variant="outline" onClick={() => router.back()}>
                        Cancel
                    </Button>
                    <Button onClick={handleSubmit} disabled={saveMutation.isPending}>
                        <Save className="mr-2 h-4 w-4" />
                        {saveMutation.isPending ? 'Saving...' : 'Save Skill'}
                    </Button>
                </div>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
                <div className="space-y-6">
                    <Card>
                        <CardContent className="p-6 space-y-4">
                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Name</label>
                                <Input
                                    disabled={!isNew}
                                    value={formData.name}
                                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                                    placeholder="e.g. code-analysis"
                                />
                            </div>

                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Description</label>
                                <Input
                                    value={formData.description}
                                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                                    placeholder="Brief description of the skill"
                                />
                            </div>

                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Prompt Template</label>
                                <select
                                    className="flex h-9 w-full rounded-md border border-gray-200 bg-transparent px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-gray-950"
                                    value={formData.promptTemplate}
                                    onChange={(e) => setFormData({ ...formData, promptTemplate: e.target.value })}
                                >
                                    <option value="">Select a template...</option>
                                    {prompts?.map(p => (
                                        <option key={p.name} value={p.name}>{p.name}</option>
                                    ))}
                                </select>
                            </div>
                        </CardContent>
                    </Card>
                </div>

                <div className="space-y-6">
                    <Card>
                        <CardContent className="p-6 space-y-4">
                            <div>
                                <label className="text-sm font-medium leading-none mb-2 block">Tools</label>
                                <div className="flex space-x-2 mb-2">
                                    <Input
                                        value={newTool}
                                        onChange={(e) => setNewTool(e.target.value)}
                                        placeholder="Add tool (e.g. glob, grep)"
                                        onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTool())}
                                    />
                                    <Button type="button" onClick={addTool} size="sm" variant="outline">
                                        <Plus className="h-4 w-4" />
                                    </Button>
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    {formData.tools.map(tool => (
                                        <span key={tool} className="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold bg-blue-50 text-blue-900 border-blue-200">
                                            {tool}
                                            <button
                                                onClick={() => removeTool(tool)}
                                                className="ml-1 text-blue-600 hover:text-blue-800 focus:outline-none"
                                            >
                                                <X className="h-3 w-3" />
                                            </button>
                                        </span>
                                    ))}
                                    {formData.tools.length === 0 && (
                                        <span className="text-sm text-gray-400 italic">No tools assigned</span>
                                    )}
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                </div>
            </div>
        </div>
    );
}
