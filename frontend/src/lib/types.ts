export interface Agent {
    name: string;
    model: string;
    temperature: number;
    maxIterations: number;
    systemPrompt: string;
    tools: Record<string, boolean>;
    permissions: Record<string, string>;
}

export interface Skill {
    name: string;
    description: string;
    tools: string[];
    promptTemplate: string;
    contextFiles: string[];
    tags: string[];
}

export interface Prompt {
    name: string;
    content: string;
}

export interface WorkflowStep {
    name: string;
    agent: string;
    instruction: string;
}

export interface Workflow {
    name: string;
    description: string;
    steps: WorkflowStep[];
}

export interface MessagePart {
    type: 'text' | 'tool_use' | 'tool_result' | 'reasoning';
    text?: string;
    tool_name?: string;
    tool_id?: string;
    tool_args?: any;
    result?: any;
}

export interface Message {
    role: 'user' | 'assistant' | 'system';
    parts: MessagePart[];
    timestamp?: number;
}

export interface Session {
    id: string;
    created_at: number;
    last_modified: number;
    status: 'idle' | 'busy' | 'error';
    agent?: string;
}
