<script lang="ts">
	import { getAccessToken } from '$lib/stores/session';
	import { getVersionUpdates } from '$lib/apis';
	import { getOllamaVersion } from '$lib/apis/ollama';
	import { WEBUI_BASE_URL, WEBUI_BUILD_CHANNEL, WEBUI_VERSION } from '$lib/constants';
	import { WEBUI_NAME, config, showChangelog } from '$lib/stores';
	import { compareVersion } from '$lib/utils';
	import { onMount, getContext } from 'svelte';

	import BuildVersion from '$lib/components/common/BuildVersion.svelte';
	import UserSettingSection from './UserSettingSection.svelte';
	import NightSky from './About/NightSky.svelte';
	import SponsorNotice from '$lib/components/admin/Users/SponsorNotice.svelte';

	const i18n: any = getContext('i18n');

	let ollamaVersion = '';

	// Easter egg: five quick clicks on the logo let night fall.
	let night = false;
	const launch = () => {
		night =
			!!$config?.features?.enable_easter_eggs &&
			!window.matchMedia('(prefers-reduced-motion: reduce)').matches;
	};

	let updateAvailable = null;
	let version = {
		current: '',
		latest: ''
	};
	// Settings search reads these keys from the locale file, which i18n:parse cannot see: $i18n.t('settings.personal.about.sections.community.title')
	const communityLinks = [
		['Website', 'https://hazarus.softlinksolution.org'],
		['Terms of Use', '/terms'],
		['Privacy Policy', '/privacy']
	];

	// $i18n.t('Emoji graphics provided by')
	// $i18n.t('licensed under')
	const licenses = [
		...APP_LICENSES,
		{
			name: 'Twemoji',
			version: '',
			license: 'CC-BY-4.0'
		},
		{ name: 'Inter', version: '', license: 'OFL-1.1' },
		{
			name: 'Vazirmatn',
			version: '',
			license: 'OFL-1.1'
		}
	].sort((a, b) => a.name.replace('@', '').localeCompare(b.name.replace('@', '')));

	const checkForVersionUpdates = async () => {
		updateAvailable = null;
		version = await getVersionUpdates(getAccessToken()).catch((error) => {
			return {
				current: WEBUI_VERSION,
				latest: null
			};
		});

		console.log(version);

		updateAvailable = compareVersion(version.latest, version.current);
		console.log(updateAvailable);
	};

	onMount(async () => {
		ollamaVersion = await getOllamaVersion(getAccessToken()).catch((error) => {
			return '';
		});

		if (WEBUI_BUILD_CHANNEL === 'main' && $config?.features?.enable_version_update_check) {
			checkForVersionUpdates();
		}
	});
</script>

