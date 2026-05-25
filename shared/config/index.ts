type RuntimeEnv = {
  process?: {
    env?: Record<string, string | undefined>;
  };
};

const runtimeEnv = globalThis as typeof globalThis & RuntimeEnv;
const env = runtimeEnv.process?.env ?? {};

export const appConfig = {
  apiBaseUrl: env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000',
  wsUrl: env.NEXT_PUBLIC_WS_URL ?? 'ws://localhost:8000/ws',
  enableRag: env.ENABLE_RAG !== 'false',
  enableAgents: env.ENABLE_AGENTS !== 'false'
};
