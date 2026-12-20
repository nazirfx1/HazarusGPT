<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import { user } from '$lib/stores';
	import { getTools, getToolSpecs } from '$lib/apis/tools';
	import { getToolServerConnections, verifyToolServerConnection } from '$lib/apis/configs';
	import { WEBUI_BASE_URL } from '$lib/constants';
	import PageTitle from '$lib/components/common/PageTitle.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	type McpServer = {
		id: string;
		name?: string;
		meta?: { description?: string; profile_image_url?: string };
		authenticated?: boolean;
	};

	type McpSpec = { name?: string; description?: string };

	type McpConnection = {
		url?: string;
		type?: string;
		auth_type?: string;
		config?: { enable?: boolean };
		info?: { id?: string; name?: string; description?: string };
	};

	let servers: McpServer[] = [];
	let connections: McpConnection[] = [];
	let loading = true;
	let discovery: Record<string, { specs?: McpSpec[]; loading?: boolean; error?: boolean }> = {};
	let verifying: Record<number, boolean> = {};

	const isAdmin = () => $user?.role === 'admin';

	async function load() {
		loading = true;
		try {
			const token = getAccessToken();
			const all = ((await getTools(token)) ?? []) as McpServer[];
			servers = all.filter((t) => typeof t.id === 'string' && t.id.startsWith('server:mcp:'));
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

	async function loadSpecs(server: McpServer) {
		if (discovery[server.id]?.loading) return;
		discovery = { ...discovery, [server.id]: { loading: true } };
		try {
			const specs = await getToolSpecs(getAccessToken(), server.id);
			discovery = { ...discovery, [server.id]: { specs } };
		} catch {
			discovery = { ...discovery, [server.id]: { error: true } };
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

	<div class="mt-4 flex-1 overflow-y-auto px-4 pb-6 md:px-6">
		{#if loading}
			<div class="flex h-40 items-center justify-center"><Spinner /></div>
		{:else if servers.length === 0 && connections.length === 0}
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
				<h2 class="mb-2 text-sm font-semibold text-base-900 dark:text-base-100">
					{$i18n.t('Connections')} ({connections.length})
				</h2>
				<ul class="mb-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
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
									{connection.config?.enable === false ? $i18n.t('Disabled') : $i18n.t('Enabled')}
								</span>
							</div>
							{#if connection.url}
								<p class="mt-1 truncate text-xs text-base-500">{connection.url}</p>
							{/if}
							<div class="mt-2 flex items-center gap-2 text-[11px] text-base-400 dark:text-base-500">
								{#if connection.auth_type && connection.auth_type !== 'none'}
									<span>{$i18n.t('Auth')}: {connection.auth_type}</span>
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
			{/if}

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
									on:click={() => loadSpecs(server)}
								>
									{state?.loading
										? $i18n.t('Discovering…')
										: state?.specs
											? $i18n.t('Refresh tools')
											: $i18n.t('Discover tools')}
								</button>
							</div>

							{#if state?.specs}
								<div class="mt-3 max-h-56 space-y-2 overflow-y-auto rounded-lg bg-base-50 p-2 dark:bg-base-950/50">
									{#if state.specs.length === 0}
										<p class="px-1 py-1 text-xs text-base-500">{$i18n.t('No tools found')}</p>
									{:else}
										{#each state.specs as spec, j (j)}
											<div class="min-w-0 px-1 py-0.5">
												<div
													class="break-words text-xs font-medium text-base-800 dark:text-base-200"
												>
													{spec?.name}
												</div>
												{#if spec?.description}
													<div class="break-words text-[11px] text-base-500">
														{spec.description}
													</div>
												{/if}
											</div>
										{/each}
									{/if}
								</div>
							{:else if state?.error}
								<p class="mt-2 text-xs text-red-500">{$i18n.t('Unable to load tools.')}</p>
							{/if}
						</li>
					{/each}
				</ul>
			{/if}
		{/if}
	</div>
</div>
