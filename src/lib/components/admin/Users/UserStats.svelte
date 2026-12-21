<script lang="ts">
	import { getContext } from 'svelte';
	import type { UserDirectoryStats } from '$lib/apis/users';

	const i18n: any = getContext('i18n');

	export let stats: UserDirectoryStats | null = null;
	export let onSelect: (filter: { role?: string }) => void = () => {};

	const cards = [
		{ key: 'total', label: 'Total users', filter: null },
		{ key: 'active_7d', label: 'Active this week', filter: null },
		{ key: 'admins', label: 'Admins', filter: 'admin' },
		{ key: 'pending', label: 'Pending approval', filter: 'pending' }
	] as const;
</script>

<div class="mb-3 grid grid-cols-2 gap-2 md:grid-cols-4" aria-label={$i18n.t('User statistics')}>
	{#each cards as card (card.key)}
		{#if stats === null}
			<div
				class="h-[3.25rem] animate-pulse rounded-xl border border-base-100 bg-base-50 dark:border-base-850 dark:bg-base-850/50"
			></div>
		{:else if card.filter}
			<button
				type="button"
				class="flex flex-col items-start rounded-xl border border-base-100 bg-base-50 px-3 py-2 text-start transition-colors hover:border-base-200 hover:bg-base-100/60 dark:border-base-850 dark:bg-base-850/50 dark:hover:border-base-800 dark:hover:bg-base-800/40 cursor-pointer"
				on:click={() => onSelect({ role: card.filter ?? undefined })}
			>
				<span class="text-lg font-semibold leading-6 text-base-900 dark:text-base-100">
					{stats[card.key].toLocaleString()}
				</span>
				<span class="text-xs text-base-500 dark:text-base-400">{$i18n.t(card.label)}</span>
			</button>
		{:else}
			<div
				class="flex flex-col items-start rounded-xl border border-base-100 bg-base-50 px-3 py-2 text-start dark:border-base-850 dark:bg-base-850/50"
			>
				<span class="text-lg font-semibold leading-6 text-base-900 dark:text-base-100">
					{stats[card.key].toLocaleString()}
				</span>
				<span class="text-xs text-base-500 dark:text-base-400">{$i18n.t(card.label)}</span>
			</div>
		{/if}
	{/each}
</div>
