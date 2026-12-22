<script lang="ts">
	import { getContext } from 'svelte';

	import FileNavIcon from '$lib/components/chat/FileNav/Icon.svelte';
	import FilterMenu from '$lib/components/workspace/common/FilterMenu.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';
	import Plus from '$lib/components/icons/Plus.svelte';

	const i18n: any = getContext('i18n');

	export let query: string;
	export let show = 'active';
	export let roleFilter = '';
	export let groupFilter = '';
	export let groups: { id: string; name: string }[] = [];
	export let orderBy = 'created_at';
	export let direction = 'asc';
	export let total: number | null = null;
	export let searchInput: HTMLInputElement;

	export let onSearchInput: () => void = () => {};
	export let onFiltersChange: (patch: {
		show?: string;
		roleFilter?: string;
		groupFilter?: string;
		orderBy?: string;
		direction?: string;
	}) => void = () => {};
	export let onAddUser: () => void = () => {};

	const views = [
		{ id: 'active', label: 'Active' },
		{ id: 'archived', label: 'Archived' },
		{ id: 'all', label: 'All' }
	] as const;

	const roleLabels: Record<string, string> = {
		admin: 'Admin',
		user: 'User',
		pending: 'Pending'
	};

	$: groupName = groups.find((g) => g.id === groupFilter)?.name ?? '';

	$: chips = [
		...(roleFilter ? [{ key: 'roleFilter', label: $i18n.t(roleLabels[roleFilter] ?? roleFilter) }] : []),
		...(groupFilter && groupName
			? [{ key: 'groupFilter', label: `${$i18n.t('Group')}: ${groupName}` }]
			: []),
		...(show !== 'active' ? [{ key: 'show', label: $i18n.t(show === 'archived' ? 'Archived' : 'All') }] : [])
	];

	const clearChip = (key: string) => {
		if (key === 'show') onFiltersChange({ show: 'active' });
		else onFiltersChange({ [key]: '' });
	};
</script>

<div class="sticky top-0 z-10 bg-base-0 dark:bg-base-900">
	<div class="flex h-8 items-center gap-1">
		<div class="sr-only" aria-live="polite" aria-atomic="true">
			{#if (query || roleFilter || groupFilter || show !== 'active') && total !== null}
				{total === 0
					? $i18n.t('No results found')
					: total === 1
						? $i18n.t('1 item')
						: $i18n.t('{{count}} items', { count: total })}
			{/if}
		</div>
		<label
			class="flex h-full min-w-0 flex-1 items-center gap-2 px-1 text-base-400 dark:text-base-500"
		>
			<FileNavIcon name="search" class="size-3.5 shrink-0" />
			<input
				class="min-w-0 flex-1 bg-transparent text-[0.8125rem] text-base-800 outline-hidden placeholder:text-base-400 dark:text-base-100 dark:placeholder:text-base-500"
				bind:this={searchInput}
				bind:value={query}
				on:input={onSearchInput}
				aria-label={$i18n.t('Search')}
				placeholder={$i18n.t('Search users by name or email')}
			/>
			{#if query}
				<button
					type="button"
					class="flex size-4 shrink-0 items-center justify-center rounded-full hover:text-base-700 dark:hover:text-base-200"
					aria-label={$i18n.t('Clear search')}
					on:click={() => {
						query = '';
						onSearchInput();
						searchInput?.focus();
					}}
				>
					<XMark className="size-3" strokeWidth="2" />
				</button>
			{/if}
		</label>

		<div class="flex shrink-0 items-center gap-1">
			<div
				class="flex items-center gap-0.5 rounded-full bg-base-50 p-0.5 dark:bg-base-850"
				role="group"
				aria-label={$i18n.t('Filter users')}
			>
				{#each views as view (view.id)}
					<button
						type="button"
						class="rounded-full px-2.5 py-0.5 text-xs font-medium transition-colors {show === view.id
							? 'bg-white text-base-900 shadow-sm dark:bg-base-800 dark:text-base-100'
							: 'text-base-500 hover:text-base-800 dark:text-base-400 dark:hover:text-base-200'}"
						aria-pressed={show === view.id}
						on:click={() => onFiltersChange({ show: view.id })}
					>
						{$i18n.t(view.label)}
					</button>
				{/each}
			</div>

			<FilterMenu
				sections={[
					{
						label: $i18n.t('Role'),
						value: roleFilter,
						items: [
							{ value: 'admin', label: $i18n.t('Admin') },
							{ value: 'user', label: $i18n.t('User') },
							{ value: 'pending', label: $i18n.t('Pending') }
						],
						onChange: (value: string) => onFiltersChange({ roleFilter: value })
					},
					...(groups.length > 0
						? [
								{
									label: $i18n.t('Group'),
									value: groupFilter,
									items: groups.map((group) => ({ value: group.id, label: group.name })),
									onChange: (value: string) => onFiltersChange({ groupFilter: value })
								}
							]
						: []),
					{
						label: $i18n.t('Sort'),
						value: orderBy === 'created_at' ? '' : orderBy,
						items: [
							{ value: 'name', label: $i18n.t('Name') },
							{ value: 'email', label: $i18n.t('Email') },
							{ value: 'role', label: $i18n.t('Role') },
							{ value: 'last_active_at', label: $i18n.t('Last Active') }
						],
						onChange: (value: string) =>
							onFiltersChange({
								orderBy: value || 'created_at',
								direction: value === 'last_active_at' ? 'desc' : 'asc'
							})
					}
				]}
			/>
			<button
				type="button"
				class="relative flex size-6.5 shrink-0 items-center justify-center rounded-full border border-base-100 bg-base-50/60 text-base-500 transition-colors hover:bg-base-100 hover:text-base-900 aria-expanded:bg-base-100 aria-expanded:text-base-900 dark:border-base-850 dark:bg-base-850/50 dark:text-base-400 dark:hover:bg-base-850 dark:hover:text-base-0 dark:aria-expanded:bg-base-850 dark:aria-expanded:text-base-0"
				aria-label={$i18n.t('Add User')}
				title={$i18n.t('Add User')}
				on:click={onAddUser}
			>
				<Plus className="size-3.5" strokeWidth="2" />
			</button>
		</div>
	</div>
</div>

{#if chips.length > 0}
	<div class="mb-2 flex flex-wrap items-center gap-1.5">
		{#each chips as chip (chip.key)}
			<button
				type="button"
				class="flex items-center gap-1 rounded-full border border-base-100 bg-base-50 px-2 py-0.5 text-xs text-base-600 transition-colors hover:border-base-200 hover:text-base-900 dark:border-base-850 dark:bg-base-850/60 dark:text-base-300 dark:hover:text-base-100"
				aria-label={$i18n.t('Remove filter')}
				on:click={() => clearChip(chip.key)}
			>
				{chip.label}
				<XMark className="size-3" strokeWidth="2" />
			</button>
		{/each}
		<button
			type="button"
			class="text-xs text-base-400 underline-offset-2 hover:text-base-700 hover:underline dark:text-base-500 dark:hover:text-base-300"
			on:click={() =>
				onFiltersChange({ show: 'active', roleFilter: '', groupFilter: '', orderBy: 'created_at', direction: 'asc' })}
		>
			{$i18n.t('Clear all')}
		</button>
	</div>
{/if}
