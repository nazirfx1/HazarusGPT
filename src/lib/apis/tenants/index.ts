import { WEBUI_API_BASE_URL } from '$lib/constants';

export type Tenant = {
	id: string;
	name: string;
	owner_id: string;
	description: string | null;
	created_at: number;
	updated_at: number;
};

export type TenantMember = {
	id: string;
	tenant_id: string;
	user_id: string;
	role: 'owner' | 'admin' | 'member';
	status: string;
	created_at: number;
	updated_at: number;
};

export type TenantDetail = {
	tenant: Tenant;
	members: TenantMember[];
	my_role: string | null;
};

async function request<T>(token: string, path: string, method = 'GET', body?: object): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/tenants${path}`, {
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

export const getMyTenants = (token: string) => request<Tenant[]>(token, '/');
export const getAllTenants = (token: string) => request<Tenant[]>(token, '/all');
export const getTenant = (token: string, id: string) => request<TenantDetail>(token, `/id/${id}`);
export const createTenant = (token: string, form: { name: string; description?: string | null }) =>
	request<Tenant>(token, '/', 'POST', form);
export const updateTenant = (token: string, id: string, form: { name: string; description?: string | null }) =>
	request<Tenant>(token, `/id/${id}/update`, 'POST', form);
export const deleteTenant = (token: string, id: string) =>
	request<boolean>(token, `/id/${id}/delete`, 'DELETE');
export const getTenantMembers = (token: string, id: string) =>
	request<TenantMember[]>(token, `/id/${id}/members`);
export const addTenantMember = (token: string, id: string, userId: string, role: string) =>
	request<TenantMember>(token, `/id/${id}/members`, 'POST', { user_id: userId, role });
export const removeTenantMember = (token: string, id: string, userId: string) =>
	request<boolean>(token, `/id/${id}/members/${userId}/remove`, 'DELETE');
