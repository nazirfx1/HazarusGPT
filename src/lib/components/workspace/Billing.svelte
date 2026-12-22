<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import { user } from '$lib/stores';
	import {
		getAdminUsage,
		getAdminUsageByModel,
		getAdminUsageRollup,
		getBillingPlans,
		getMySubscription,
		getMyUsage,
		getMyUsageByModel,
		setMySubscription,
		type BillingPlan,
		type ModelUsage,
		type Subscription,
		type UsageEventRow,
		type UsageRollupRow
	} from '$lib/apis/billing';
	import PageTitle from '$lib/components/common/PageTitle.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	let plans: BillingPlan[] = [];
	let subscription: Subscription | null = null;
	let currentPlan: BillingPlan | null = null;
	let usage: Record<string, number> = {};
	let usageByModel: ModelUsage[] = [];
	let adminEvents: UsageEventRow[] = [];
	let adminRollup: UsageRollupRow[] = [];
	let adminByModel: ModelUsage[] = [];
	let adminOwnerType = '';
	let adminResource = '';
	let adminDays = 30;
	let adminLoading = false;
	let loading = true;
	let changing = false;

	const QUOTA_LABELS: Record<string, string> = {
		chat_messages_per_day: 'Chat messages / day',
		agent_executions_per_day: 'Agent runs / day',
		storage_mb: 'Storage (MB)',
		api_calls_per_day: 'API calls / day'
	};

	async function load() {
		loading = true;
		try {
			const token = getAccessToken();
			const [planList, sub, usageRes, byModelRes] = await Promise.all([
				getBillingPlans(token),
				getMySubscription(token),
				getMyUsage(token, 30),
				getMyUsageByModel(token, 30).catch(() => ({ by_model: [] }))
			]);
			plans = planList;
			subscription = sub.subscription;
			currentPlan = sub.plan;
			usage = usageRes.usage;
			usageByModel = byModelRes.by_model;
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to load billing.'));
		} finally {
			loading = false;
		}
		loadAdminUsage();
	}

	async function loadAdminUsage() {
		if ($user?.role !== 'admin') return;
		adminLoading = true;
		try {
			const token = getAccessToken();
			const [events, rollup, byModel] = await Promise.all([
				getAdminUsage(token, {
					owner_type: adminOwnerType || undefined,
					resource: adminResource || undefined,
					days: adminDays
				}),
				getAdminUsageRollup(token, adminDays),
				getAdminUsageByModel(token, adminDays).catch(() => ({ by_model: [] }))
			]);
			adminEvents = events.events.slice(0, 100);
			adminRollup = rollup.rollup;
			adminByModel = byModel.by_model;
		} catch {
			// admin analytics are best-effort
		} finally {
			adminLoading = false;
		}
	}

	const isAdmin = () => $user?.role === 'admin';
	const fmtTime = (ts: number) => new Date(ts * 1000).toLocaleString();

	async function choose(plan: BillingPlan) {
		if (plan.id === subscription?.plan_id) return;
		changing = true;
		try {
			subscription = await setMySubscription(getAccessToken(), plan.id);
			toast.success($i18n.t('Plan updated.'));
			await load();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to change plan.'));
		} finally {
			changing = false;
		}
	}

	const fmt = (v: number) => (v < 0 ? $i18n.t('Unlimited') : v.toLocaleString());

	onMount(load);
</script>

<PageTitle title={$i18n.t('Billing')} />

