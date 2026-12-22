<script lang="ts">
	import { getContext } from 'svelte';
	import XMark from '$lib/components/icons/XMark.svelte';
	import Archive from '$lib/components/icons/Archive.svelte';
	import Trash from '$lib/components/icons/Trash.svelte';

	const i18n: any = getContext('i18n');

	export let count = 0;
	export let busy = false;
	export let archivedView = false;
	export let onArchive: () => void = () => {};
	export let onDelete: () => void = () => {};
	export let onSetRole: (role: string) => void = () => {};
	export let onClear: () => void = () => {};
</script>

{#if count > 0}
	<div
		class="fixed bottom-4 left-1/2 z-50 flex -translate-x-1/2 items-center gap-1 rounded-full bg-base-900 py-1.5 pl-4 pr-1.5 text-base-0 shadow-xl dark:bg-base-100 dark:text-base-900"
		role="toolbar"
		aria-label={$i18n.t('Bulk actions')}
	>
		<span class="pe-1 text-xs font-medium">
			{$i18n.t('{{count}} selected', { count })}
		</span>

		<button
			type="button"
			class="flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium transition-colors hover:bg-white/10 disabled:opacity-50 dark:hover:bg-black/10"
			disabled={busy}
			on:click={onArchive}
		>
			<Archive className="size-3.5" />
			{archivedView ? $i18n.t('Restore') : $i18n.t('Archive')}
		</button>

		<label class="flex items-center">
			<span class="sr-only">{$i18n.t('Set role')}</span>
			<select
				class="cursor-pointer appearance-none rounded-full bg-transparent py-1 pl-2 pr-1 text-xs font-medium outline-hidden transition-colors hover:bg-white/10 disabled:opacity-50 dark:hover:bg-black/10 [&>option]:text-base-900"
				disabled={busy}
				value=""
				on:change={(e) => {
					const role = e.currentTarget.value;
					e.currentTarget.value = '';
					if (role) onSetRole(role);
				}}
			>
				<option value="" disabled>{$i18n.t('Set role…')}</option>
				<option value="user">{$i18n.t('User')}</option>
				<option value="admin">{$i18n.t('Admin')}</option>
				<option value="pending">{$i18n.t('Pending')}</option>
			</select>
		</label>

		<button
			type="button"
			class="flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium text-red-300 transition-colors hover:bg-red-500/20 disabled:opacity-50 dark:text-red-600"
			disabled={busy}
			on:click={onDelete}
		>
			<Trash className="size-3.5" />
			{$i18n.t('Delete')}
		</button>

		<button
			type="button"
			class="ms-1 flex size-6 items-center justify-center rounded-full transition-colors hover:bg-white/10 disabled:opacity-50 dark:hover:bg-black/10"
			disabled={busy}
			aria-label={$i18n.t('Clear selection')}
			on:click={onClear}
		>
			<XMark className="size-3.5" />
		</button>
	</div>
{/if}
