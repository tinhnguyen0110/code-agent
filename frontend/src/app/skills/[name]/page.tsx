'use client';

import { SkillForm } from '@/components/skills/SkillForm';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { Skill } from '@/lib/types';
import { useParams } from 'next/navigation';

export default function EditSkillPage() {
    const params = useParams();
    const name = params?.name as string;

    const { data: skill, isLoading, isError } = useQuery({
        queryKey: ['skill', name],
        queryFn: () => api.get<Skill>(`/api/skills/${name}`),
        enabled: !!name,
    });

    if (isLoading) return <div>Loading...</div>;
    if (isError) return <div>Error loading skill</div>;

    return <SkillForm isNew={false} initialData={skill} />;
}
