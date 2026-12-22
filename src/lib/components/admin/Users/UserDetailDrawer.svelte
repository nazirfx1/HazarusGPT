<script lang="ts">
	import { getContext } from 'svelte';
	import dayjs from 'dayjs';
	import relativeTime from 'dayjs/plugin/relativeTime';
	import localizedFormat from 'dayjs/plugin/localizedFormat';
	dayjs.extend(relativeTime);
	dayjs.extend(localizedFormat);

	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import { WEBUI_API_BASE_URL } from '$lib/constants';
	import { getUserInfoById, updateUserRole } from '$lib/apis/users';
	import Drawer from '$lib/components/common/Drawer.svelte';
	import XMark from '$lib/components/icons/XMark.svelte';
	import EditPencil from '$lib/components/icons/EditPencil.svelte';
	import Archive from '$lib/components/icons/Archive.svelte';
	import Trash from '$lib/components/icons/Trash.svelte';
	import UsersIcon from '$lib/components/icons/Users.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';

	const i18n: any = getContext('i18n');

	export let user: any = null;
	export let sessionUser: any = null;
	export let isPrimaryAdmin = false;
	export let groups: { id: string; name: string }[] = [];

	export let onEdit: (user: any) => void = () => {};
	export let onArchive: (user: any) => void = () => {};
	export let onDelete: (user: any) => void = () => {};
	export let onChanged: () => void = () => {};
	export let onClose: () => void = () => {};

	let info: any = null;
	let infoLoading = false;
	let roleBusy = false;

	$: if (user?.id) {
		const targetId = user.id;
		info = null;
		infoLoading = true;
		getUserInfoById(getAccessToken(), targetId)
			.then((res) => {
				if (user?.id === targetId) {
					info = res;
					infoLoading = false;
				}
			})
			.catch(() => {
				if (user?.id === targetId) infoLoading = false;
			});
	}

	const groupNameById = Object.fromEntries(groups.map((g) => [g.id, g.name]));

	let displayGroups: string[] = [];
	let isSelf = false;
	let canDelete = false;
	let canArchive = false;

	$: displayGroups =
		info?.groups?.length > 0
			? info.groups.map((g: any) => g.name ?? groupNameById[g.id]).filter(Boolean)
			: (user?.group_ids ?? []).map((id: string) => groupNameById[id]).filter(Boolean);

	$: isSelf = user?.id === sessionUser?.id;
	$: canDelete = !isSelf && (user?.role !== 'admin' || isPrimaryAdmin);
	$: canArchive = !isSelf;

	const roleClass = (role: string) => {
		if (role === 'admin') {
			return 'text-brand-red-700 bg-brand-red-500/[0.18] dark:text-brand-red-300';
		}
		if (role === 'user') {
			return 'text-emerald-600 bg-emerald-500/[0.18] dark:text-emerald-400';
		}
		return 'text-base-400 bg-base-500/5 dark:text-base-600';
	};

	const changeRole = async (role: string) => {
		if (!user || roleBusy || user.role === role) return;
		roleBusy = true;
		const res = await updateUserRole(getAccessToken(), user.id, role).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		roleBusy = false;
		if (res) {
			toast.success($i18n.t('Role updated'));
			user = { ...user, role };
			onChanged();
		}
	};

	const formatDate = (ts?: number | null) =>
		ts
			? dayjs(ts * 1000)
					.locale($i18n.language)
					.format('LL')
			: '—';
</script>

<Drawer
	show={!!user}
	className="h-dvh md:ms-auto md:w-[26rem]"
	ariaLabel={$i18n.t('User details')}
	onClose={onClose}
