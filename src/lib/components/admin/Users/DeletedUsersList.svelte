<script lang="ts">
	import { getAccessToken } from '$lib/stores/session';
	import { getContext, onMount } from 'svelte';

	import dayjs from 'dayjs';
	import relativeTime from 'dayjs/plugin/relativeTime';
	import localizedFormat from 'dayjs/plugin/localizedFormat';
	dayjs.extend(relativeTime);
	dayjs.extend(localizedFormat);

	import { toast } from 'svelte-sonner';

	import { getDeletedUsers, removeDeletedUserTombstone } from '$lib/apis/users';
	import type { DeletedUserTombstone } from '$lib/apis/users';
	import { mobile } from '$lib/stores';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import ShieldCheck from '$lib/components/icons/ShieldCheck.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';

	const i18n: any = getContext('i18n');

	let records: DeletedUserTombstone[] | null = null;
	let query = '';
	let selectedRecord: DeletedUserTombstone | null = null;
	let showUnblockConfirmDialog = false;

	const getDeletedUserList = async () => {
		const res = await getDeletedUsers(getAccessToken()).catch((error) => {
			toast.error(`${error}`);
			return null;
		});

		if (res) {
			records = res;
		}
	};

	const unblockHandler = async (id: string) => {
		const res = await removeDeletedUserTombstone(getAccessToken(), id).catch((error) => {
			toast.error(`${error}`);
			return null;
		});

		if (res) {
			toast.success($i18n.t('Access restored — this identity can register again.'));
			records = (records ?? []).filter((record) => record.id !== id);
		}
	};

	$: filteredRecords = (records ?? []).filter((record) => {
		const q = query.trim().toLowerCase();
		if (!q) return true;
		return (
			record.email.toLowerCase().includes(q) ||
			(record.name ?? '').toLowerCase().includes(q) ||
			Object.keys(record.oauth ?? {}).some((provider) => provider.toLowerCase().includes(q))
		);
	});

	onMount(async () => {
		await getDeletedUserList();
	});
</script>

<ConfirmDialog
	bind:show={showUnblockConfirmDialog}
	on:confirm={async () => {
		if (selectedRecord) {
			await unblockHandler(selectedRecord.id);
		}
	}}
/>

