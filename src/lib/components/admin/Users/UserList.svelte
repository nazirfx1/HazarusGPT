<script lang="ts">
	import { getAccessToken } from '$lib/stores/session';
	import { withListFocus } from '$lib/utils/listFocus';
	import { WEBUI_API_BASE_URL } from '$lib/constants';
	import { adminUserCount, config, settings, user, mobile } from '$lib/stores';
	import { getContext, onDestroy, onMount } from 'svelte';

	import dayjs from 'dayjs';
	import relativeTime from 'dayjs/plugin/relativeTime';
	import localizedFormat from 'dayjs/plugin/localizedFormat';
	dayjs.extend(relativeTime);
	dayjs.extend(localizedFormat);

	import { toast } from 'svelte-sonner';

	import { getBackendConfig } from '$lib/apis';
	import {
		getUsers,
		deleteUserById,
		archiveUserById,
		getUserStats,
		bulkUserAction,
		type UserDirectoryStats
	} from '$lib/apis/users';
	import { getGroups } from '$lib/apis/groups';

	import Pagination from '$lib/components/common/Pagination.svelte';
	import SponsorNotice from './SponsorNotice.svelte';
	import EditPencil from '$lib/components/icons/EditPencil.svelte';
	import Trash from '$lib/components/icons/Trash.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import Dropdown from '$lib/components/common/Dropdown.svelte';
	import DropdownMenu from '$lib/components/common/DropdownMenu.svelte';
	import EllipsisHorizontal from '$lib/components/icons/EllipsisHorizontal.svelte';
	import Archive from '$lib/components/icons/Archive.svelte';

	import EditUserModal from '$lib/components/admin/Users/UserList/EditUserModal.svelte';
	import AddUserModal from '$lib/components/admin/Users/UserList/AddUserModal.svelte';
	import DeletedUsersList from '$lib/components/admin/Users/DeletedUsersList.svelte';
	import UserStats from '$lib/components/admin/Users/UserStats.svelte';
	import UserFilterBar from '$lib/components/admin/Users/UserFilterBar.svelte';
	import UserDetailDrawer from '$lib/components/admin/Users/UserDetailDrawer.svelte';
	import BulkActionBar from '$lib/components/admin/Users/BulkActionBar.svelte';

	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';

	import UsersIcon from '$lib/components/icons/Users.svelte';
	import ChevronUp from '$lib/components/icons/ChevronUp.svelte';
	import ChevronDown from '$lib/components/icons/ChevronDown.svelte';
	import Banner from '$lib/components/common/Banner.svelte';
	import ProfilePreview from '$lib/components/channel/Messages/Message/ProfilePreview.svelte';

	let searchInput: HTMLInputElement;
	let listElement: HTMLElement;
	const i18n: any = getContext('i18n');

	let page = 1;

	let users = null;
	let total = null;
	let stats: UserDirectoryStats | null = null;

	let query = '';
	let searchDebounceTimer: ReturnType<typeof setTimeout>;
	let searchController: AbortController;
	let orderBy = 'created_at'; // default sort key
	let direction = 'asc'; // default sort order

	let roleFilter = '';
	let groupFilter = '';
	let show = 'active';
	let view: 'users' | 'deleted' = 'users';
	let groups: { id: string; name: string }[] = [];

	let selectedUser = null;

	let showDeleteConfirmDialog = false;
	let showAddUserModal = false;

	let showEditUserModal = false;

	const getStats = async () => {
		const res = await getUserStats(getAccessToken()).catch(() => null);
		if (res) stats = res;
	};

	const refreshConfig = async () => {
		const res = await getBackendConfig(getAccessToken()).catch(() => null);
		if (res) config.set(res);
	};

	const deleteUserHandler = async (id) => {
		const res = await deleteUserById(getAccessToken(), id).catch((error) => {
			toast.error(`${error}`);
			return null;
		});

		// if the user is deleted and the current page has only one user, go back to the previous page
		if (users.length === 1 && page > 1) {
			page -= 1;
		}

		if (res) {
			await Promise.all([getUserList(), refreshConfig(), getStats()]);
		}
	};

	const archiveUserHandler = async (id, archive) => {
		const res = await archiveUserById(getAccessToken(), id, archive).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		if (res) {
			toast.success(archive ? $i18n.t('User archived') : $i18n.t('User unarchived'));
			if (users.length === 1 && page > 1) {
				page -= 1;
			}
			await Promise.all([getUserList(), refreshConfig(), getStats()]);
		}
	};

	const sortState = (key, orderBy, direction) =>
		orderBy === key ? (direction === 'asc' ? 'ascending' : 'descending') : 'none';

	const setSortKey = (key) => {
		selectedIds = [];
		if (orderBy === key) {
			direction = direction === 'asc' ? 'desc' : 'asc';
		} else {
			orderBy = key;
			direction = key === 'created_at' || key === 'last_active_at' ? 'desc' : 'asc';
		}
		page = 1;
	};

	$: roleClass = (role) => {
		// Role pill: brand-red label over a red wash for admins (lighter in dark mode).
		// Users get the same treatment in green; pending stays quiet.
		if (role === 'admin') {
			return ($settings?.highContrastMode ?? false)
				? 'text-brand-red-800 bg-brand-red-600/[0.22] dark:text-brand-red-200'
				: 'text-brand-red-700 bg-brand-red-500/[0.18] dark:text-brand-red-300';
		}
		if (role === 'user') {
			return ($settings?.highContrastMode ?? false)
				? 'text-emerald-800 bg-emerald-500/[0.18] dark:text-emerald-400'
				: 'text-emerald-600 bg-emerald-500/[0.18] dark:text-emerald-400';
		}
		return 'text-base-400 bg-base-500/5 dark:text-base-600';
	};

	const getUserList = async () => {
		searchController?.abort();
		searchController = new AbortController();
		const { signal } = searchController;
		try {
			const res = await getUsers(
				getAccessToken(),
				query,
				orderBy,
				direction,
				roleFilter,
				groupFilter,
				page,
				signal,
				show === 'all' ? null : show === 'archived'
			).catch((error) => {
				toast.error(`${error}`);
				return null;
			});

			if (res && !signal.aborted) {
				users = res.users;
				total = res.total;
				selectedIds = selectedIds.filter((id) => (res.users as any[]).some((u: any) => u.id === id));
				if (show === 'active') adminUserCount.set(total);
			}
		} catch (err) {
			console.error(err);
		}
	};

	const handleSearchInput = () => {
		searchController?.abort();
		clearTimeout(searchDebounceTimer);
		searchDebounceTimer = setTimeout(() => {
			selectedIds = [];
			if (page !== 1) {
				page = 1;
			} else {
				getUserList();
			}
		}, 300);
	};

	// Filters restart from the first page; changing the page fetches on its own.
	const applyFilters = () => {
		selectedIds = [];
		if (page !== 1) {
			page = 1;
		} else {
			getUserList();
		}
	};

	// The rows' each binds `user`, so the signed-in user's id is read out here.
	$: sessionUserId = $user?.id;
	$: sessionUserIsPrimaryAdmin = $user?.is_primary_admin ?? false;

	let selectedIds: string[] = [];
	let drawerUser: any = null;
	let bulkBusy = false;
	let showBulkDeleteConfirm = false;

	$: allPageSelected =
		(users ?? []).length > 0 && (users as any[]).every((u: any) => selectedIds.includes(u.id));
	$: somePageSelected = (users as any[] | null)?.some((u: any) => selectedIds.includes(u.id)) ?? false;
	$: groupNameById = Object.fromEntries(groups.map((g) => [g.id, g.name]));

	const toggleUserSelected = (id: string) => {
		selectedIds = selectedIds.includes(id)
			? selectedIds.filter((x) => x !== id)
			: [...selectedIds, id];
	};

	const toggleSelectAll = () => {
		if (!users?.length) return;
		const ids = (users as any[]).map((u: any) => u.id);
		selectedIds = allPageSelected
			? selectedIds.filter((id) => !ids.includes(id))
			: [...new Set([...selectedIds, ...ids])];
	};

	const groupLabels = (u: any) =>
		(u.group_ids ?? []).map((id) => groupNameById[id]).filter(Boolean) as string[];

	const bulkAction = async (action: 'archive' | 'restore' | 'delete' | 'set_role', role?: string) => {
		if (!selectedIds.length || bulkBusy) return;
		bulkBusy = true;
		const res = await bulkUserAction(getAccessToken(), {
			action,
			user_ids: selectedIds,
			...(role ? { role } : {})
		}).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		bulkBusy = false;
		if (!res) return;

		const failed = res.results.filter((r) => !r.ok);
		const succeeded = res.results.length - failed.length;
		if (succeeded > 0) {
			toast.success(
				action === 'delete'
					? $i18n.t('{{count}} users deleted', { count: succeeded })
					: action === 'set_role'
						? $i18n.t('Role updated for {{count}} users', { count: succeeded })
						: $i18n.t('{{count}} users updated', { count: succeeded })
			);
		}
		if (failed.length > 0) {
			toast.error($i18n.t('{{count}} users could not be updated', { count: failed.length }));
		}
		selectedIds = [];
		showBulkDeleteConfirm = false;
		await Promise.all([getUserList(), getStats()]);
	};

	const presenceClass = (lastActiveAt?: number | null) => {
		if (!lastActiveAt) return 'bg-base-300 dark:bg-base-700';
		const diff = Date.now() / 1000 - lastActiveAt;
		if (diff < 300) return 'bg-green-500';
		if (diff < 86400) return 'bg-amber-400';
		return 'bg-base-300 dark:bg-base-700';
	};

	$: if (page !== null && orderBy !== null && direction !== null) {
		getUserList();
	}

	onMount(async () => {
		refreshConfig();
		getStats();
		groups = (await getGroups(getAccessToken()).catch(() => null)) ?? [];
	});

	onDestroy(() => {
		searchController?.abort();
		clearTimeout(searchDebounceTimer);
	});