<div id="tab-about" class="relative flex flex-col h-full justify-between text-sm">
	<div class="flex-1 min-h-0 overflow-y-auto scrollbar-hover pe-1.5">
		<!-- Hero card: brand identity, version, and quick actions -->
		<div
			class="relative overflow-hidden rounded-2xl bg-ink px-5 pt-5 pb-4 text-white shadow-lg dark:shadow-black/40"
		>
			<div
				class="pointer-events-none absolute -top-16 -end-16 size-48 rounded-full bg-accent/25 blur-3xl"
				aria-hidden="true"
			></div>
			<div
				class="pointer-events-none absolute -bottom-20 start-10 size-40 rounded-full bg-accent/10 blur-3xl"
				aria-hidden="true"
			></div>

			<div class="relative flex items-start gap-4">
				<!-- LICENSE covers this Hazarus About identifier.
				Do not alter, remove, obscure, or replace it except as LICENSE permits:
				https://docs.openwebui.com/license. -->
				<div
					class="grid size-14 shrink-0 place-items-center rounded-2xl bg-white/5 ring-1 ring-white/10"
				>
					<img
						src="{WEBUI_BASE_URL}/static/logo.png"
						alt="HazarusGPT"
						class="size-9 rounded-lg"
					/>
				</div>
				<div class="min-w-0 flex-1">
					<div class="flex items-center gap-2">
						<span class="truncate text-base font-semibold tracking-tight"
							>{$WEBUI_NAME}</span
						>
						<span
							class="rounded-md bg-accent/15 px-1.5 py-0.5 text-[10px] font-medium text-brand-red-300 ring-1 ring-accent/30"
							>AI Workspace</span
						>
					</div>
					<p class="mt-0.5 truncate text-xs text-white/50">
						{$i18n.t('Self-hosted AI workspace — agents, knowledge, and automation.')}
					</p>
				</div>
				<div class="flex shrink-0 flex-col items-end gap-1.5">
					<span
						class="rounded-full bg-white/10 px-2.5 py-1 font-mono text-[11px] text-white/80 ring-1 ring-white/10"
					>
						<BuildVersion />
					</span>
					{#if WEBUI_BUILD_CHANNEL === 'main' && $config?.features?.enable_version_update_check}
						{#if version.latest === null}
							<span
								class="rounded-full bg-white/5 px-2 py-0.5 text-[10px] text-white/40 ring-1 ring-white/10"
								>{$i18n.t('Could not check for updates')}</span
							>
						{:else if updateAvailable === null}
							<span
								class="rounded-full bg-white/5 px-2 py-0.5 text-[10px] text-white/40 ring-1 ring-white/10"
								>{$i18n.t('Checking for updates...')}</span
							>
						{:else if updateAvailable}
							<span
								class="rounded-full bg-amber-400/15 px-2 py-0.5 text-[10px] font-medium text-amber-300 ring-1 ring-amber-400/30"
								>v{version.latest} {$i18n.t('available!')}</span
							>
						{:else}
							<span
								class="rounded-full bg-emerald-400/15 px-2 py-0.5 text-[10px] font-medium text-emerald-300 ring-1 ring-emerald-400/30"
								>{$i18n.t('Up to date')}</span
							>
						{/if}
					{/if}
				</div>
			</div>

			<div class="relative mt-4 flex flex-wrap items-center gap-2">
				<button
					class="h-8 rounded-lg bg-accent px-3 text-xs font-medium text-white transition hover:bg-accent-strong"
					on:click={() => {
						showChangelog.set(true);
					}}
				>
					{$i18n.t('settings.personal.about.seeWhatSNew.label')}
				</button>
				{#if WEBUI_BUILD_CHANNEL === 'main' && $config?.features?.enable_version_update_check}
					<button
						class="h-8 rounded-lg bg-white/10 px-3 text-xs font-medium text-white/80 ring-1 ring-white/10 transition hover:bg-white/15"
						on:click={() => {
							checkForVersionUpdates();
						}}
					>
						{$i18n.t('settings.personal.about.checkForUpdates.label')}
					</button>
				{/if}
				<span class="mx-1 hidden h-4 w-px bg-white/10 sm:block" aria-hidden="true"></span>
				{#each communityLinks as [label, href]}
					<a
						class="h-8 rounded-lg px-2.5 text-xs font-medium text-white/60 ring-1 ring-white/10 transition hover:bg-white/10 hover:text-white"
						{href}
						target="_blank"
						>{label}</a
					>
				{/each}
			</div>
		</div>

		<div class="mt-4 space-y-4">
			{#if $config?.license_metadata}
				<!-- LICENSE covers this Hazarus license attribution.
				Do not alter, remove, obscure, or replace it except as LICENSE permits:
				https://docs.openwebui.com/license. -->
				<div class="px-1 text-xs text-base-600 dark:text-base-400">
					{#if !$WEBUI_NAME.includes('HazarusGPT')}
						<span>{$WEBUI_NAME}</span> -
					{/if}
					<span class="capitalize">{$config?.license_metadata?.type}</span>
					{$i18n.t('license purchased by')}
					<span class="capitalize">{$config?.license_metadata?.organization_name}</span>
				</div>
			{/if}

			{#if ollamaVersion}
				<UserSettingSection title={$i18n.t('settings.personal.about.sections.ollamaVersion.title')}>
					<div class="text-xs text-base-600 dark:text-base-400">
						{ollamaVersion ?? 'N/A'}
					</div>
				</UserSettingSection>
			{/if}

			<UserSettingSection>
				<details class="text-xs text-base-400 dark:text-base-600">
					<summary
						class="w-fit cursor-pointer list-none hover:text-base-500 [&::-webkit-details-marker]:hidden"
					>
						{$i18n.t('Third-party notices')}
					</summary>
					<div class="mt-1 flex flex-wrap gap-x-2.5 gap-y-0.5 text-[10px]">
						{#each licenses as { name, version, license }}
							<span
								>{name}{version ? ` ${version}` : ''}{license ? ` · ${license}` : ''}</span
							>
						{/each}
					</div>
					<p class="mt-2 text-[10px]">
						{$i18n.t('Full license texts ship with HazarusGPT and alongside each package.')}
					</p>
				</details>

				<div class="mt-3 flex items-center gap-2 text-xs text-base-500 dark:text-base-400">
					<span class="font-medium text-base-700 dark:text-base-300"
						>{$i18n.t('Powered by')}</span
					>
					<a
						href="https://hazarus.softlinksolution.org"
						target="_blank"
						class="font-medium text-accent-strong hover:underline dark:text-brand-red-400"
						>Softlink Solution</a
					>
				</div>

				<div class="mt-2 text-xs text-base-500 dark:text-base-400">
					<!-- LICENSE covers this Hazarus copyright attribution.
					Do not alter, remove, obscure, or replace it except as LICENSE permits:
					https://docs.openwebui.com/license. -->
					{$i18n.t('Copyright (c)')}
					{new Date().getFullYear()}
					<a href="https://hazarus.softlinksolution.org" target="_blank" class="underline"
						>HazarusGPT Inc.</a
					>
					<span>{$i18n.t('All rights reserved.')}</span>
				</div>

				<!-- LICENSE covers this Hazarus logo.
				Do not alter, remove, obscure, or replace it except as LICENSE permits:
				https://docs.openwebui.com/license. -->
				<!-- svelte-ignore a11y_click_events_have_key_events a11y_no_noninteractive_element_interactions -->
				<img
					src="{WEBUI_BASE_URL}/static/splash.png"
					alt="HazarusGPT"
					class="relative z-[2] mt-8 -ms-1 size-10 opacity-10 dark:invert {night ? 'glow' : ''}"
					on:click={(e) => e.detail === 5 && launch()}
				/>
			</UserSettingSection>

			<SponsorNotice />
		</div>
	</div>

	{#if night}
		<NightSky onDone={() => (night = false)} />
	{/if}
</div>

<style>
	/* The mark glows while night falls. */
	.glow {
		animation: glow 4s ease-in-out;
	}

	@keyframes glow {
		25%,
		75% {
			opacity: 0.9;
		}
	}
</style>