{#if records === null}
	<div class="my-10">
		<Spinner className="size-5" />
	</div>
{:else if records.length === 0}
	<div class="my-10 flex flex-col items-center gap-2 text-center">
		<ShieldCheck className="size-8 text-base-300 dark:text-base-600" />
		<p class="text-sm text-base-500 dark:text-base-400">
			{$i18n.t('No deleted users')}
		</p>
		<p class="text-xs text-base-400 dark:text-base-500">
			{$i18n.t('Identities blocked from re-registering will appear here.')}
		</p>
	</div>
{:else}
	<div class="sticky top-0 z-10 bg-base-0 dark:bg-base-900">
		<div class="flex h-8 items-center gap-1">
			<label
				class="flex h-full min-w-0 flex-1 items-center gap-2 px-1 text-base-400 dark:text-base-500"
			>
				<input
					class="min-w-0 flex-1 bg-transparent text-[0.8125rem] text-base-800 outline-hidden placeholder:text-base-400 dark:text-base-100 dark:placeholder:text-base-500"
					bind:value={query}
					aria-label={$i18n.t('Search')}
					placeholder={$i18n.t('Search deleted users')}
				/>
				{#if query}
					<button
						type="button"
						class="flex size-4 shrink-0 items-center justify-center rounded-full hover:text-base-700 dark:hover:text-base-200"
						aria-label={$i18n.t('Clear search')}
						on:click={() => (query = '')}
					>
						<XMark className="size-3" strokeWidth="2" />
					</button>
				{/if}
			</label>
		</div>
	</div>

	{#if $mobile}
		<div class="flex flex-col gap-2.5 px-1 pb-4 pt-1" id="deleted-user-list-mobile">
			{#each filteredRecords as record (record.id)}
				<div
					class="rounded-2xl border border-base-200 bg-base-0 p-3.5 dark:border-base-800 dark:bg-base-900"
				>
					<div class="flex items-start gap-3">
						<div
							class="flex size-10 shrink-0 items-center justify-center rounded-full bg-base-100 text-sm font-medium text-base-600 dark:bg-base-800 dark:text-base-300"
						>
							{(record.name ?? record.email ?? '?').charAt(0).toUpperCase()}
						</div>
						<div class="min-w-0 flex-1">
							<div class="truncate text-sm font-medium text-base-900 dark:text-base-100">
								{record.name || record.email}
							</div>
							<div class="truncate text-xs text-base-500 dark:text-base-400">
								{record.email}
							</div>
							<div class="mt-1.5 flex flex-wrap items-center gap-1.5">
								<span
									class="rounded-full bg-base-100 px-2 py-0.5 text-[0.6875rem] text-base-600 dark:bg-base-800 dark:text-base-300"
								>
									{$i18n.t('Email')}
								</span>
								{#each Object.keys(record.oauth ?? {}) as provider}
									<Tooltip content={record.oauth?.[provider]?.sub ? `${provider}: ${record.oauth[provider].sub}` : provider}>
										<span
											class="rounded-full bg-base-100 px-2 py-0.5 text-[0.6875rem] text-base-600 dark:bg-base-800 dark:text-base-300"
										>
											{provider}
										</span>
									</Tooltip>
								{/each}
							</div>
						</div>
					</div>
					<div class="mt-2.5 flex items-center justify-between gap-2">
						<span
							class="text-[0.6875rem] text-base-400 dark:text-base-500"
							title={dayjs(record.created_at * 1000).format('LLL')}
						>
							{$i18n.t('Deleted')} {dayjs(record.created_at * 1000).fromNow()}
						</span>
						<button
							type="button"
							class="flex items-center gap-1.5 rounded-full bg-base-100 px-3 py-1.5 text-xs font-medium text-base-700 transition-colors hover:bg-base-200 dark:bg-base-800 dark:text-base-200 dark:hover:bg-base-700"
							on:click={() => {
								selectedRecord = record;
								showUnblockConfirmDialog = true;
							}}
						>
							<ShieldCheck className="size-3.5" />
							{$i18n.t('Restore access')}
						</button>
					</div>
				</div>
			{:else}
				<div class="px-3 py-6 text-center text-sm text-base-400">
					{$i18n.t('No deleted users match your search.')}
				</div>
			{/each}
		</div>
	{:else}
	<div class="scrollbar-hidden relative whitespace-nowrap overflow-x-auto max-w-full">
		<table class="w-full text-sm text-start text-base-500 dark:text-base-400 table-auto max-w-full">
			<thead
				class="text-xs text-base-800 uppercase bg-transparent dark:text-base-200 [&_button]:uppercase"
			>
				<tr class="border-b border-base-200 dark:border-base-800">
					<th class="px-2 py-1.5 text-start font-medium">{$i18n.t('User')}</th>
					<th class="px-2 py-1.5 text-start font-medium">{$i18n.t('Email')}</th>
					<th class="px-2 py-1.5 text-start font-medium">{$i18n.t('Blocked sign-in methods')}</th>
					<th class="px-2 py-1.5 text-start font-medium">{$i18n.t('Deleted')}</th>
					<th class="px-2 py-1.5 text-end font-medium"><span class="sr-only">{$i18n.t('Actions')}</span></th>
				</tr>
			</thead>
			<tbody>
				{#each filteredRecords as record (record.id)}
					<tr class="border-b border-base-100 dark:border-base-850">
						<td class="px-2 py-2">
							<div class="flex items-center gap-2">
								<div
									class="flex size-7 shrink-0 items-center justify-center rounded-full bg-base-100 text-xs font-medium text-base-600 dark:bg-base-800 dark:text-base-300"
								>
									{(record.name ?? record.email ?? '?').charAt(0).toUpperCase()}
								</div>
								<span class="truncate font-medium text-base-800 dark:text-base-100">
									{record.name || '—'}
								</span>
							</div>
						</td>
						<td class="px-2 py-2">
							<span class="block max-w-55 truncate">{record.email}</span>
						</td>
						<td class="px-2 py-2">
							<div class="flex flex-wrap gap-1">
								<span
									class="rounded-full bg-base-100 px-2 py-0.5 text-xs text-base-600 dark:bg-base-800 dark:text-base-300"
								>
									{$i18n.t('Email')}
								</span>
								{#each Object.keys(record.oauth ?? {}) as provider}
									<Tooltip content={record.oauth?.[provider]?.sub ? `${provider}: ${record.oauth[provider].sub}` : provider}>
										<span
											class="rounded-full bg-base-100 px-2 py-0.5 text-xs text-base-600 dark:bg-base-800 dark:text-base-300"
										>
											{provider}
										</span>
									</Tooltip>
								{/each}
							</div>
						</td>
						<td class="px-2 py-2 whitespace-nowrap">
							<span title={dayjs(record.created_at * 1000).format('LLL')}>
								{dayjs(record.created_at * 1000).fromNow()}
							</span>
						</td>
						<td class="px-2 py-2">
							<div class="flex items-center justify-end">
								<button
									type="button"
									class="flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium text-base-600 transition-colors hover:bg-base-100 hover:text-base-900 dark:text-base-300 dark:hover:bg-base-800 dark:hover:text-base-100"
									on:click={() => {
										selectedRecord = record;
										showUnblockConfirmDialog = true;
									}}
								>
									<ShieldCheck className="size-3.5" />
									{$i18n.t('Restore access')}
								</button>
							</div>
						</td>
					</tr>
				{:else}
					<tr>
						<td colspan="5" class="px-2 py-6 text-center text-base-400">
							{$i18n.t('No deleted users match your search.')}
						</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>
	{/if}

	<div class="mt-1.5 text-end text-xs text-base-500">
		ⓘ {$i18n.t('Restoring access removes the block — the identity can register again.')}
	</div>
{/if}