</script>

<ConfirmDialog
	bind:show={showDeleteConfirmDialog}
	on:confirm={() => withListFocus(listElement, selectedUser.id, deleteUserHandler, searchInput)}
/>

<ConfirmDialog
	bind:show={showBulkDeleteConfirm}
	title={$i18n.t('Delete users')}
	message={$i18n.t('Delete {{count}} users? This cannot be undone.', { count: selectedIds.length })}
	confirmLabel={$i18n.t('Delete')}
	on:confirm={() => bulkAction('delete')}
/>

<AddUserModal
	bind:show={showAddUserModal}
	on:save={async () => {
		getUserList();
		refreshConfig();
	}}
/>

<EditUserModal
	bind:show={showEditUserModal}
	{selectedUser}
	sessionUser={$user}
	on:save={async () => {
		getUserList();
		getStats();
	}}
/>

<UserDetailDrawer
	user={drawerUser}
	sessionUser={$user}
	isPrimaryAdmin={sessionUserIsPrimaryAdmin}
	{groups}
	onEdit={(u) => {
		drawerUser = null;
		selectedUser = u;
		showEditUserModal = true;
	}}
	onArchive={(u) => {
		drawerUser = null;
		archiveUserHandler(u.id, !u.archived_at);
	}}
	onDelete={(u) => {
		drawerUser = null;
		selectedUser = u;
		showDeleteConfirmDialog = true;
	}}
	onChanged={() => {
		getUserList();
		getStats();
	}}
	onClose={() => (drawerUser = null)}
