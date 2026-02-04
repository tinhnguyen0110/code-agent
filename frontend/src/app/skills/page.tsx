'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Skill } from '@/lib/types';
import { Button } from '@/components/ui/Button';
import {
    Card,
    CardContent,
    CardHeader,
    CardTitle
} from '@/components/ui/Card';
import { Plus, Pencil, Trash2, Terminal } from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

export default function SkillListPage() {
    const router = useRouter();
    const queryClient = useQueryClient();

    // Fetch skills
    const { data: skills, isLoading, isError } = useQuery({
        queryKey: ['skills'],
        queryFn: () => api.get<Skill[]>('/api/skills'),
    });

    // Delete skill mutation
    const deleteMutation = useMutation({
        mutationFn: (name: string) => api.delete(`/api/skills/${name}`),
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['skills'] });
        },
    });

    if (isLoading) {
        return <div className="flex h-64 items-center justify-center">Loading skills...</div>;
    }

    if (isError) {
        return <div className="text-red-500">Error loading skills.</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <h1 className="text-3xl font-bold tracking-tight">Skills</h1>
                <Button onClick={() => router.push('/skills/new')}>
                    <Plus className="mr-2 h-4 w-4" />
                    Create Skill
                </Button>
            </div>

            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                {skills?.map((skill) => (
                    <Card key={skill.name} className="hover:shadow-md transition-shadow">
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">
                                {skill.name}
                            </CardTitle>
                            <Terminal className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                                {skill.description || 'No description'}
                            </p>
                            <div className="flex flex-wrap gap-1 mt-2">
                                {skill.tools?.slice(0, 3).map(t => (
                                    <span key={t} className="inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-semibold bg-gray-100 text-gray-900 border-gray-200">
                                        {t}
                                    </span>
                                ))}
                                {(skill.tools?.length || 0) > 3 && (
                                    <span className="text-xs text-gray-400">+{skill.tools.length - 3} more</span>
                                )}
                            </div>

                            <div className="flex items-center justify-end space-x-2 mt-4">
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => router.push(`/skills/${skill.name}`)}
                                >
                                    <Pencil className="h-3 w-3 mr-1" />
                                    Edit
                                </Button>
                                <Button
                                    variant="destructive"
                                    size="sm"
                                    onClick={() => {
                                        if (confirm(`Delete skill ${skill.name}?`)) {
                                            deleteMutation.mutate(skill.name);
                                        }
                                    }}
                                >
                                    <Trash2 className="h-3 w-3" />
                                </Button>
                            </div>
                        </CardContent>
                    </Card>
                ))}

                {skills?.length === 0 && (
                    <div className="col-span-full text-center text-gray-500 py-10">
                        No skills found. Create your first one.
                    </div>
                )}
            </div>
        </div>
    );
}
