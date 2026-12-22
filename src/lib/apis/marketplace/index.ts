import { WEBUI_API_BASE_URL } from '$lib/constants';

export type MarketplaceListing = {
	id: string;
	resource_type: string;
	resource_id: string;
	publisher_id: string;
	team_id: string | null;
	name: string;
	description: string | null;
	category: string | null;
	version: string;
	status: string;
	review_status: string;
	downloads: number;
	created_at: number;
	updated_at: number;
};

export type MarketplaceInstall = {
	id: string;
	listing_id: string;
	user_id: string;
	team_id: string | null;
	installed_resource_id: string | null;
	created_at: number;
};

async function request<T>(token: string, path: string, method = 'GET', body?: object): Promise<T> {
	const res = await fetch(`${WEBUI_API_BASE_URL}/marketplace${path}`, {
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

export const getMarketplaceListings = (
	token: string,
	filters: { resource_type?: string; category?: string; q?: string; mine?: boolean } = {}
) => {
	const params = new URLSearchParams();
	if (filters.resource_type) params.set('resource_type', filters.resource_type);
	if (filters.category) params.set('category', filters.category);
	if (filters.q) params.set('q', filters.q);
	if (filters.mine) params.set('mine', 'true');
	const qs = params.toString();
	return request<MarketplaceListing[]>(token, `/${qs ? `?${qs}` : ''}`);
};

export const getMarketplaceListing = (token: string, id: string) =>
	request<MarketplaceListing>(token, `/id/${id}`);

export const publishToMarketplace = (
	token: string,
	form: {
		resource_type: string;
		resource_id: string;
		name: string;
		description?: string | null;
		category?: string | null;
		version?: string;
		team_id?: string | null;
	}
) => request<MarketplaceListing>(token, '/publish', 'POST', form);

export const installListing = (token: string, id: string, teamId?: string) =>
	request<{ installed: boolean; listing_id: string }>(
		token,
		`/id/${id}/install${teamId ? `?team_id=${teamId}` : ''}`,
		'POST'
	);

export const uninstallListing = (token: string, id: string, teamId?: string) =>
	request<{ removed: boolean }>(token, `/id/${id}/install${teamId ? `?team_id=${teamId}` : ''}`, 'DELETE');

export const getMyInstalls = (token: string) => request<MarketplaceInstall[]>(token, '/me/installs');

export const submitListing = (token: string, id: string) =>
	request<{ status: string; review_status: string }>(token, `/id/${id}/submit`, 'POST');

export const setListingStatus = (token: string, id: string, status: string) =>
	request<{ status: string }>(token, `/id/${id}/status?status=${status}`, 'POST');

export const reviewListing = (token: string, id: string, reviewStatus: string) =>
	request<{ review_status: string }>(token, `/id/${id}/review?review_status=${reviewStatus}`, 'POST');

export const getReviewQueue = (token: string, reviewStatus = 'pending') =>
	request<MarketplaceListing[]>(token, `/admin/review-queue?review_status=${reviewStatus}`);