/>

<UserStats
	{stats}
	onSelect={({ role }) => {
		roleFilter = role ?? '';
		applyFilters();
	}}
/>

<div class="mb-2 flex items-center gap-1 rounded-full bg-base-50 p-0.5 dark:bg-base-850 w-fit">
	{#each [{ id: 'users', label: $i18n.t('Users') }, { id: 'deleted', label: $i18n.t('Deleted') }] as tab (tab.id)}
		<button
			type="button"
			class="rounded-full px-3 py-1 text-xs font-medium transition-colors {view === tab.id
				? 'bg-white text-base-900 shadow-sm dark:bg-base-800 dark:text-base-100'
				: 'text-base-500 hover:text-base-800 dark:text-base-400 dark:hover:text-base-200'}"
			aria-pressed={view === tab.id}
			on:click={() => {
				selectedIds = [];
				view = tab.id as 'users' | 'deleted';
			}}
		>
			{tab.label}
		</button>
	{/each}
</div>

{#if ($config?.license_metadata?.seats ?? null) !== null && ($config?.user_count ?? 0) > $config?.license_metadata?.seats}
	<div class=" mt-1 mb-2 text-xs text-red-500">
		<Banner
			className="mx-0"
			banner={{
				type: 'error',
				title: $i18n.t('License Error'),
				content: $i18n.t(
					'Exceeded the number of seats in your license. Please contact support to increase the number of seats.'
				)
			}}
		/>
	</div>
{/if}

{#if view === 'deleted'}
	<DeletedUsersList />
{:else if users === null || total === null}
	<div class="space-y-1 py-4" aria-busy="true">
		{#each Array(6) as _}
			<div class="flex items-center gap-3 rounded-xl px-3 py-3">
				<div class="size-8 animate-pulse rounded-full bg-base-200 dark:bg-base-300/40"></div>
				<div class="flex-1 space-y-2">
					<div class="h-3 w-1/3 animate-pulse rounded bg-base-200 dark:bg-base-300/40"></div>
					<div class="h-2.5 w-1/4 animate-pulse rounded bg-base-200 dark:bg-base-300/40"></div>
				</div>
				<div class="h-5 w-16 animate-pulse rounded-full bg-base-200 dark:bg-base-300/40"></div>
			</div>
		{/each}
	</div>
{:else}
	<UserFilterBar
		bind:query
		bind:searchInput
		{show}
		{roleFilter}
		{groupFilter}
		{groups}
		{orderBy}
		{direction}
		{total}
		onSearchInput={handleSearchInput}
		onFiltersChange={(patch) => {
			if (patch.show !== undefined) show = patch.show;
			if (patch.roleFilter !== undefined) roleFilter = patch.roleFilter;
			if (patch.groupFilter !== undefined) groupFilter = patch.groupFilter;
			if (patch.orderBy !== undefined) orderBy = patch.orderBy;
			if (patch.direction !== undefined) direction = patch.direction;
			applyFilters();
		}}
		onAddUser={() => (showAddUserModal = !showAddUserModal)}
	/>

	{#if users.length === 0}
		<div class="flex flex-col items-center gap-2 py-16 text-center">
			<UsersIcon className="size-10 text-base-300 dark:text-base-500" />
			<p class="text-sm font-medium text-base-700 dark:text-base-300">
				{show === 'archived'
					? $i18n.t('No archived users')
					: roleFilter === 'pending'
						? $i18n.t('No pending users')
						: query
							? $i18n.t('No users match your search')
							: $i18n.t('No users yet')}
			</p>
			{#if !query && show !== 'archived' && roleFilter === 'all'}
				<button
					class="mt-1 rounded-lg bg-accent px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-accent-strong"
					on:click={() => (showAddUserModal = !showAddUserModal)}
				>
					{$i18n.t('Add User')}
				</button>
			{/if}
		</div>
	{:else}
		{#if $mobile}
			<div class="flex flex-col gap-2.5 px-1 pb-4 pt-1" id="user-list-mobile">
				{#each users as user (user.id)}
					<div
						class="flex items-center gap-3 rounded-2xl border border-base-200 bg-base-0 p-3.5 transition active:bg-base-100 dark:border-base-800 dark:bg-base-900 {selectedIds.includes(
							user.id
						)
							? 'border-accent/40'
							: ''}"
						role="button"
						tabindex="0"
						aria-selected={selectedIds.includes(user.id)}
						on:click={() => (drawerUser = user)}
						on:keydown={(e) => e.key === 'Enter' && (drawerUser = user)}
					>
						<input
							type="checkbox"
							class="size-4 shrink-0 cursor-pointer accent-base-900 dark:accent-base-100"
							checked={selectedIds.includes(user.id)}
							aria-label={$i18n.t('Select {{name}}', { name: user.name })}
							on:change={() => toggleUserSelected(user.id)}
							on:click|stopPropagation
						/>
						<img
							class="size-10 shrink-0 rounded-full object-cover"
							src={`${WEBUI_API_BASE_URL}/users/${user.id}/profile/image`}
							alt=""
							loading="lazy"
							decoding="async"
							on:error={(e) => {
								if (!e.currentTarget.src.endsWith('/favicon.png'))
									e.currentTarget.src = '/favicon.png';
							}}
						/>
						<div class="min-w-0 flex-1">
							<div class="flex items-center gap-1.5">
								<span class="truncate text-sm font-medium text-base-900 dark:text-base-100"
									>{user.name}</span
								>
								{#if user.archived_at}
									<span
										class="shrink-0 rounded-full bg-base-500/10 px-1.5 py-px text-[0.625rem] font-medium text-base-500 dark:bg-base-0/10 dark:text-base-400"
										>{$i18n.t('Archived')}</span
									>
								{/if}
							</div>
							<div class="truncate text-xs text-base-500 dark:text-base-400">{user.email}</div>
							<div class="mt-1 flex items-center gap-2 text-[0.6875rem] text-base-400 dark:text-base-500">
								<span
									class="inline-block size-1.5 shrink-0 rounded-full {presenceClass(user.last_active_at)}"
								></span>
								<span class="truncate"
									>{groupLabels(user).length > 0
										? groupLabels(user)[0] +
											(groupLabels(user).length > 1 ? ` +${groupLabels(user).length - 1}` : '')
										: $i18n.t('No groups')}</span
								>
								{#if $config?.features?.enable_teams}
									<span>·</span>
									<span>{user.team_ids?.length ?? 0} {$i18n.t('Teams')}</span>
								{/if}
							</div>
						</div>
						<button
							class="-ms-1.25 inline-flex shrink-0 items-center self-start rounded-xs px-1.25 py-1 text-xs font-normal capitalize transition {roleClass(
								user.role
							)}"
							on:click|stopPropagation={() => {
								selectedUser = user;
								showEditUserModal = !showEditUserModal;
							}}
						>
							<span class="sr-only">{$i18n.t('Change User Role')}</span>
							{$i18n.t(user.role)}
						</button>
					</div>
				{/each}
			</div>
		{:else}
		<div class="scrollbar-hidden relative whitespace-nowrap overflow-x-auto max-w-full">
		<table class="w-full text-sm text-start text-base-500 dark:text-base-400 table-auto max-w-full">
			<!-- Buttons reset text-transform, so the sortable headers get uppercase too. -->
			<thead
				class="text-xs text-base-800 uppercase bg-transparent dark:text-base-200 [&_button]:uppercase"
			>
				<tr class=" border-b-[1.5px] border-base-50 dark:border-base-850/30">
					<th scope="col" class="w-9 px-2 py-1.5">
						<input
							type="checkbox"
							class="size-3.5 cursor-pointer accent-base-900 dark:accent-base-100"
							checked={allPageSelected}
							aria-label={$i18n.t('Select all users on this page')}
							on:change={toggleSelectAll}
							on:click|stopPropagation
						/>
					</th>
					<th
						scope="col"
						class="font-normal select-none"
						aria-sort={sortState('name', orderBy, direction)}
					>
						<button
							type="button"
							class="flex w-full gap-1.5 items-center px-2.5 py-1.5"
							on:click={() => setSortKey('name')}
						>
							{$i18n.t('Name')}

							{#if orderBy === 'name'}
								<span class="font-normal"
									>{#if direction === 'asc'}
										<ChevronUp className="size-2" />
									{:else}
										<ChevronDown className="size-2" />
									{/if}
								</span>
							{:else}
								<span class="invisible">
									<ChevronUp className="size-2" />
								</span>
							{/if}
						</button>
					</th>
					<th
						scope="col"
						class="font-normal select-none"
						aria-sort={sortState('role', orderBy, direction)}
					>
						<button
							type="button"
							class="flex w-full gap-1.5 items-center px-2.5 py-1.5"
							on:click={() => setSortKey('role')}
						>
							{$i18n.t('Role')}

							{#if orderBy === 'role'}
								<span class="font-normal"
									>{#if direction === 'asc'}
										<ChevronUp className="size-2" />
									{:else}
										<ChevronDown className="size-2" />
									{/if}
								</span>
							{:else}
								<span class="invisible">
									<ChevronUp className="size-2" />
								</span>
							{/if}
						</button>
					</th>
					<!-- Not sortable: counted per page from each user's memberships. -->
					<th scope="col" class="px-2.5 py-1.5 font-normal text-start select-none"
						>{$i18n.t('Groups')}</th
					>
					{#if $config?.features?.enable_teams}
						<th scope="col" class="px-2.5 py-1.5 font-normal text-start select-none"
							>{$i18n.t('Teams')}</th
						>
					{/if}

					<th
						scope="col"
						class="font-normal select-none"
						aria-sort={sortState('last_active_at', orderBy, direction)}
					>
						<button
							type="button"
							class="flex w-full gap-1.5 items-center px-2.5 py-1.5"
							on:click={() => setSortKey('last_active_at')}
						>
							{$i18n.t('Last Active')}
							<!-- {$i18n.t('Last Modified')} -->

							{#if orderBy === 'last_active_at'}
								<span class="font-normal"
									>{#if direction === 'asc'}
										<ChevronUp className="size-2" />
									{:else}
										<ChevronDown className="size-2" />
									{/if}
								</span>
							{:else}
								<span class="invisible">
									<ChevronUp className="size-2" />
								</span>
							{/if}
						</button>
					</th>
					<th
						scope="col"
						class="font-normal select-none"
						aria-sort={sortState('created_at', orderBy, direction)}
					>
						<button
							type="button"
							class="flex w-full gap-1.5 items-center px-2.5 py-1.5"
							on:click={() => setSortKey('created_at')}
						>
							{$i18n.t('Created at')}
							{#if orderBy === 'created_at'}
								<span class="font-normal"
									>{#if direction === 'asc'}
										<ChevronUp className="size-2" />
									{:else}
										<ChevronDown className="size-2" />
									{/if}
								</span>
							{:else}
								<span class="invisible">
									<ChevronUp className="size-2" />
								</span>
							{/if}
						</button>
					</th>

					<th scope="col" class="px-2.5 py-1.5 font-normal text-end"
						><span class="sr-only">{$i18n.t('Actions')}</span></th
					>
				</tr>
			</thead>
			<tbody bind:this={listElement} class="">
				{#each users as user (user.id)}
					<tr
						class="dark:border-base-850 text-xs cursor-pointer transition-colors hover:bg-base-50 dark:hover:bg-base-850/40 {selectedIds.includes(
							user.id
						)
							? 'bg-base-50 dark:bg-base-850/60'
							: ''}"
						aria-selected={selectedIds.includes(user.id)}
						on:click={() => (drawerUser = user)}
					>
						<td class="px-3 py-1.5 w-9" on:click|stopPropagation>
							<input
								type="checkbox"
								class="size-3.5 cursor-pointer accent-base-900 dark:accent-base-100"
								checked={selectedIds.includes(user.id)}
								aria-label={$i18n.t('Select {{name}}', { name: user.name })}
								on:change={() => toggleUserSelected(user.id)}
							/>
						</td>
						<td class="px-3 py-1.5 font-normal text-base-900 dark:text-base-0 max-w-48">
							<div class="flex items-center gap-2">
								<span class="flex shrink-0" on:click|stopPropagation>
								<ProfilePreview {user} side="right" align="center" sideOffset={6}>
									<img
										class="rounded-full size-5.5 object-cover flex-shrink-0"
										src={`${WEBUI_API_BASE_URL}/users/${user.id}/profile/image`}
										alt="user"
										on:error={(e) => {
											// LICENSE covers this Hazarus fallback logo.
											// Do not alter, remove, obscure, or replace it except as LICENSE permits:
											// https://docs.openwebui.com/license.
											if (!e.currentTarget.src.endsWith('/favicon.png'))
												e.currentTarget.src = '/favicon.png';
										}}
									/>
								</ProfilePreview>
								</span>

								<div class="min-w-0">
									<div class="flex items-center gap-1.5">
										<span class="font-normal truncate">{user.name}</span>
										{#if user.archived_at}
											<span
												class="shrink-0 rounded-full bg-base-500/10 px-1.5 py-px text-[0.625rem] font-medium text-base-500 dark:bg-base-0/10 dark:text-base-400"
												>{$i18n.t('Archived')}</span
											>
										{/if}
									</div>
									<div class="truncate text-[0.6875rem] text-base-400 dark:text-base-500">
										{user.email}
									</div>
								</div>
							</div>
						</td>
						<td class="px-3 py-1.5 min-w-[5rem] w-20" on:click|stopPropagation>
							<button
								class="-ms-1.25 inline-flex items-center rounded-xs px-1.25 py-px text-xs font-normal leading-4 capitalize transition {roleClass(
									user.role
								)}"
								on:click={() => {
									selectedUser = user;
									showEditUserModal = !showEditUserModal;
								}}
							>
								<span class="sr-only">{$i18n.t('Change User Role')}</span>
								{$i18n.t(user.role)}
							</button>
						</td>
						<td class="px-3 py-1.5 max-w-40">
							{#if groupLabels(user).length > 0}
								<span class="truncate">{groupLabels(user)[0]}</span>
								{#if groupLabels(user).length > 1}
									<span class="text-base-400 dark:text-base-500"
										>+{groupLabels(user).length - 1}</span
									>
								{/if}
							{:else}
								<span class="text-base-300 dark:text-base-700">—</span>
							{/if}
						</td>
						{#if $config?.features?.enable_teams}
							<td class="px-3 py-1.5 tabular-nums">{user.team_ids?.length ?? 0}</td>
						{/if}

						<td class=" px-3 py-1.5">
							<div class="flex items-center gap-1.5">
								<span class="inline-block size-1.5 rounded-full {presenceClass(user.last_active_at)}"
								></span>
								<Tooltip
									content={user.last_active_at
										? new Date(user.last_active_at * 1000).toLocaleString($i18n.language, {
												dateStyle: 'medium',
												timeStyle: 'long'
											})
										: $i18n.t('Never')}
								>
									{user.last_active_at
										? dayjs(user.last_active_at * 1000)
												.locale($i18n.language)
												.fromNow()
										: '—'}
								</Tooltip>
							</div>
						</td>

						<td class=" px-3 py-1.5">
							{dayjs(user.created_at * 1000)
								.locale($i18n.language)
								.format('LL')}
						</td>

						<td class="px-3 py-1.5 text-end" on:click|stopPropagation>
							<div class="flex justify-end w-full">
								<Dropdown closeOnSelect align="end">
									<button
										class="flex rounded-lg p-1 text-base-400 transition-colors hover:text-base-700 dark:text-base-600 dark:hover:text-base-300"
										type="button"
										data-focus-row={user.id}
										aria-label={$i18n.t('More')}
										title={$i18n.t('More')}
									>
										<EllipsisHorizontal className="size-3.5" />
									</button>

									<div slot="content">
										<DropdownMenu className="min-w-[10.625rem] shadow-sm">
											<button
												class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-xl bg-transparent px-2 text-[0.8125rem] hover:text-base-900 dark:hover:text-base-100"
												type="button"
												on:click={() => {
													selectedUser = user;
													showEditUserModal = true;
												}}
											>
												<EditPencil className="size-3.5" />
												{$i18n.t('Edit User')}
											</button>

											{#if user.id !== sessionUserId}
												<button
													class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-xl bg-transparent px-2 text-[0.8125rem] hover:text-base-900 dark:hover:text-base-100"
													type="button"
													on:click={() => archiveUserHandler(user.id, !user.archived_at)}
												>
													<Archive className="size-3.5" />
													{user.archived_at ? $i18n.t('Unarchive User') : $i18n.t('Archive User')}
												</button>
											{/if}

											{#if user.id !== sessionUserId && (user.role !== 'admin' || sessionUserIsPrimaryAdmin)}
												<button
													class="flex h-[1.6875rem] w-full cursor-pointer select-none items-center gap-2 rounded-xl bg-transparent px-2 text-[0.8125rem] hover:text-base-900 dark:hover:text-base-100"
													type="button"
													on:click={() => {
														selectedUser = user;
														showDeleteConfirmDialog = true;
													}}
												>
													<Trash className="size-3.5" />
													{$i18n.t('Delete User')}
												</button>
											{/if}
										</DropdownMenu>
									</div>
								</Dropdown>
							</div>
						</td>
					</tr>
				{/each}
			</tbody>
		</table>
	</div>
	{/if}
	{/if}

	<div class=" text-base-500 text-xs mt-1.5 text-end">
		ⓘ {$i18n.t("Click on the user role button to change a user's role.")}
	</div>

	{#if total > 30}
		<Pagination bind:page count={total} perPage={30} />
	{/if}
{/if}

<BulkActionBar
	count={selectedIds.length}
	{bulkBusy}
	archivedView={show === 'archived'}
	onArchive={() => bulkAction(show === 'archived' ? 'restore' : 'archive')}
	onDelete={() => (showBulkDeleteConfirm = true)}
	onSetRole={(role) => bulkAction('set_role', role)}
	onClear={() => (selectedIds = [])}
/>

<SponsorNotice />
