<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import { user } from '$lib/stores';
	import { getTools } from '$lib/apis/tools';
	import { getToolServerConnections, verifyToolServerConnection } from '$lib/apis/configs';
	import {
		createMcpCredential,
		deleteMcpCredential,
		getMcpAudit,
		getMcpToolStatus,
		listMcpCredentials,
		setMcpToolToggle,
		type McpAuditEvent,
		type McpCredential,
		type McpToolStatus
	} from '$lib/apis/mcp-hub';
	import { WEBUI_BASE_URL } from '$lib/constants';
	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';
	import Modal from '$lib/components/common/Modal.svelte';
	import PageTitle from '$lib/components/common/PageTitle.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	type McpServer = {
		id: string;
		name?: string;
		meta?: { description?: string; profile_image_url?: string };
		authenticated?: boolean;
	};

	type McpConnection = {
		url?: string;
		type?: string;
		auth_type?: string;
		config?: { enable?: boolean; credential_id?: string };
		info?: { id?: string; name?: string; description?: string };
	};

	let servers: McpServer[] = [];
	let connections: McpConnection[] = [];
	let credentials: McpCredential[] = [];
	let audit: McpAuditEvent[] = [];
	let loading = true;
	let discovery: Record<
		string,
		{ tools?: McpToolStatus[]; loading?: boolean; error?: boolean }
	> = {};
	let verifying: Record<number, boolean> = {};
	let toggling: Record<string, boolean> = {};

	let showVaultForm = false;
	let vaultName = '';
	let vaultAuthType: 'headers' | 'bearer' = 'headers';
	let vaultSecret = '';
	let vaultSaving = false;
	let deleteCredentialTarget: McpCredential | null = null;

	const isAdmin = () => $user?.role === 'admin';
	const rawServerId = (id: string) => id.replace(/^server:mcp:/, '');

	async function load() {
		loading = true;
		try {
			const token = getAccessToken();
			const all = ((await getTools(token)) ?? []) as McpServer[];
			servers = all.filter((t) => typeof t.id === 'string' && t.id.startsWith('server:mcp:'));
			const [creds, events] = await Promise.all([
				listMcpCredentials(token).catch(() => []),
				getMcpAudit(token, 30).catch(() => [])
			]);
			credentials = creds;
			audit = events.slice(0, 50);
			if (isAdmin()) {
				const res = (await getToolServerConnections(token).catch(() => null)) as {
					TOOL_SERVER_CONNECTIONS?: McpConnection[];
				} | null;
				connections = (res?.TOOL_SERVER_CONNECTIONS ?? []).filter(
					(c) => (c.type ?? 'openapi') === 'mcp'
				);
			}
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to load MCP servers.'));
		} finally {
			loading = false;
		}
	}

	async function loadTools(server: McpServer) {
		if (discovery[server.id]?.loading) return;
		discovery = { ...discovery, [server.id]: { loading: true } };
		try {
			const res = await getMcpToolStatus(getAccessToken(), rawServerId(server.id));
			discovery = { ...discovery, [server.id]: { tools: res.tools } };
		} catch {
			discovery = { ...discovery, [server.id]: { error: true } };
		}
	}

	async function toggleTool(server: McpServer, tool: McpToolStatus) {
		const key = `${server.id}:${tool.name}`;
		if (toggling[key]) return;
		toggling = { ...toggling, [key]: true };
		const next = !tool.enabled;
		discovery = {
			...discovery,
			[server.id]: {
				...discovery[server.id],
				tools: (discovery[server.id]?.tools ?? []).map((t) =>
					t.name === tool.name ? { ...t, enabled: next } : t
				)
			}
		};
		try {
			await setMcpToolToggle(getAccessToken(), rawServerId(server.id), tool.name, next);
		} catch (e) {
			discovery = {
				...discovery,
				[server.id]: {
					...discovery[server.id],
					tools: (discovery[server.id]?.tools ?? []).map((t) =>
						t.name === tool.name ? { ...t, enabled: !next } : t
					)
				}
			};
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to update tool.'));
		} finally {
			toggling = { ...toggling, [key]: false };
		}
	}

	async function verifyConnection(index: number, connection: McpConnection) {
		verifying = { ...verifying, [index]: true };
		try {
			const result = await verifyToolServerConnection(getAccessToken(), connection);
			if (result === true || result?.ok || result?.status === 'ok' || result?.connected) {
				toast.success($i18n.t('Connection verified.'));
			} else {
				toast.error($i18n.t('Connection check returned an unexpected result.'));
			}
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Connection failed.'));
		} finally {
			verifying = { ...verifying, [index]: false };
		}
	}

	function parseVaultSecret(): Record<string, string> | null {
		const text = vaultSecret.trim();
		if (!text) return null;
		if (vaultAuthType === 'bearer') return { key: text };
		const headers: Record<string, string> = {};
		for (const line of text.split('\n')) {
			const idx = line.indexOf(':');
			if (idx > 0) headers[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
		}
		return Object.keys(headers).length ? headers : null;
	}

	async function submitCredential() {
		const secret = parseVaultSecret();
		if (!vaultName.trim() || !secret) {
			toast.error($i18n.t('Name and secret are required.'));
			return;
		}
		vaultSaving = true;
		try {
			await createMcpCredential(getAccessToken(), {
				name: vaultName.trim(),
				auth_type: vaultAuthType,
				secret
			});
			toast.success($i18n.t('Credential saved.'));
			showVaultForm = false;
			vaultName = '';
			vaultSecret = '';
			credentials = await listMcpCredentials(getAccessToken());
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to save credential.'));
		} finally {
			vaultSaving = false;
		}
	}

	async function confirmDeleteCredential() {
		if (!deleteCredentialTarget) return;
		try {
			await deleteMcpCredential(getAccessToken(), deleteCredentialTarget.id);
			credentials = credentials.filter((c) => c.id !== deleteCredentialTarget?.id);
			toast.success($i18n.t('Credential deleted.'));
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to delete credential.'));
		} finally {
			deleteCredentialTarget = null;
		}
	}

	const fmtTime = (ts: number) => new Date(ts * 1000).toLocaleString();

	onMount(load);
</script>

<PageTitle title={$i18n.t('MCP Hub')} />

<div class="flex h-full min-h-0 w-full flex-col">
	<div class="flex flex-wrap items-center gap-2 px-4 pt-4 md:px-6">
		<h1 class="text-lg font-semibold text-base-900 dark:text-base-100">{$i18n.t('MCP Hub')}</h1>
		<span class="text-sm text-base-500">{servers.length}</span>
	</div>
	<p class="px-4 pt-1 text-xs text-base-500 md:px-6">
		{$i18n.t('Model Context Protocol servers and the tools they expose. Enable them per-chat from the tools menu.')}
	</p>

	<div class="mt-4 flex-1 space-y-8 overflow-y-auto px-4 pb-6 md:px-6">
		{#if loading}
			<div class="flex h-40 items-center justify-center"><Spinner /></div>
		{:else}
			{#if servers.length === 0 && connections.length === 0}
				<p class="py-10 text-center text-sm text-base-500">
					{$i18n.t('No MCP servers configured yet.')}
					{#if isAdmin()}
						<a href="/admin/settings/integrations" class="underline"
							>{$i18n.t('Add one in Admin → Integrations.')}</a
						>
					{/if}
				</p>
			{:else}
				{#if isAdmin() && connections.length > 0}
					<section>
						<h2 class="mb-2 text-sm font-semibold text-base-900 dark:text-base-100">
							{$i18n.t('Connections')} ({connections.length})
						</h2>
						<ul class="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
							{#each connections as connection, i (i)}
								<li
									class="flex flex-col rounded-xl border border-base-200 bg-base-0 p-4 dark:border-base-800 dark:bg-base-900"
								>
									<div class="flex items-start justify-between gap-2">
										<h3 class="truncate text-sm font-medium text-base-900 dark:text-base-100">
											{connection.info?.name ?? connection.info?.id ?? connection.url ?? 'MCP'}
										</h3>
										<span
											class="shrink-0 rounded px-1.5 py-0.5 text-[11px] {connection.config?.enable ===
											false
												? 'bg-base-100 text-base-500 dark:bg-base-800'
												: 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300'}"
										>
											{connection.config?.enable === false
												? $i18n.t('Disabled')
												: $i18n.t('Enabled')}
										</span>
									</div>
									{#if connection.url}
										<p class="mt-1 truncate text-xs text-base-500">{connection.url}</p>
									{/if}
									<div class="mt-2 flex items-center gap-2 text-[11px] text-base-400 dark:text-base-500">
										{#if connection.auth_type && connection.auth_type !== 'none'}
											<span>{$i18n.t('Auth')}: {connection.auth_type}</span>
										{/if}
										{#if connection.config?.credential_id}
											<span class="rounded bg-brand-soft px-1.5 py-0.5 text-brand-red"
												>{$i18n.t('Vault credential')}</span
											>
										{/if}
									</div>
									<div class="mt-3">
										<button
											type="button"
											class="w-full rounded-lg border border-base-300 px-2 py-1.5 text-xs font-medium text-base-700 hover:bg-base-100 disabled:opacity-50 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
											disabled={verifying[i]}
											on:click={() => verifyConnection(i, connection)}
										>
											{verifying[i] ? $i18n.t('Testing…') : $i18n.t('Test connection')}
										</button>
									</div>
								</li>
							{/each}
						</ul>
					</section>
				{/if}

				<section>
					<h2 class="mb-2 text-sm font-semibold text-base-900 dark:text-base-100">
						{$i18n.t('Available servers')} ({servers.length})
					</h2>
					{#if servers.length === 0}
						<p class="py-6 text-center text-sm text-base-500">
							{$i18n.t('No MCP servers are visible to your account.')}
						</p>
					{:else}
						<ul class="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
							{#each servers as server (server.id)}
								{@const state = discovery[server.id]}
								<li
									class="flex flex-col rounded-xl border border-base-200 bg-base-0 p-4 dark:border-base-800 dark:bg-base-900"
								>
									<div class="flex items-start gap-2">
										{#if server.meta?.profile_image_url}
											<img
												src={server.meta.profile_image_url.startsWith('/')
													? `${WEBUI_BASE_URL}${server.meta.profile_image_url}`
													: server.meta.profile_image_url}
												alt=""
												class="size-8 shrink-0 rounded object-cover"
											/>
										{/if}
										<div class="min-w-0 flex-1">
											<h3 class="truncate text-sm font-medium text-base-900 dark:text-base-100">
												{server.name ?? 'MCP Server'}
											</h3>
											{#if server.meta?.description}
												<p class="mt-0.5 line-clamp-2 text-xs text-base-500">
													{server.meta.description}
												</p>
											{/if}
										</div>
										{#if server.authenticated === false}
											<span
												class="shrink-0 rounded bg-amber-100 px-1.5 py-0.5 text-[11px] text-amber-700 dark:bg-amber-900/40 dark:text-amber-300"
												>{$i18n.t('Auth required')}</span
											>
										{:else if server.authenticated === true}
											<span
												class="shrink-0 rounded bg-green-100 px-1.5 py-0.5 text-[11px] text-green-700 dark:bg-green-900/40 dark:text-green-300"
												>{$i18n.t('Connected')}</span
											>
										{/if}
									</div>

									<div class="mt-3">
										<button
											type="button"
											class="w-full rounded-lg border border-base-300 px-2 py-1.5 text-xs font-medium text-base-700 hover:bg-base-100 disabled:opacity-50 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
											disabled={state?.loading}
											on:click={() => loadTools(server)}
										>
											{state?.loading
												? $i18n.t('Discovering…')
												: state?.tools
													? $i18n.t('Refresh tools')
													: $i18n.t('Discover tools')}
										</button>
									</div>

									{#if state?.tools}
										<div class="mt-3 max-h-64 space-y-1 overflow-y-auto rounded-lg bg-base-50 p-2 dark:bg-base-950/50">
											{#if state.tools.length === 0}
												<p class="px-1 py-1 text-xs text-base-500">{$i18n.t('No tools found')}</p>
											{:else}
												{#each state.tools as tool (tool.name)}
													<label
														class="flex cursor-pointer items-start gap-2 rounded px-1 py-1 hover:bg-base-100 dark:hover:bg-base-800/60"
													>
														<input
															type="checkbox"
															class="mt-0.5 accent-brand-red"
															checked={tool.enabled}
															disabled={toggling[`${server.id}:${tool.name}`]}
															on:change={() => toggleTool(server, tool)}
														/>
														<span class="min-w-0">
															<span
																class="block break-words text-xs font-medium {tool.enabled
																	? 'text-base-800 dark:text-base-200'
																	: 'text-base-400 line-through dark:text-base-500'}"
																>{tool.name}</span
															>
															{#if tool.description}
																<span class="block break-words text-[11px] text-base-500">
																	{tool.description}
																</span>
															{/if}
														</span>
													</label>
												{/each}
											{/if}
										</div>
										<p class="mt-1 text-[11px] text-base-400 dark:text-base-500">
											{$i18n.t('Uncheck a tool to disable it for your account.')}
										</p>
									{:else if state?.error}
										<p class="mt-2 text-xs text-red-500">{$i18n.t('Unable to load tools.')}</p>
									{/if}
								</li>
							{/each}
						</ul>
					{/if}
				</section>
			{/if}

			<section>
				<div class="mb-2 flex items-center justify-between">
					<h2 class="text-sm font-semibold text-base-900 dark:text-base-100">
						{$i18n.t('Credential vault')} ({credentials.length})
					</h2>
					<button
						type="button"
						class="rounded-lg bg-brand-red px-2.5 py-1 text-xs font-medium text-white hover:bg-brand-red-deep"
						on:click={() => (showVaultForm = true)}>{$i18n.t('Add credential')}</button
					>
				</div>
				<p class="mb-2 text-xs text-base-500">
					{$i18n.t('Encrypted secrets MCP connections can reference. Values are never shown after saving.')}
				</p>
				{#if credentials.length === 0}
					<p class="py-4 text-center text-sm text-base-500">
						{$i18n.t('No credentials stored yet.')}
					</p>
				{:else}
					<ul class="grid gap-2 sm:grid-cols-2">
						{#each credentials as cred (cred.id)}
							<li
								class="flex items-center justify-between rounded-lg border border-base-200 bg-base-0 px-3 py-2 dark:border-base-800 dark:bg-base-900"
							>
								<div class="min-w-0">
									<div class="truncate text-sm font-medium text-base-800 dark:text-base-200">
										{cred.name}
									</div>
									<div class="text-[11px] text-base-400">{cred.auth_type}</div>
								</div>
								<button
									type="button"
									class="text-xs text-red-500 hover:underline"
									on:click={() => (deleteCredentialTarget = cred)}>{$i18n.t('Delete')}</button
								>
							</li>
						{/each}
					</ul>
				{/if}
			</section>

			<section>
				<h2 class="mb-2 text-sm font-semibold text-base-900 dark:text-base-100">
					{$i18n.t('Recent activity')} ({audit.length})
				</h2>
				{#if audit.length === 0}
					<p class="py-4 text-center text-sm text-base-500">
						{$i18n.t('No MCP tool calls recorded yet.')}
					</p>
				{:else}
					<div class="overflow-x-auto rounded-lg border border-base-200 dark:border-base-800">
						<table class="w-full text-left text-xs">
							<thead class="bg-base-50 text-base-500 dark:bg-base-900 dark:text-base-400">
								<tr>
									<th class="px-3 py-1.5 font-medium">{$i18n.t('Time')}</th>
									{#if isAdmin()}<th class="px-3 py-1.5 font-medium">{$i18n.t('User')}</th>{/if}
									<th class="px-3 py-1.5 font-medium">{$i18n.t('Server')}</th>
									<th class="px-3 py-1.5 font-medium">{$i18n.t('Tool')}</th>
									<th class="px-3 py-1.5 font-medium">{$i18n.t('Status')}</th>
									<th class="px-3 py-1.5 text-end font-medium">{$i18n.t('Duration')}</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-base-100 dark:divide-base-800">
								{#each audit as event (event.id)}
									<tr>
										<td class="whitespace-nowrap px-3 py-1.5 text-base-500"
											>{fmtTime(event.created_at)}</td
										>
										{#if isAdmin()}
											<td class="max-w-32 truncate px-3 py-1.5">{event.user_id ?? '—'}</td>
										{/if}
										<td class="max-w-40 truncate px-3 py-1.5">{event.server_id}</td>
										<td class="max-w-48 truncate px-3 py-1.5">{event.tool_name}</td>
										<td class="px-3 py-1.5">
											<span
												class="rounded px-1.5 py-0.5 text-[11px] {event.status === 'ok'
													? 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300'
													: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300'}"
												>{event.status}</span
											>
										</td>
										<td class="px-3 py-1.5 text-end">{event.duration_ms ?? '—'} ms</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			</section>
		{/if}
	</div>
</div>

{#if showVaultForm}
	<Modal size="md" onRequestClose={() => (showVaultForm = false)}>
		<div class="p-4">
			<h2 class="mb-3 text-base font-semibold text-base-900 dark:text-base-100">
				{$i18n.t('Add credential')}
			</h2>
			<div class="mb-3">
				<div class="mb-1 text-xs font-medium text-base-600 dark:text-base-300">{$i18n.t('Name')}</div>
				<input
					type="text"
					bind:value={vaultName}
					placeholder={$i18n.t('e.g. Internal API key')}
					class="w-full rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</div>
			<div class="mb-3">
				<div class="mb-1 text-xs font-medium text-base-600 dark:text-base-300">
					{$i18n.t('Auth type')}
				</div>
				<select
					bind:value={vaultAuthType}
					class="w-full rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				>
					<option value="headers">{$i18n.t('Headers')}</option>
					<option value="bearer">{$i18n.t('Bearer token')}</option>
				</select>
			</div>
			<div class="mb-3">
				<div class="mb-1 text-xs font-medium text-base-600 dark:text-base-300">
					{vaultAuthType === 'bearer'
						? $i18n.t('Token')
						: $i18n.t('Headers (one per line: Name: value)')}
				</div>
				<textarea
					bind:value={vaultSecret}
					rows="4"
					class="w-full rounded-lg border border-base-300 bg-base-0 px-3 py-2 font-mono text-xs dark:border-base-700 dark:bg-base-900"
				></textarea>
			</div>
			<div class="flex justify-end gap-2">
				<button
					type="button"
					class="rounded-lg border border-base-300 px-3 py-1.5 text-sm dark:border-base-700"
					on:click={() => (showVaultForm = false)}>{$i18n.t('Cancel')}</button
				>
				<button
					type="button"
					class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-red-deep disabled:opacity-50"
					disabled={vaultSaving}
					on:click={submitCredential}
				>
					{vaultSaving ? $i18n.t('Saving…') : $i18n.t('Save')}
				</button>
			</div>
		</div>
	</Modal>
{/if}

<ConfirmDialog
	show={deleteCredentialTarget !== null}
	title={$i18n.t('Delete credential')}
	message={$i18n.t('Connections referencing this credential will lose authentication.')}
	on:confirm={confirmDeleteCredential}
	on:cancel={() => (deleteCredentialTarget = null)}
/>
