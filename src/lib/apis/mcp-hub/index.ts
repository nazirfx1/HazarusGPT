import { WEBUI_API_BASE_URL } from '$lib/constants';

export type McpCredential = {
	id: string;
	user_id: string;
	name: string;
	auth_type: 'headers' | 'bearer';
	created_at: number;
};

export type McpAuditEvent = {
	id: string;
	user_id: string | null;
	server_id: string;
	tool_name: string;
	status: string;
	error: string | null;
	duration_ms: number | null;
	created_at: number;
};

export type McpToolStatus = {
	name: string;
	description: string;
	enabled: boolean;
};

async function request<T>(token: string, path: string, method = 'GET', body?: object): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/mcp-hub${path}`, {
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

export const listMcpCredentials = (token: string) =>
	request<McpCredential[]>(token, '/credentials');
export const createMcpCredential = (
	token: string,
	form: { name: string; auth_type: 'headers' | 'bearer'; secret: Record<string, string> }
) => request<McpCredential>(token, '/credentials', 'POST', form);
export const deleteMcpCredential = (token: string, id: string) =>
	request<{ removed: boolean }>(token, `/credentials/${id}`, 'DELETE');

export const getMcpAudit = (token: string, days = 30) =>
	request<McpAuditEvent[]>(token, `/audit?days=${days}`);

export const getMcpToolStatus = (token: string, serverId: string) =>
	request<{ tools: McpToolStatus[] }>(token, `/tools/${encodeURIComponent(serverId)}/status`);
export const setMcpToolToggle = (token: string, serverId: string, toolName: string, enabled: boolean) =>
	request<{ enabled: boolean }>(token, '/toggles', 'POST', {
		server_id: serverId,
		tool_name: toolName,
		enabled
	});
