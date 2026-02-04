'use client';

import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { CheckCircle2, XCircle } from 'lucide-react';

export default function Dashboard() {
  const { data: health, isLoading, isError } = useQuery({
    queryKey: ['health'],
    queryFn: () => api.get<{ status: string }>('/health'),
    retry: 1, // Fail fast for demo
  });

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {/* Backend Status Card */}
        <div className="rounded-xl border bg-card text-card-foreground shadow">
          <div className="p-6 flex flex-col space-y-2">
            <h3 className="tracking-tight text-sm font-medium text-muted-foreground">Backend Status</h3>
            <div className="flex items-center space-x-2">
              {isLoading ? (
                <div className="h-6 w-24 animate-pulse rounded bg-gray-200" />
              ) : isError ? (
                <>
                  <XCircle className="h-6 w-6 text-red-500" />
                  <span className="text-2xl font-bold text-red-600">Disconnected</span>
                </>
              ) : (
                <>
                  <CheckCircle2 className="h-6 w-6 text-green-500" />
                  <span className="text-2xl font-bold text-green-600">Connected</span>
                </>
              )}
            </div>
            <p className="text-xs text-muted-foreground">
              {isError ? 'Ensure uvicorn is running on port 8000' : 'Backend is healthy'}
            </p>
          </div>
        </div>
      </div>

      <div className="rounded-md bg-blue-50 p-4">
        <h2 className="text-lg font-semibold text-blue-800">Welcome to OpenCode Studio</h2>
        <p className="mt-1 text-sm text-blue-700">
          Select a module from the sidebar to manage your agents, skills, and prompts.
        </p>
      </div>
    </div>
  );
}
