import { WEBUI_API_BASE_URL } from '$lib/constants';

export type BillingPlan = {
	id: string;
	name: string;
	description: string | null;
	quotas: Record<string, number>;
	is_public: boolean;
};

export type Subscription = {
	id: string;
	owner_type: string;
	owner_id: string;
	plan_id: string;
	status: string;
	provider: string | null;
	current_period_start: number | null;
	current_period_end: number | null;
	cancel_at_period_end: boolean;
	created_at: number;
	updated_at: number;
};

export type SubscriptionResponse = {
	subscription: Subscription | null;
	plan: BillingPlan | null;
};

export type UsageResponse = {
	subscription: Subscription | null;
	usage: Record<string, number>;
};

async function request<T>(token: string, path: string, method = 'GET', body?: object): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/billing${path}`, {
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

export const getBillingPlans = (token: string) => request<BillingPlan[]>(token, '/plans');
export const getMySubscription = (token: string) => request<SubscriptionResponse>(token, '/subscription');
export const setMySubscription = (token: string, planId: string, ownerType = 'user', ownerId?: string) =>
	request<Subscription>(
		token,
		'/subscription',
		'POST',
		{ owner_type: ownerType, owner_id: ownerId, plan_id: planId }
	);
export const getMyUsage = (token: string, days = 30) =>
	request<UsageResponse>(token, `/usage?days=${days}`);

export type ModelUsage = {
	model: string;
	resource: string;
	units: number;
	tokens_in: number;
	tokens_out: number;
};

export const getMyUsageByModel = (token: string, days = 30) =>
	request<{ by_model: ModelUsage[] }>(token, `/usage/by-model?days=${days}`);
export const getTeamUsage = (token: string, teamId: string, days = 30) =>
	request<{ subscription: Subscription | null; usage: Record<string, number> }>(
		token,
		`/team/${teamId}/usage?days=${days}`
	);
export type UsageEventRow = {
	id: string;
	owner_type: string;
	owner_id: string;
	user_id: string | null;
	resource: string;
	units: number;
	cost_micros: number;
	model: string | null;
	created_at: number;
};

export type UsageRollupRow = {
	owner_type: string;
	owner_id: string;
	resource: string;
	units: number;
	cost_micros: number;
};

export const getAdminUsage = (
	token: string,
	filters: { owner_type?: string; owner_id?: string; resource?: string; days?: number } = {}
) => {
	const params = new URLSearchParams();
	if (filters.owner_type) params.set('owner_type', filters.owner_type);
	if (filters.owner_id) params.set('owner_id', filters.owner_id);
	if (filters.resource) params.set('resource', filters.resource);
	params.set('days', String(filters.days ?? 30));
	return request<{ events: UsageEventRow[] }>(token, `/admin/usage?${params}`);
};

export const getAdminUsageByModel = (token: string, days = 30) =>
	request<{ by_model: ModelUsage[] }>(token, `/admin/usage/by-model?days=${days}`);

export const getAdminUsageRollup = (token: string, days = 30) =>
	request<{ rollup: UsageRollupRow[] }>(token, `/admin/usage/rollup?days=${days}`);

export const recordUsage = (
	token: string,
	form: {
		owner_type?: string;
		owner_id?: string;
		resource: string;
		units?: number;
		cost_micros?: number;
		model?: string;
		metadata?: Record<string, unknown>;
		idempotency_key?: string;
	}
) => request<Record<string, unknown>>(token, '/usage', 'POST', form);
