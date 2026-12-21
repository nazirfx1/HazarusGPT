<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';
	import { goto } from '$app/navigation';

	import { getAccessToken } from '$lib/stores/session';
	import {
		createAgent,
		deleteAgent,
		executeAgent,
		getAgentExecutions,
		getAgentTemplates,
		getAgentVersions,
		getAgents,
		setAgentStatus,
		updateAgent,
		type Agent,
		type AgentExecution,
		type AgentForm,
		type AgentTemplate,
		type AgentVersion
	} from '$lib/apis/agents';
	import { getMyTenants, type Tenant } from '$lib/apis/tenants';
	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';
	import Modal from '$lib/components/common/Modal.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import PageTitle from '$lib/components/common/PageTitle.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	let agents: Agent[] = [];
	let templates: AgentTemplate[] = [];
	let tenants: Tenant[] = [];
	let loading = true;
	let query = '';

	let showEditor = false;
	let editing: Agent | null = null;
	let saving = false;
	let form: AgentForm = blankForm();

	let showTemplates = false;
	let deleteTarget: Agent | null = null;
	let executingId: string | null = null;
	let runTarget: Agent | null = null;
	let runTask = '';
	let running = false;

	let historyTarget: Agent | null = null;
	let historyLoading = false;
	let executions: AgentExecution[] = [];
	let versions: AgentVersion[] = [];
	let restoringVersion: number | null = null;

	function blankForm(): AgentForm {
		return {
			name: '',
			description: '',
			instructions: '',
			model_id: null,
			tools: [],
			knowledge_ids: [],
			skill_ids: [],
			max_steps: 20,
			max_cost_micros: 0,
			memory_enabled: false,
			visibility: 'private',
			tenant_id: null
		};
	}

	const filtered = () => {
		const q = query.trim().toLowerCase();
		if (!q) return agents;
		return agents.filter(
			(a) =>
				a.name.toLowerCase().includes(q) ||
				(a.description ?? '').toLowerCase().includes(q) ||
				a.instructions.toLowerCase().includes(q)
		);
	};

	async function load() {
		loading = true;
		try {
			const [list, tpls, orgs] = await Promise.all([
				getAgents(getAccessToken()),
				getAgentTemplates(getAccessToken()).catch(() => []),
				getMyTenants(getAccessToken()).catch(() => [])
			]);
			agents = list;
			templates = tpls;
			tenants = orgs;
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to load agents.'));
		} finally {
			loading = false;
		}
	}

	function openCreate() {
		editing = null;
		form = blankForm();
		showEditor = true;
	}

	function openFromTemplate(tpl: AgentTemplate) {
		editing = null;
		form = { ...blankForm(), name: tpl.name, description: tpl.description, instructions: tpl.instructions, template_id: tpl.id };
		showTemplates = false;
		showEditor = true;
	}

	function openEdit(agent: Agent) {
		editing = agent;
		form = {
			name: agent.name,
			description: agent.description,
			instructions: agent.instructions,
			model_id: agent.model_id,
			tools: agent.tools,
			knowledge_ids: agent.knowledge_ids,
			skill_ids: agent.skill_ids,
			max_steps: agent.max_steps,
			max_cost_micros: agent.max_cost_micros,
			memory_enabled: agent.memory_enabled,
			visibility: agent.visibility,
			tenant_id: agent.tenant_id
		};
		showEditor = true;
	}

	async function save() {
		if (!form.name.trim()) {
			toast.error($i18n.t('Name is required.'));
			return;
		}
		saving = true;
		try {
			if (editing) {
				await updateAgent(getAccessToken(), editing.id, form);
				toast.success($i18n.t('Agent updated.'));
			} else {
				await createAgent(getAccessToken(), form);
				toast.success($i18n.t('Agent created.'));
			}
			showEditor = false;
			await load();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to save agent.'));
		} finally {
			saving = false;
		}
	}

	async function toggleStatus(agent: Agent) {
		try {
			await setAgentStatus(getAccessToken(), agent.id, agent.status === 'active' ? 'disabled' : 'active');
			await load();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to update agent.'));
		}
	}

	async function remove() {
		if (!deleteTarget) return;
		try {
			await deleteAgent(getAccessToken(), deleteTarget.id);
			toast.success($i18n.t('Agent deleted.'));
			deleteTarget = null;
			await load();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to delete agent.'));
		}
	}

	async function run(agent: Agent, task?: string) {
		executingId = agent.id;
		try {
			const { chat_id } = await executeAgent(getAccessToken(), agent.id, task || undefined);
			await goto(`/c/${chat_id}`);
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to start agent.'));
			executingId = null;
		}
	}

	async function submitRun() {
		if (!runTarget) return;
		running = true;
		const agent = runTarget;
		const task = runTask.trim();
		runTarget = null;
		runTask = '';
		running = false;
		await run(agent, task || undefined);
	}

	async function openHistory(agent: Agent) {
		historyTarget = agent;
		historyLoading = true;
		executions = [];
		versions = [];
		try {
			const [execs, vers] = await Promise.all([
				getAgentExecutions(getAccessToken(), agent.id).catch(() => []),
				getAgentVersions(getAccessToken(), agent.id).catch(() => [])
			]);
			executions = execs;
			versions = vers;
		} finally {
			historyLoading = false;
		}
	}

	function formatTs(ts: number | null | undefined) {
		return ts ? new Date(ts * 1000).toLocaleString() : '—';
	}

	function snapshotField(version: AgentVersion, key: string): string {
		const value = version.snapshot?.[key];
		return value === null || value === undefined ? '' : String(value);
	}

	async function restoreVersion(version: AgentVersion) {
		if (!historyTarget) return;
		restoringVersion = version.version;
		try {
			const s = version.snapshot ?? {};
			const form: AgentForm = {
				name: snapshotField(version, 'name') || historyTarget.name,
				description: snapshotField(version, 'description') || null,
				instructions: snapshotField(version, 'instructions') || '',
				model_id: snapshotField(version, 'model_id') || null,
				tools: Array.isArray(s.tools) ? (s.tools as string[]) : [],
				knowledge_ids: Array.isArray(s.knowledge_ids) ? (s.knowledge_ids as string[]) : [],
				skill_ids: Array.isArray(s.skill_ids) ? (s.skill_ids as string[]) : [],
				max_steps: Number(s.max_steps) || 20,
				max_cost_micros: Number(s.max_cost_micros) || 0,
				memory_enabled: s.memory_enabled === true || s.memory_enabled === 'true',
				visibility: (snapshotField(version, 'visibility') as Agent['visibility']) || 'private'
			};
			await updateAgent(getAccessToken(), historyTarget.id, form);
			toast.success($i18n.t('Restored v{{version}}.', { version: version.version }));
			await load();
			await openHistory(historyTarget);
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to restore version.'));
		} finally {
			restoringVersion = null;
		}
	}

	onMount(load);
