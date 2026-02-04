'use client';

import { WorkflowForm } from '@/components/workflows/WorkflowForm';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Workflow } from '@/lib/types';
import { useParams } from 'next/navigation';

export default function EditWorkflowPage() {
    const params = useParams();
    const name = params?.name as string;

    const { data: workflow, isLoading, isError } = useQuery({
        queryKey: ['workflow', name],
        queryFn: () => api.get<Workflow>(`/api/workflows/${name}`),
        enabled: !!name,
    });

    if (isLoading) return <div>Loading...</div>;
    if (isError) return <div>Error loading workflow</div>;

    return <WorkflowForm isNew={false} initialData={workflow} />;
}
