'use client';

import { AgentForm } from '@/components/agents/AgentForm';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Agent } from '@/lib/types';
import { useParams } from 'next/navigation';

export default function EditAgentPage() {
    const params = useParams();
    const name = params?.name as string;

    const { data: agent, isLoading, isError } = useQuery({
        queryKey: ['agent', name],
        queryFn: () => api.get<Agent>(`/api/agents/${name}`),
        enabled: !!name,
    });

    if (isLoading) return <div>Loading...</div>;
    if (isError) return <div>Error loading agent</div>;

    return <AgentForm isNew={false} initialData={agent} />;
}
