export type MessageRole = 'user' | 'assistant' | 'system';

export type SharedMessage = {
  id: string;
  role: MessageRole;
  content: string;
  createdAt?: string;
};

export type AgentDefinition = {
  id: string;
  name: string;
  description?: string;
};