</script>

<PageTitle title={$i18n.t('Agents')} />

<div class="flex h-full min-h-0 w-full flex-col">
	<div class="flex items-center gap-2 px-4 pt-4 md:px-6">
		<h1 class="text-lg font-semibold text-base-900 dark:text-base-100">{$i18n.t('Agents')}</h1>
		<span class="text-sm text-base-500">{agents.length}</span>
		<div class="ms-auto flex items-center gap-2">
			<input
				bind:value={query}
				type="search"
				placeholder={$i18n.t('Search agents')}
				class="w-48 rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm text-base-900 focus:border-brand-red focus:outline-none dark:border-base-700 dark:bg-base-900 dark:text-base-100 md:w-64"
			/>
			<button
				type="button"
				class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white transition hover:bg-brand-red-deep"
				on:click={openCreate}
			>
				{$i18n.t('New Agent')}
			</button>
		</div>
	</div>

	<div class="mt-4 flex-1 overflow-y-auto px-4 pb-6 md:px-6">
		{#if loading}
			<div class="flex h-40 items-center justify-center"><Spinner /></div>
		{:else if filtered().length === 0}
			<div class="flex h-40 flex-col items-center justify-center gap-2 text-center">
				<p class="text-sm text-base-500">{$i18n.t('No agents yet.')}</p>
				<button
					type="button"
					class="text-sm text-brand-red hover:underline"
					on:click={() => (showTemplates = true)}>{$i18n.t('Start from a template')}</button
				>
			</div>
		{:else}
			<ul class="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
				{#each filtered() as agent (agent.id)}
					<li
						class="flex flex-col rounded-xl border border-base-200 bg-base-0 p-4 transition hover:border-base-300 dark:border-base-800 dark:bg-base-900 dark:hover:border-base-700"
					>
						<div class="flex items-start justify-between gap-2">
							<div class="min-w-0">
								<h3 class="truncate text-sm font-medium text-base-900 dark:text-base-100">
									{agent.name}
								</h3>
								{#if agent.description}
									<p class="mt-0.5 line-clamp-2 text-xs text-base-500">{agent.description}</p>
								{/if}
							</div>
							<span
								class="shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium {agent.status ===
								'active'
									? 'bg-green-500/15 text-green-700 dark:text-green-300'
									: 'bg-base-100 text-base-500 dark:bg-base-800'}"
							>
								{agent.status}
							</span>
						</div>
						<div class="mt-3 flex items-center gap-1.5 text-[11px] text-base-400 dark:text-base-500">
							<span class="rounded bg-base-100 px-1.5 py-0.5 dark:bg-base-800"
								>{$i18n.t('v{{version}}', { version: agent.version })}</span
							>
							<span class="rounded bg-base-100 px-1.5 py-0.5 capitalize dark:bg-base-800"
								>{agent.visibility}</span
							>
							{#if agent.model_id}<span class="truncate rounded bg-base-100 px-1.5 py-0.5 dark:bg-base-800"
									>{agent.model_id}</span
								>{/if}
						</div>
						<div class="mt-4 flex items-center gap-1.5">
							<button
								type="button"
								class="flex-1 rounded-lg bg-brand-red px-2 py-1.5 text-xs font-medium text-white transition hover:bg-brand-red-deep disabled:opacity-50"
								disabled={executingId === agent.id || agent.status !== 'active'}
								on:click={() => {
									runTask = '';
									runTarget = agent;
								}}
							>
								{executingId === agent.id ? $i18n.t('Starting…') : $i18n.t('Run')}
							</button>
							<button
								type="button"
								class="rounded-lg border border-base-300 px-2 py-1.5 text-xs text-base-700 transition hover:bg-base-100 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
								on:click={() => openEdit(agent)}>{$i18n.t('Edit')}</button
							>
							<button
								type="button"
								class="rounded-lg border border-base-300 px-2 py-1.5 text-xs text-base-700 transition hover:bg-base-100 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
								on:click={() => openHistory(agent)}>{$i18n.t('History')}</button
							>
							<button
								type="button"
								class="rounded-lg border border-base-300 px-2 py-1.5 text-xs text-base-700 transition hover:bg-base-100 disabled:opacity-50 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
								disabled={agent.status === 'archived'}
								on:click={() => toggleStatus(agent)}
							>
								{agent.status === 'active' ? $i18n.t('Disable') : $i18n.t('Enable')}
							</button>
							<button
								type="button"
								class="rounded-lg px-2 py-1.5 text-xs text-red-600 transition hover:bg-red-500/10 dark:text-red-400"
								on:click={() => (deleteTarget = agent)}>{$i18n.t('Delete')}</button
							>
						</div>
					</li>
				{/each}
			</ul>
		{/if}
	</div>
</div>

{#if showTemplates}
	<Modal size="lg" onRequestClose={() => (showTemplates = false)}>
		<div class="p-4">
			<h2 class="mb-3 text-base font-semibold text-base-900 dark:text-base-100">
				{$i18n.t('Agent templates')}
			</h2>
		<div class="grid gap-2 sm:grid-cols-2">
			{#each templates as tpl (tpl.id)}
				<button
					type="button"
					class="rounded-lg border border-base-200 p-3 text-left transition hover:border-brand-red hover:bg-base-50 dark:border-base-800 dark:hover:bg-base-900"
					on:click={() => openFromTemplate(tpl)}
				>
					<div class="text-sm font-medium text-base-900 dark:text-base-100">{tpl.name}</div>
					<div class="mt-1 line-clamp-2 text-xs text-base-500">{tpl.description}</div>
				</button>
			{/each}
			{#if templates.length === 0}
				<p class="text-sm text-base-500">{$i18n.t('No templates available.')}</p>
			{/if}
		</div>
		</div>
	</Modal>
{/if}

{#if showEditor}
	<Modal size="lg" onRequestClose={() => (showEditor = false)}>
		<div class="flex max-h-[80vh] flex-col gap-3 overflow-y-auto p-4">
			<h2 class="text-base font-semibold text-base-900 dark:text-base-100">
				{editing ? $i18n.t('Edit Agent') : $i18n.t('New Agent')}
			</h2>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Name')}</span>
				<input
					bind:value={form.name}
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</label>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Description')}</span>
				<input
					bind:value={form.description}
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</label>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Instructions (system prompt)')}</span>
				<textarea
					bind:value={form.instructions}
					rows="6"
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				></textarea>
			</label>
			<div class="grid grid-cols-2 gap-3">
				<label class="flex flex-col gap-1 text-sm">
					<span class="text-base-600 dark:text-base-300">{$i18n.t('Model ID (optional)')}</span>
					<input
						bind:value={form.model_id}
						placeholder={$i18n.t('Default model')}
						class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
					/>
				</label>
				<label class="flex flex-col gap-1 text-sm">
					<span class="text-base-600 dark:text-base-300">{$i18n.t('Visibility')}</span>
					<select
						bind:value={form.visibility}
						class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
					>
						<option value="private">{$i18n.t('Private')}</option>
						<option value="team">{$i18n.t('Team')}</option>
						{#if tenants.length > 0}
							<option value="tenant">{$i18n.t('Organization')}</option>
						{/if}
						<option value="public">{$i18n.t('Public')}</option>
					</select>
				</label>
			</div>
			{#if tenants.length > 0}
				<label class="flex flex-col gap-1 text-sm">
					<span class="text-base-600 dark:text-base-300">{$i18n.t('Organization')}</span>
					<select
						bind:value={form.tenant_id}
						class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
					>
						<option value={null}>{$i18n.t('Personal (no organization)')}</option>
						{#each tenants as tenant (tenant.id)}
							<option value={tenant.id}>{tenant.name}</option>
						{/each}
					</select>
					{#if form.visibility === 'tenant' && !form.tenant_id}
						<span class="text-xs text-amber-600 dark:text-amber-400"
							>{$i18n.t('Organization visibility requires selecting an organization.')}</span
						>
					{/if}
				</label>
			{/if}
			<label class="flex items-center gap-2 text-sm text-base-700 dark:text-base-200">
				<input type="checkbox" bind:checked={form.memory_enabled} class="size-4 accent-brand-red" />
				{$i18n.t('Enable memory')}
			</label>
			<div class="flex justify-end gap-2 pt-2">
				<button
					type="button"
					class="rounded-lg border border-base-300 px-3 py-1.5 text-sm dark:border-base-700"
					on:click={() => (showEditor = false)}>{$i18n.t('Cancel')}</button
				>
				<button
					type="button"
					class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-red-deep disabled:opacity-50"
					disabled={saving}
					on:click={save}
				>
					{saving ? $i18n.t('Saving…') : $i18n.t('Save')}
				</button>
			</div>
		</div>
	</Modal>
{/if}

{#if runTarget}
	<Modal size="md" onRequestClose={() => (runTarget = null)}>
		<div class="p-4">
			<h2 class="mb-1 text-base font-semibold text-base-900 dark:text-base-100">
				{$i18n.t('Run {{name}}', { name: runTarget.name })}
			</h2>
			<p class="mb-3 text-xs text-base-500">
				{$i18n.t('Optionally give the agent a task. Leave empty to open the chat and type yourself.')}
			</p>
			<textarea
				bind:value={runTask}
				rows="4"
				placeholder={$i18n.t('e.g. Summarize yesterday’s support tickets')}
				class="w-full rounded-lg border border-base-300 bg-base-0 px-3 py-2 text-sm text-base-900 focus:border-brand-red focus:outline-none dark:border-base-700 dark:bg-base-900 dark:text-base-100"
			></textarea>
			<div class="mt-3 flex justify-end gap-2">
				<button
					type="button"
					class="rounded-lg border border-base-300 px-3 py-1.5 text-sm dark:border-base-700"
					on:click={() => (runTarget = null)}>{$i18n.t('Cancel')}</button
				>
				<button
					type="button"
					class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-red-deep disabled:opacity-50"
					disabled={running}
					on:click={submitRun}
				>
					{running ? $i18n.t('Starting…') : $i18n.t('Run')}
				</button>
			</div>
		</div>
	</Modal>
{/if}

{#if historyTarget}
	<Modal size="lg" onRequestClose={() => (historyTarget = null)}>
		<div class="flex max-h-[80vh] flex-col gap-4 overflow-y-auto p-4">
			<h2 class="text-base font-semibold text-base-900 dark:text-base-100">
				{$i18n.t('History — {{name}}', { name: historyTarget.name })}
			</h2>
			{#if historyLoading}
				<div class="flex h-32 items-center justify-center"><Spinner /></div>
			{:else}
				<section>
					<h3 class="mb-2 text-sm font-medium text-base-700 dark:text-base-300">
						{$i18n.t('Executions')}
					</h3>
					{#if executions.length === 0}
						<p class="text-xs text-base-500">{$i18n.t('No executions yet.')}</p>
					{:else}
						<ul class="flex flex-col gap-1.5">
							{#each executions as exec (exec.id)}
								<li
									class="flex items-center gap-2 rounded-lg border border-base-200 px-3 py-2 text-xs dark:border-base-800"
								>
									<span
										class="rounded-full px-2 py-0.5 font-medium {exec.status === 'completed' ||
										exec.status === 'succeeded'
											? 'bg-green-500/15 text-green-700 dark:text-green-300'
											: exec.status === 'failed'
												? 'bg-red-500/15 text-red-700 dark:text-red-300'
												: 'bg-base-100 text-base-500 dark:bg-base-800'}"
									>
										{exec.status}
									</span>
									<span class="text-base-500">{formatTs(exec.created_at)}</span>
									{#if exec.tokens_in !== null || exec.tokens_out !== null}
										<span class="text-base-400"
											>{$i18n.t('{{in}}→{{out}} tok', {
												in: exec.tokens_in ?? 0,
												out: exec.tokens_out ?? 0
											})}</span
										>
									{/if}
									{#if exec.chat_id}
										<a
											href="/c/{exec.chat_id}"
											class="ms-auto text-brand-red hover:underline"
											>{$i18n.t('Open chat')}</a
										>
									{/if}
								</li>
							{/each}
						</ul>
					{/if}
				</section>
				<section>
					<h3 class="mb-2 text-sm font-medium text-base-700 dark:text-base-300">
						{$i18n.t('Versions')}
					</h3>
					{#if versions.length === 0}
						<p class="text-xs text-base-500">{$i18n.t('No versions recorded.')}</p>
					{:else}
						<ul class="flex flex-col gap-1.5">
							{#each versions as version (version.id)}
								<li
									class="flex items-center gap-2 rounded-lg border border-base-200 px-3 py-2 text-xs dark:border-base-800"
								>
									<span class="font-medium text-base-900 dark:text-base-100"
										>{$i18n.t('v{{version}}', { version: version.version })}</span
									>
									<span class="truncate text-base-500"
										>{snapshotField(version, 'name') || '—'}</span
									>
									<span class="text-base-400">{formatTs(version.created_at)}</span>
									<button
										type="button"
										class="ms-auto rounded border border-base-300 px-2 py-0.5 text-[11px] text-base-700 transition hover:bg-base-100 disabled:opacity-50 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
										disabled={restoringVersion !== null || version.version ===
											Number(historyTarget.version)}
										on:click={() => restoreVersion(version)}
									>
										{restoringVersion === version.version
											? $i18n.t('Restoring…')
											: $i18n.t('Restore')}
									</button>
								</li>
							{/each}
						</ul>
					{/if}
				</section>
			{/if}
			<div class="flex justify-end pt-1">
				<button
					type="button"
					class="rounded-lg border border-base-300 px-3 py-1.5 text-sm dark:border-base-700"
					on:click={() => (historyTarget = null)}>{$i18n.t('Close')}</button
				>
			</div>
		</div>
	</Modal>
{/if}

<ConfirmDialog
	show={deleteTarget !== null}
	title={$i18n.t('Delete Agent')}
	message={$i18n.t('Delete "{{name}}"? This cannot be undone.', { name: deleteTarget?.name ?? '' })}
	confirmLabel={$i18n.t('Delete')}
	on:confirm={remove}
	on:cancel={() => (deleteTarget = null)}
/>
