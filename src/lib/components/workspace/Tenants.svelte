<script lang="ts">
	import { getContext, onMount } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType } from 'i18next';
	import { toast } from 'svelte-sonner';

	import { getAccessToken } from '$lib/stores/session';
	import { user } from '$lib/stores';
	import {
		addTenantMember,
		createTenant,
		deleteTenant,
		getMyTenants,
		getTenant,
		removeTenantMember,
		updateTenant,
		type Tenant,
		type TenantMember
	} from '$lib/apis/tenants';
	import { getUserInfoById, searchUsers } from '$lib/apis/users';
	import ConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';
	import Modal from '$lib/components/common/Modal.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import PageTitle from '$lib/components/common/PageTitle.svelte';

	const i18n = getContext<Writable<i18nType>>('i18n');

	let tenants: Tenant[] = [];
	let loading = true;
	let query = '';

	let showCreate = false;
	let createName = '';
	let createDescription = '';
	let creating = false;

	let detail: Tenant | null = null;
	let members: TenantMember[] = [];
	let myRole: string | null = null;
	let detailLoading = false;
	let memberQuery = '';
	let memberResults: { id: string; name: string; email: string }[] = [];
	let memberRole: 'admin' | 'member' = 'member';
	let searchTimer: ReturnType<typeof setTimeout> | null = null;

	let editTarget: Tenant | null = null;
	let editName = '';
	let editDescription = '';
	let saving = false;

	let deleteTarget: Tenant | null = null;

	const canManage = () => $user?.role === 'admin' || myRole === 'owner' || myRole === 'admin';

	const filtered = () => {
		const q = query.trim().toLowerCase();
		if (!q) return tenants;
		return tenants.filter(
			(t) => t.name.toLowerCase().includes(q) || (t.description ?? '').toLowerCase().includes(q)
		);
	};

	async function load() {
		loading = true;
		try {
			tenants = await getMyTenants(getAccessToken());
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to load organizations.'));
		} finally {
			loading = false;
		}
	}

	async function openDetail(tenant: Tenant) {
		detail = tenant;
		detailLoading = true;
		members = [];
		try {
			const res = await getTenant(getAccessToken(), tenant.id);
			members = res.members;
			myRole = res.my_role;
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to load organization.'));
			detail = null;
		} finally {
			detailLoading = false;
		}
	}

	let memberNames: Record<string, string> = {};

	async function refreshDetail() {
		if (!detail) return;
		const res = await getTenant(getAccessToken(), detail.id);
		members = res.members;
		myRole = res.my_role;
		// Resolve display names for member ids (best-effort).
		const missing = members.map((m) => m.user_id).filter((id) => !(id in memberNames));
		await Promise.all(
			missing.map(async (id) => {
				try {
					const info = await getUserInfoById(getAccessToken(), id);
					memberNames = { ...memberNames, [id]: info?.name ?? info?.email ?? id };
				} catch {
					memberNames = { ...memberNames, [id]: id };
				}
			})
		);
	}

	async function create() {
		if (!createName.trim()) {
			toast.error($i18n.t('Name is required.'));
			return;
		}
		creating = true;
		try {
			await createTenant(getAccessToken(), {
				name: createName.trim(),
				description: createDescription.trim() || null
			});
			toast.success($i18n.t('Organization created.'));
			showCreate = false;
			createName = '';
			createDescription = '';
			await load();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to create organization.'));
		} finally {
			creating = false;
		}
	}

	function openEdit(tenant: Tenant) {
		editTarget = tenant;
		editName = tenant.name;
		editDescription = tenant.description ?? '';
	}

	async function saveEdit() {
		if (!editTarget || !editName.trim()) return;
		saving = true;
		try {
			await updateTenant(getAccessToken(), editTarget.id, {
				name: editName.trim(),
				description: editDescription.trim() || null
			});
			toast.success($i18n.t('Organization updated.'));
			editTarget = null;
			await load();
			await refreshDetail();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to update organization.'));
		} finally {
			saving = false;
		}
	}

	async function remove() {
		if (!deleteTarget) return;
		const deletedId = deleteTarget.id;
		try {
			await deleteTenant(getAccessToken(), deletedId);
			toast.success($i18n.t('Organization deleted.'));
			deleteTarget = null;
			if (detail?.id === deletedId) detail = null;
			await load();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to delete organization.'));
		}
	}

	function onMemberQueryInput() {
		if (searchTimer) clearTimeout(searchTimer);
		const q = memberQuery.trim();
		if (!q) {
			memberResults = [];
			return;
		}
		searchTimer = setTimeout(async () => {
			try {
				const res = await searchUsers(getAccessToken(), q);
				const users = res?.users ?? res ?? [];
				memberResults = (Array.isArray(users) ? users : [])
					.filter((u) => !members.some((m) => m.user_id === u.id))
					.slice(0, 8)
					.map((u) => ({ id: u.id, name: u.name ?? u.email ?? u.id, email: u.email ?? '' }));
			} catch {
				memberResults = [];
			}
		}, 250);
	}

	async function addMember(userId: string) {
		if (!detail) return;
		try {
			await addTenantMember(getAccessToken(), detail.id, userId, memberRole);
			toast.success($i18n.t('Member added.'));
			memberQuery = '';
			memberResults = [];
			await refreshDetail();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to add member.'));
		}
	}

	async function removeMember(member: TenantMember) {
		if (!detail) return;
		try {
			await removeTenantMember(getAccessToken(), detail.id, member.user_id);
			await refreshDetail();
		} catch (e) {
			toast.error(typeof e === 'string' ? e : $i18n.t('Failed to remove member.'));
		}
	}

	const memberName = (m: TenantMember) => memberNames[m.user_id] ?? m.user_id;

	onMount(load);
