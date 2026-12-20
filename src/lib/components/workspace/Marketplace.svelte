<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import {
		getMarketplaceListings,
		getMyInstalls,
		installListing,
		uninstallListing,
		type MarketplaceInstall,
		type MarketplaceListing
	} from '$lib/apis/marketplace';
	import PageTitle from '$lib/components/common/PageTitle.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	const TYPES = ['agent', 'workflow', 'mcp_server', 'knowledge_template', 'model', 'tool', 'skill'];

	let listings: MarketplaceListing[] = [];
	let installs: MarketplaceInstall[] = [];
	let installedIds = new Set<string>();
	let loading = true;
	let query = '';
	let typeFilter = '';
	let busyId: string | null = null;

	async function load() {
		loading = true;
		try {
			const token = getAccessToken();
			const [items, mine] = await Promise.all([
				getMarketplaceListings(token, { q: query || undefined, resource_type: typeFilter || undefined }),
				getMyInstalls(token).catch(() => [])
			]);
			listings = items;
			installs = mine;
			installedIds = new Set(mine.map((i) => i.listing_id));
		} catch (e: any) {
			toast.error(e?.toString?.() ?? $i18n.t('Failed to load marketplace.'));
		} finally {
			loading = false;
		}
	}

	async function toggleInstall(listing: MarketplaceListing) {
		busyId = listing.id;
		try {
			const token = getAccessToken();
			if (installedIds.has(listing.id)) {
				await uninstallListing(token, listing.id);
				installedIds.delete(listing.id);
				toast.success($i18n.t('Uninstalled.'));
			} else {
				await installListing(token, listing.id);
				installedIds.add(listing.id);
				toast.success($i18n.t('Installed.'));
			}
		} catch (e: any) {
			toast.error(e?.toString?.() ?? $i18n.t('Install failed.'));
		} finally {
			busyId = null;
		}
	}

	let searchTimer: ReturnType<typeof setTimeout>;
	function onSearch() {
		clearTimeout(searchTimer);
		searchTimer = setTimeout(load, 300);
	}

	onMount(load);
</script>

<PageTitle title={$i18n.t('Marketplace')} />

<div class="flex h-full min-h-0 w-full flex-col">
	<div class="flex flex-wrap items-center gap-2 px-4 pt-4 md:px-6">
		<h1 class="text-lg font-semibold text-base-900 dark:text-base-100">{$i18n.t('Marketplace')}</h1>
		<span class="text-sm text-base-500">{listings.length}</span>
		<div class="ms-auto flex items-center gap-2">
			<select
				bind:value={typeFilter}
				on:change={load}
				class="rounded-lg border border-base-300 bg-base-0 px-2 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
			>
				<option value="">{$i18n.t('All types')}</option>
				{#each TYPES as t (t)}
					<option value={t}>{t.replace('_', ' ')}</option>
				{/each}
			</select>
			<input
				bind:value={query}
				on:input={onSearch}
				type="search"
				placeholder={$i18n.t('Search marketplace')}
				class="w-48 rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900 md:w-64"
			/>
		</div>
	</div>

	<div class="mt-4 flex-1 overflow-y-auto px-4 pb-6 md:px-6">
		{#if loading}
			<div class="flex h-40 items-center justify-center"><Spinner /></div>
		{:else if listings.length === 0}
			<p class="py-10 text-center text-sm text-base-500">
				{$i18n.t('Nothing published yet. Check back soon.')}
			</p>
		{:else}
			<ul class="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
				{#each listings as listing (listing.id)}
					<li
						class="flex flex-col rounded-xl border border-base-200 bg-base-0 p-4 dark:border-base-800 dark:bg-base-900"
					>
						<div class="flex items-start justify-between gap-2">
							<h3 class="truncate text-sm font-medium text-base-900 dark:text-base-100">
								{listing.name}
							</h3>
							<span class="shrink-0 rounded bg-base-100 px-1.5 py-0.5 text-[11px] text-base-500 dark:bg-base-800"
								>{listing.resource_type.replace('_', ' ')}</span
							>
						</div>
						{#if listing.description}
							<p class="mt-1 line-clamp-2 text-xs text-base-500">{listing.description}</p>
						{/if}
						<div class="mt-3 flex items-center gap-2 text-[11px] text-base-400 dark:text-base-500">
							<span>v{listing.version}</span>
							{#if listing.category}<span>· {listing.category}</span>{/if}
							<span>· {$i18n.t('{{count}} installs', { count: listing.downloads })}</span>
						</div>
						<div class="mt-4">
							<button
								type="button"
								class="w-full rounded-lg px-2 py-1.5 text-xs font-medium transition disabled:opacity-50 {installedIds.has(
									listing.id
								)
									? 'border border-base-300 text-base-700 hover:bg-base-100 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800'
									: 'bg-brand-red text-white hover:bg-brand-red-deep'}"
								disabled={busyId === listing.id}
								on:click={() => toggleInstall(listing)}
							>
								{busyId === listing.id
									? $i18n.t('Working…')
									: installedIds.has(listing.id)
										? $i18n.t('Uninstall')
										: $i18n.t('Install')}
							</button>
						</div>
					</li>
				{/each}
			</ul>
		{/if}
	</div>
</div>