<div class="h-full min-h-0 w-full overflow-y-auto">
	<div class="mx-auto max-w-5xl px-4 py-6 md:px-6">
		<h1 class="text-lg font-semibold text-base-900 dark:text-base-100">{$i18n.t('Billing & Plans')}</h1>

		{#if loading}
			<div class="flex h-40 items-center justify-center"><Spinner /></div>
		{:else}
			{#if subscription}
				<div class="mt-4 rounded-xl border border-base-200 bg-base-0 p-4 dark:border-base-800 dark:bg-base-900">
					<div class="text-sm text-base-600 dark:text-base-300">
						{$i18n.t('Current plan')}: <span class="font-medium text-base-900 dark:text-base-100"
							>{currentPlan?.name ?? subscription.plan_id}</span
						>
						<span class="ms-2 rounded-full bg-green-500/15 px-2 py-0.5 text-[11px] text-green-700 dark:text-green-300"
							>{subscription.status}</span
						>
					</div>
				</div>
			{/if}

			{#if Object.keys(usage).length > 0}
				<div class="mt-4 rounded-xl border border-base-200 bg-base-0 p-4 dark:border-base-800 dark:bg-base-900">
					<h2 class="text-sm font-medium text-base-900 dark:text-base-100">{$i18n.t('Usage (last 30 days)')}</h2>
					<ul class="mt-2 space-y-1 text-sm text-base-600 dark:text-base-300">
						{#each Object.entries(usage) as [resource, total] (resource)}
							<li class="flex justify-between">
								<span>{resource.replace(/_/g, ' ')}</span>
								<span class="font-medium text-base-900 dark:text-base-100">{total.toLocaleString()}</span>
							</li>
						{/each}
					</ul>
				</div>
			{/if}

			{#if usageByModel.length > 0}
				<div class="mt-4 rounded-xl border border-base-200 bg-base-0 p-4 dark:border-base-800 dark:bg-base-900">
					<h2 class="text-sm font-medium text-base-900 dark:text-base-100">
						{$i18n.t('Usage by model (last 30 days)')}
					</h2>
					<div class="mt-2 overflow-x-auto">
						<table class="w-full text-left text-xs">
							<thead>
								<tr class="text-base-400 dark:text-base-500">
									<th class="pb-1 pe-3 font-medium">{$i18n.t('Model')}</th>
									<th class="pb-1 pe-3 font-medium">{$i18n.t('Resource')}</th>
									<th class="pb-1 pe-3 text-end font-medium">{$i18n.t('Calls')}</th>
									<th class="pb-1 pe-3 text-end font-medium">{$i18n.t('Tokens in')}</th>
									<th class="pb-1 text-end font-medium">{$i18n.t('Tokens out')}</th>
								</tr>
							</thead>
							<tbody class="text-base-700 dark:text-base-200">
								{#each usageByModel as row (row.model + row.resource)}
									<tr class="border-t border-base-100 dark:border-base-800">
										<td class="max-w-48 truncate py-1.5 pe-3">{row.model}</td>
										<td class="py-1.5 pe-3">{row.resource.replace(/_/g, ' ')}</td>
										<td class="py-1.5 pe-3 text-end font-medium">{row.units.toLocaleString()}</td>
										<td class="py-1.5 pe-3 text-end">{row.tokens_in.toLocaleString()}</td>
										<td class="py-1.5 text-end">{row.tokens_out.toLocaleString()}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				</div>
			{/if}

			<div class="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
				{#each plans as plan (plan.id)}
					<div
						class="flex flex-col rounded-xl border p-4 {subscription?.plan_id === plan.id
							? 'border-brand-red ring-1 ring-brand-red'
							: 'border-base-200 dark:border-base-800'} bg-base-0 dark:bg-base-900"
					>
						<h3 class="text-sm font-semibold text-base-900 dark:text-base-100">{plan.name}</h3>
						{#if plan.description}
							<p class="mt-1 text-xs text-base-500">{plan.description}</p>
						{/if}
						<ul class="mt-3 flex-1 space-y-1 text-xs text-base-600 dark:text-base-300">
							{#each Object.entries(plan.quotas) as [key, limit] (key)}
								<li class="flex justify-between gap-2">
									<span>{QUOTA_LABELS[key] ?? key.replace(/_/g, ' ')}</span>
									<span class="font-medium">{fmt(limit)}</span>
								</li>
							{/each}
						</ul>
						<button
							type="button"
							class="mt-4 w-full rounded-lg px-2 py-1.5 text-xs font-medium transition disabled:opacity-50 {subscription?.plan_id ===
							plan.id
								? 'border border-base-300 text-base-500 dark:border-base-700'
								: 'bg-brand-red text-white hover:bg-brand-red-deep'}"
							disabled={changing || subscription?.plan_id === plan.id}
							on:click={() => choose(plan)}
						>
							{subscription?.plan_id === plan.id ? $i18n.t('Current') : $i18n.t('Choose')}
						</button>
					</div>
				{/each}
			</div>
			<p class="mt-4 text-center text-xs text-base-400 dark:text-base-500">
				{$i18n.t('Payment processing is not yet connected — plan changes are recorded for billing integration.')}
			</p>

			{#if isAdmin()}
				<section class="mt-8">
					<h2 class="text-sm font-semibold text-base-900 dark:text-base-100">
						{$i18n.t('Organization analytics')}
					</h2>
					<div class="mt-2 flex flex-wrap items-center gap-2">
						<select
							bind:value={adminOwnerType}
							on:change={loadAdminUsage}
							class="rounded-lg border border-base-300 bg-base-0 px-2 py-1 text-xs dark:border-base-700 dark:bg-base-900"
						>
							<option value="">{$i18n.t('All owners')}</option>
							<option value="user">{$i18n.t('Users')}</option>
							<option value="team">{$i18n.t('Teams')}</option>
						</select>
						<select
							bind:value={adminResource}
							on:change={loadAdminUsage}
							class="rounded-lg border border-base-300 bg-base-0 px-2 py-1 text-xs dark:border-base-700 dark:bg-base-900"
						>
							<option value="">{$i18n.t('All resources')}</option>
							{#each ['chat', 'agent_execution', 'workflow_execution', 'mcp_call', 'api_call', 'storage_mb'] as r (r)}
								<option value={r}>{r.replace(/_/g, ' ')}</option>
							{/each}
						</select>
						<select
							bind:value={adminDays}
							on:change={loadAdminUsage}
							class="rounded-lg border border-base-300 bg-base-0 px-2 py-1 text-xs dark:border-base-700 dark:bg-base-900"
						>
							{#each [7, 30, 90] as d (d)}
								<option value={d}>{d}d</option>
							{/each}
						</select>
					</div>

					{#if adminRollup.length > 0}
						<div class="mt-3 overflow-x-auto rounded-xl border border-base-200 dark:border-base-800">
							<table class="w-full text-left text-xs">
								<thead class="bg-base-50 text-base-500 dark:bg-base-900 dark:text-base-400">
									<tr>
										<th class="px-3 py-1.5 font-medium">{$i18n.t('Owner')}</th>
										<th class="px-3 py-1.5 font-medium">{$i18n.t('Type')}</th>
										<th class="px-3 py-1.5 font-medium">{$i18n.t('Resource')}</th>
										<th class="px-3 py-1.5 text-end font-medium">{$i18n.t('Units')}</th>
									</tr>
								</thead>
								<tbody class="divide-y divide-base-100 dark:divide-base-800">
									{#each adminRollup.slice(0, 25) as row, i (i)}
										<tr>
											<td class="max-w-40 truncate px-3 py-1.5">{row.owner_id}</td>
											<td class="px-3 py-1.5">{row.owner_type}</td>
											<td class="px-3 py-1.5">{row.resource.replace(/_/g, ' ')}</td>
											<td class="px-3 py-1.5 text-end font-medium">{row.units.toLocaleString()}</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					{/if}

					{#if adminByModel.length > 0}
						<h3 class="mt-4 text-xs font-semibold text-base-500">
							{$i18n.t('Usage by model (organization, last {{days}} days)', { days: adminDays })}
						</h3>
						<div class="mt-1 overflow-x-auto rounded-xl border border-base-200 dark:border-base-800">
							<table class="w-full text-left text-xs">
								<thead class="bg-base-50 text-base-500 dark:bg-base-900 dark:text-base-400">
									<tr>
										<th class="px-3 py-1.5 font-medium">{$i18n.t('Model')}</th>
										<th class="px-3 py-1.5 font-medium">{$i18n.t('Resource')}</th>
										<th class="px-3 py-1.5 text-end font-medium">{$i18n.t('Calls')}</th>
										<th class="px-3 py-1.5 text-end font-medium">{$i18n.t('Tokens in')}</th>
										<th class="px-3 py-1.5 text-end font-medium">{$i18n.t('Tokens out')}</th>
									</tr>
								</thead>
								<tbody class="divide-y divide-base-100 dark:divide-base-800">
									{#each adminByModel.slice(0, 25) as row, i (i)}
										<tr>
											<td class="max-w-48 truncate px-3 py-1.5">{row.model}</td>
											<td class="px-3 py-1.5">{row.resource.replace(/_/g, ' ')}</td>
											<td class="px-3 py-1.5 text-end font-medium">{row.units.toLocaleString()}</td>
											<td class="px-3 py-1.5 text-end">{row.tokens_in.toLocaleString()}</td>
											<td class="px-3 py-1.5 text-end">{row.tokens_out.toLocaleString()}</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					{/if}

					{#if adminEvents.length > 0}
						<h3 class="mt-4 text-xs font-semibold text-base-500">{$i18n.t('Recent events')}</h3>
						<div class="mt-1 max-h-72 overflow-y-auto rounded-xl border border-base-200 dark:border-base-800">
							<table class="w-full text-left text-xs">
								<tbody class="divide-y divide-base-100 dark:divide-base-800">
									{#each adminEvents as event (event.id)}
										<tr>
											<td class="whitespace-nowrap px-3 py-1.5 text-base-500"
												>{fmtTime(event.created_at)}</td
											>
											<td class="max-w-32 truncate px-3 py-1.5">{event.owner_id}</td>
											<td class="px-3 py-1.5">{event.resource.replace(/_/g, ' ')}</td>
											<td class="max-w-40 truncate px-3 py-1.5">{event.model ?? '—'}</td>
											<td class="px-3 py-1.5 text-end">{event.units}</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					{:else if !adminLoading}
						<p class="mt-3 text-xs text-base-400">{$i18n.t('No usage events in this window.')}</p>
					{/if}
				</section>
			{/if}
		{/if}
	</div>
</div>
