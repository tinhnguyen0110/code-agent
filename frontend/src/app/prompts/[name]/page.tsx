'use client';

import { PromptForm } from '@/components/prompts/PromptForm';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Prompt } from '@/lib/types';
import { useParams } from 'next/navigation';

export default function EditPromptPage() {
    const params = useParams();
    const name = params?.name as string;

    const { data: prompt, isLoading, isError } = useQuery({
        queryKey: ['prompt', name],
        queryFn: () => api.get<Prompt>(`/api/prompts/${name}`),
        enabled: !!name,
    });

    if (isLoading) return <div>Loading...</div>;
    if (isError) return <div>Error loading prompt</div>;

    return <PromptForm isNew={false} initialData={prompt} />;
}