</script>

<PageTitle title={$i18n.t('Organizations')} />

<div class="flex h-full min-h-0 w-full flex-col">
	<div class="flex items-center gap-2 px-4 pt-4 md:px-6">
		<h1 class="text-lg font-semibold text-base-900 dark:text-base-100">
			{$i18n.t('Organizations')}
		</h1>
		<span class="text-sm text-base-500">{tenants.length}</span>
		<div class="ms-auto flex items-center gap-2">
			<input
				bind:value={query}
				type="search"
				placeholder={$i18n.t('Search organizations')}
				class="w-48 rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm text-base-900 focus:border-brand-red focus:outline-none dark:border-base-700 dark:bg-base-900 dark:text-base-100 md:w-64"
			/>
			<button
				type="button"
				class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white transition hover:bg-brand-red-deep"
				on:click={() => (showCreate = true)}
			>
				{$i18n.t('New Organization')}
			</button>
		</div>
	</div>

	<div class="mt-4 flex-1 overflow-y-auto px-4 pb-6 md:px-6">
		{#if loading}
			<div class="flex h-40 items-center justify-center"><Spinner /></div>
		{:else if filtered().length === 0}
			<div class="flex h-40 flex-col items-center justify-center gap-2 text-center">
				<p class="text-sm text-base-500">
					{$i18n.t('No organizations yet. Create one to manage members and org billing.')}
				</p>
				<button
					type="button"
					class="text-sm text-brand-red hover:underline"
					on:click={() => (showCreate = true)}>{$i18n.t('Create organization')}</button
				>
			</div>
		{:else}
			<ul class="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
				{#each filtered() as tenant (tenant.id)}
					<li class="contents">
						<div
							class="flex cursor-pointer flex-col rounded-xl border border-base-200 bg-base-0 p-4 transition hover:border-base-300 dark:border-base-800 dark:bg-base-900 dark:hover:border-base-700"
							role="button"
							tabindex="0"
							on:click={() => openDetail(tenant)}
							on:keydown={(e) => e.key === 'Enter' && openDetail(tenant)}
						>
						<div class="flex items-start justify-between gap-2">
							<h3 class="truncate text-sm font-medium text-base-900 dark:text-base-100">
								{tenant.name}
							</h3>
						</div>
						{#if tenant.description}
							<p class="mt-0.5 line-clamp-2 text-xs text-base-500">{tenant.description}</p>
						{/if}
						<div class="mt-3 flex items-center gap-1.5">
							<button
								type="button"
								class="rounded-lg border border-base-300 px-2 py-1 text-xs text-base-700 transition hover:bg-base-100 dark:border-base-700 dark:text-base-200 dark:hover:bg-base-800"
								on:click|stopPropagation={() => openEdit(tenant)}>{$i18n.t('Edit')}</button
							>
							{#if $user?.role === 'admin' || tenant.owner_id === $user?.id}
								<button
									type="button"
									class="rounded-lg px-2 py-1 text-xs text-red-600 transition hover:bg-red-500/10 dark:text-red-400"
									on:click|stopPropagation={() => (deleteTarget = tenant)}
									>{$i18n.t('Delete')}</button
								>
							{/if}
						</div>
						</div>
					</li>
				{/each}
			</ul>
		{/if}
	</div>
</div>

{#if showCreate}
	<Modal size="md" onRequestClose={() => (showCreate = false)}>
		<div class="flex flex-col gap-3 p-4">
			<h2 class="text-base font-semibold text-base-900 dark:text-base-100">
				{$i18n.t('New Organization')}
			</h2>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Name')}</span>
				<input
					bind:value={createName}
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</label>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Description')}</span>
				<input
					bind:value={createDescription}
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</label>
			<div class="flex justify-end gap-2 pt-2">
				<button
					type="button"
					class="rounded-lg border border-base-300 px-3 py-1.5 text-sm dark:border-base-700"
					on:click={() => (showCreate = false)}>{$i18n.t('Cancel')}</button
				>
				<button
					type="button"
					class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-red-deep disabled:opacity-50"
					disabled={creating}
					on:click={create}
				>
					{creating ? $i18n.t('Creating…') : $i18n.t('Create')}
				</button>
			</div>
		</div>
	</Modal>
{/if}

{#if editTarget}
	<Modal size="md" onRequestClose={() => (editTarget = null)}>
		<div class="flex flex-col gap-3 p-4">
			<h2 class="text-base font-semibold text-base-900 dark:text-base-100">
				{$i18n.t('Edit Organization')}
			</h2>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Name')}</span>
				<input
					bind:value={editName}
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</label>
			<label class="flex flex-col gap-1 text-sm">
				<span class="text-base-600 dark:text-base-300">{$i18n.t('Description')}</span>
				<input
					bind:value={editDescription}
					class="rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
				/>
			</label>
			<div class="flex justify-end gap-2 pt-2">
				<button
					type="button"
					class="rounded-lg border border-base-300 px-3 py-1.5 text-sm dark:border-base-700"
					on:click={() => (editTarget = null)}>{$i18n.t('Cancel')}</button
				>
				<button
					type="button"
					class="rounded-lg bg-brand-red px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-red-deep disabled:opacity-50"
					disabled={saving}
					on:click={saveEdit}
				>
					{saving ? $i18n.t('Saving…') : $i18n.t('Save')}
				</button>
			</div>
		</div>
	</Modal>
{/if}

{#if detail}
	<Modal size="lg" onRequestClose={() => (detail = null)}>
		<div class="flex max-h-[80vh] flex-col gap-4 overflow-y-auto p-4">
			<div class="flex items-start justify-between gap-2">
				<div>
					<h2 class="text-base font-semibold text-base-900 dark:text-base-100">{detail.name}</h2>
					{#if detail.description}
						<p class="mt-0.5 text-xs text-base-500">{detail.description}</p>
					{/if}
					{#if myRole}
						<span
							class="mt-1 inline-block rounded-full bg-base-100 px-2 py-0.5 text-[11px] font-medium capitalize text-base-600 dark:bg-base-800 dark:text-base-300"
							>{$i18n.t('Your role')}: {myRole}</span
						>
					{/if}
				</div>
				<button
					type="button"
					class="rounded-lg px-2 py-1 text-xs text-base-500 hover:bg-base-100 dark:hover:bg-base-800"
					on:click={() => (detail = null)}>{$i18n.t('Close')}</button
				>
			</div>

			{#if detailLoading}
				<div class="flex h-32 items-center justify-center"><Spinner /></div>
			{:else}
				<section>
					<h3 class="mb-2 text-sm font-medium text-base-700 dark:text-base-300">
						{$i18n.t('Members')} ({members.length})
					</h3>
					<ul class="flex flex-col gap-1.5">
						{#each members as member (member.id)}
							<li
								class="flex items-center gap-2 rounded-lg border border-base-200 px-3 py-2 text-xs dark:border-base-800"
							>
								<span class="min-w-0 flex-1 truncate text-base-900 dark:text-base-100"
									>{memberName(member)}</span
								>
								<span
									class="rounded-full px-2 py-0.5 font-medium capitalize {member.role ===
									'owner'
										? 'bg-brand-red/15 text-brand-red'
										: 'bg-base-100 text-base-500 dark:bg-base-800'}"
									>{member.role}</span
								>
								{#if canManage() && member.role !== 'owner' && member.user_id !== $user?.id}
									<button
										type="button"
										class="rounded px-2 py-0.5 text-red-600 hover:bg-red-500/10 dark:text-red-400"
										on:click={() => removeMember(member)}>{$i18n.t('Remove')}</button
									>
								{/if}
							</li>
						{/each}
					</ul>

					{#if canManage()}
						<div class="mt-3 rounded-lg border border-dashed border-base-300 p-3 dark:border-base-700">
							<h4 class="mb-2 text-xs font-medium text-base-600 dark:text-base-300">
								{$i18n.t('Add member')}
							</h4>
							<div class="flex items-center gap-2">
								<input
									bind:value={memberQuery}
									on:input={onMemberQueryInput}
									type="search"
									placeholder={$i18n.t('Search users…')}
									class="min-w-0 flex-1 rounded-lg border border-base-300 bg-base-0 px-3 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
								/>
								<select
									bind:value={memberRole}
									class="rounded-lg border border-base-300 bg-base-0 px-2 py-1.5 text-sm dark:border-base-700 dark:bg-base-900"
								>
									<option value="member">{$i18n.t('Member')}</option>
									<option value="admin">{$i18n.t('Admin')}</option>
									{#if myRole === 'owner' || $user?.role === 'admin'}
										<option value="owner">{$i18n.t('Owner')}</option>
									{/if}
								</select>
							</div>
							{#if memberResults.length > 0}
								<ul class="mt-2 flex flex-col gap-1">
									{#each memberResults as result (result.id)}
										<li>
											<button
												type="button"
												class="flex w-full items-center justify-between rounded-lg px-2 py-1.5 text-left text-xs hover:bg-base-100 dark:hover:bg-base-800"
												on:click={() => addMember(result.id)}
											>
												<span class="truncate">{result.name}</span>
												<span class="truncate text-base-400">{result.email}</span>
											</button>
										</li>
									{/each}
								</ul>
							{/if}
						</div>
					{/if}
				</section>
			{/if}
		</div>
	</Modal>
{/if}

<ConfirmDialog
	show={deleteTarget !== null}
	title={$i18n.t('Delete Organization')}
	message={$i18n.t('Delete "{{name}}" and remove all memberships? This cannot be undone.', {
		name: deleteTarget?.name ?? ''
	})}
	confirmLabel={$i18n.t('Delete')}
	on:confirm={remove}
	on:cancel={() => (deleteTarget = null)}
/>