>
	{#if user}
		<div class="flex h-full flex-col">
			<!-- Header -->
			<div class="flex items-start gap-3 border-b border-base-100 px-4 pb-4 pt-4 dark:border-base-850">
				<img
					class="size-12 shrink-0 rounded-full object-cover"
					src={`${WEBUI_API_BASE_URL}/users/${user.id}/profile/image`}
					alt=""
					on:error={(e: any) => {
						if (!e.currentTarget.src.endsWith('/favicon.png')) e.currentTarget.src = '/favicon.png';
					}}
				/>
				<div class="min-w-0 flex-1">
					<div class="flex items-center gap-2">
						<h2 class="truncate text-base font-semibold text-base-900 dark:text-base-100">
							{user.name}
						</h2>
						<span
							class="inline-flex items-center rounded-xs px-1.25 py-px text-xs font-normal capitalize {roleClass(
								user.role
							)}"
						>
							{$i18n.t(user.role)}
						</span>
						{#if user.archived_at}
							<span
								class="rounded-full bg-base-500/10 px-1.5 py-px text-[0.625rem] font-medium text-base-500 dark:bg-base-0/10 dark:text-base-400"
								>{$i18n.t('Archived')}</span
							>
							{/if}
					</div>
					<p class="truncate text-xs text-base-500 dark:text-base-400">{user.email}</p>
				</div>
				<button
					type="button"
					class="flex size-7 shrink-0 items-center justify-center rounded-full text-base-400 transition-colors hover:bg-base-100 hover:text-base-700 dark:hover:bg-base-800 dark:hover:text-base-200"
					aria-label={$i18n.t('Close')}
					on:click={onClose}
				>
					<XMark className="size-4" />
				</button>
			</div>

			<div class="flex-1 overflow-y-auto px-4 py-4">
				{#if infoLoading}
					<div class="flex justify-center py-8"><Spinner className="size-5" /></div>
				{:else}
					<!-- Facts -->
					<dl class="grid grid-cols-2 gap-x-4 gap-y-3">
						<div>
							<dt class="text-xs text-base-400 dark:text-base-500">{$i18n.t('Joined')}</dt>
							<dd class="text-sm text-base-800 dark:text-base-200">
								{formatDate(user.created_at)}
							</dd>
						</div>
						<div>
							<dt class="text-xs text-base-400 dark:text-base-500">{$i18n.t('Last active')}</dt>
							<dd class="text-sm text-base-800 dark:text-base-200">
								{user.last_active_at
									? dayjs(user.last_active_at * 1000)
											.locale($i18n.language)
											.fromNow()
									: '—'}
							</dd>
						</div>
						{#if info?.timezone}
							<div>
								<dt class="text-xs text-base-400 dark:text-base-500">{$i18n.t('Timezone')}</dt>
								<dd class="text-sm text-base-800 dark:text-base-200">{info.timezone}</dd>
							</div>
						{/if}
						{#if info?.bio}
							<div class="col-span-2">
								<dt class="text-xs text-base-400 dark:text-base-500">{$i18n.t('Bio')}</dt>
								<dd class="text-sm text-base-800 dark:text-base-200">{info.bio}</dd>
							</div>
						{/if}
					</dl>

					<!-- Groups -->
					{#if displayGroups.length > 0}
						<div class="mt-4">
							<div class="mb-1.5 flex items-center gap-1.5 text-xs text-base-400 dark:text-base-500">
								<UsersIcon className="size-3.5" />
								{$i18n.t('Groups')}
							</div>
							<div class="flex flex-wrap gap-1">
								{#each displayGroups as name (name)}
									<span
										class="rounded-full bg-base-500/10 px-2 py-0.5 text-xs text-base-600 dark:bg-base-0/10 dark:text-base-300"
										>{name}</span
									>
								{/each}
							</div>
						</div>
					{/if}

					<!-- Role -->
					<div class="mt-5">
						<div class="mb-1.5 text-xs text-base-400 dark:text-base-500">
							{$i18n.t('Role')}
						</div>
						<div class="flex gap-1.5">
							{#each ['user', 'admin', 'pending'] as role (role)}
								<button
									type="button"
									class="rounded-lg border px-2.5 py-1 text-xs font-medium capitalize transition {user.role ===
									role
										? 'border-base-400 bg-base-100 text-base-900 dark:border-base-600 dark:bg-base-800 dark:text-base-100'
										: 'border-base-100 text-base-500 hover:border-base-200 hover:text-base-800 dark:border-base-850 dark:hover:border-base-700 dark:hover:text-base-200'} {isSelf
										? 'cursor-not-allowed opacity-50'
										: ''}"
									disabled={isSelf || roleBusy}
									on:click={() => changeRole(role)}
								>
									{$i18n.t(role)}
								</button>
							{/each}
						</div>
						{#if isSelf}
							<p class="mt-1 text-[0.6875rem] text-base-400 dark:text-base-500">
								{$i18n.t("You can't change your own role here.")}
							</p>
						{/if}
					</div>
				{/if}
			</div>

			<!-- Actions -->
			<div class="border-t border-base-100 px-2 py-2 dark:border-base-850">
				<button
					type="button"
					class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-start text-sm text-base-700 transition-colors hover:bg-base-100 dark:text-base-200 dark:hover:bg-base-850"
					on:click={() => onEdit(user)}
				>
					<EditPencil className="size-4 text-base-400" />
					{$i18n.t('Edit User')}
				</button>
				{#if canArchive}
					<button
						type="button"
						class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-start text-sm text-base-700 transition-colors hover:bg-base-100 dark:text-base-200 dark:hover:bg-base-850"
						on:click={() => onArchive(user)}
					>
						<Archive className="size-4 text-base-400" />
						{user.archived_at ? $i18n.t('Unarchive User') : $i18n.t('Archive User')}
					</button>
				{/if}
				{#if canDelete}
					<button
						type="button"
						class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-start text-sm text-red-600 transition-colors hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-950/30"
						on:click={() => onDelete(user)}
					>
						<Trash className="size-4" />
						{$i18n.t('Delete User')}
					</button>
				{/if}
			</div>
		</div>
	{/if}
</Drawer>
