import { WEBUI_API_BASE_URL } from '$lib/constants';

export type AgentVisibility = 'private' | 'team' | 'tenant' | 'public';
export type AgentStatus = 'active' | 'disabled' | 'archived';

export type Agent = {
	id: string;
	user_id: string;
	team_id: string | null;
	tenant_id: string | null;
	name: string;
	description: string | null;
	instructions: string;
	model_id: string | null;
	tools: string[];
	knowledge_ids: string[];
	skill_ids: string[];
	max_steps: number;
	max_cost_micros: number;
	memory_enabled: boolean;
	visibility: AgentVisibility;
	status: AgentStatus;
	version: number;
	template_id: string | null;
	created_at: number;
	updated_at: number;
};

export type AgentTemplate = {
	id: string;
	name: string;
	description: string;
	instructions: string;
};

export type AgentExecution = {
	id: string;
	agent_id: string;
	user_id: string;
	chat_id: string | null;
	status: string;
	error: string | null;
	tokens_in: number | null;
	tokens_out: number | null;
	cost_micros: number | null;
	created_at: number;
	finished_at: number | null;
};

export type AgentVersion = {
	id: string;
	agent_id: string;
	version: number;
	snapshot: Record<string, unknown>;
	created_by: string;
	created_at: number;
};

export type AgentForm = {
	name: string;
	description?: string | null;
	instructions?: string;
	model_id?: string | null;
	tools?: string[];
	knowledge_ids?: string[];
	skill_ids?: string[];
	max_steps?: number;
	max_cost_micros?: number;
	memory_enabled?: boolean;
	visibility?: AgentVisibility;
	team_id?: string | null;
	tenant_id?: string | null;
	template_id?: string | null;
};

async function request<T>(token: string, path: string, method = 'GET', body?: object): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/agents${path}`, {
		method,
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			...(token && { authorization: `Bearer ${token}` })
		},
		...(body !== undefined && { body: JSON.stringify(body) })
	});
	if (!res.ok) {
		const data = await res.json().catch(() => ({}));
		throw data?.detail ?? `Request failed (${res.status})`;
	}
	return res.json();
}

export const getAgentTemplates = (token: string) => request<AgentTemplate[]>(token, '/templates');
export const getAgents = (token: string, teamId?: string) =>
	request<Agent[]>(token, `/${teamId ? `?team_id=${teamId}` : ''}`);
export const getAgent = (token: string, id: string) => request<Agent>(token, `/id/${id}`);
export const createAgent = (token: string, form: AgentForm) => request<Agent>(token, '/', 'POST', form);
export const updateAgent = (token: string, id: string, form: AgentForm) =>
	request<Agent>(token, `/id/${id}/update`, 'POST', form);
export const setAgentStatus = (token: string, id: string, status: AgentStatus) =>
	request<{ status: string }>(token, `/id/${id}/status?status=${status}`, 'POST');
export const deleteAgent = (token: string, id: string) =>
	request<boolean>(token, `/id/${id}/delete`, 'DELETE');
export const getAgentExecutions = (token: string, id: string) =>
	request<AgentExecution[]>(token, `/id/${id}/executions`);
export const getAgentVersions = (token: string, id: string) =>
	request<AgentVersion[]>(token, `/id/${id}/versions`);
export const executeAgent = (token: string, id: string, task?: string) =>
	request<{ execution: AgentExecution; chat_id: string; task_queued?: boolean }>(
		token,
		`/id/${id}/execute`,
		'POST',
		task ? { task } : undefined
	);
