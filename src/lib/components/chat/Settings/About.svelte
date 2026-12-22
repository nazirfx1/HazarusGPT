<script lang="ts">
	import { getAccessToken } from '$lib/stores/session';
	import { getVersionUpdates } from '$lib/apis';
	import { getOllamaVersion } from '$lib/apis/ollama';
	import { WEBUI_BASE_URL, WEBUI_BUILD_CHANNEL, WEBUI_VERSION } from '$lib/constants';
	import { WEBUI_NAME, config, settings, showChangelog } from '$lib/stores';
	import { compareVersion } from '$lib/utils';
	import { onMount, getContext } from 'svelte';

	import BuildVersion from '$lib/components/common/BuildVersion.svelte';
	import UserSettingRow from './UserSettingRow.svelte';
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

	const actionButtonClass =
		'text-xs text-base-500 transition-colors hover:text-base-900 dark:text-base-500 dark:hover:text-base-0';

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
		<UserSettingSection title={$i18n.t('settings.personal.about.title')} first>
			<UserSettingRow>
				<div slot="label" class="flex flex-col gap-1 text-xs text-base-800 dark:text-base-200">
					<!-- LICENSE covers this Hazarus About identifier.
					Do not alter, remove, obscure, or replace it except as LICENSE permits:
					https://docs.openwebui.com/license. -->
					<div>
						{`${$WEBUI_NAME} ${$i18n.t('settings.personal.about.sections.version.title')}`}
					</div>
					<div
						class="flex flex-wrap {($settings?.highContrastMode ?? false)
							? 'items-center'
							: ''} gap-1 text-base-500 dark:text-base-400"
					>
						<BuildVersion />

						{#if WEBUI_BUILD_CHANNEL === 'main' && $config?.features?.enable_version_update_check}
							{#if version.latest === null}
								<span>{$i18n.t('Could not check for updates')}</span>
							{:else}
								<span
									class={($settings?.highContrastMode ?? false)
										? 'inline-flex min-h-6 items-center'
										: ''}
								>
									{updateAvailable === null
										? $i18n.t('Checking for updates...')
										: updateAvailable
											? `(v${version.latest} ${$i18n.t('available!')})`
											: $i18n.t('(latest)')}
								</span>
							{/if}
						{/if}

						<span class="text-base-400 dark:text-base-600">
							· {$i18n.t('Released under the')}
							<span class="hover:text-base-500">HazarusGPT License</span>
						</span>
					</div>
				</div>

				<div class="flex items-center gap-3">
					{#if WEBUI_BUILD_CHANNEL === 'main' && $config?.features?.enable_version_update_check}
						<button
							class={actionButtonClass}
							on:click={() => {
								checkForVersionUpdates();
							}}
						>
							{$i18n.t('settings.personal.about.checkForUpdates.label')}
						</button>
					{/if}

					<button
						class={actionButtonClass}
						on:click={() => {
							showChangelog.set(true);
						}}
					>
						<!-- $i18n.t('settings.personal.about.seeWhatSNew.description') -->
						{$i18n.t('settings.personal.about.seeWhatSNew.label')}
					</button>
				</div>
			</UserSettingRow>

			{#if $config?.license_metadata}
				<!-- LICENSE covers this Hazarus license attribution.
				Do not alter, remove, obscure, or replace it except as LICENSE permits:
				https://docs.openwebui.com/license. -->
				<div class="text-xs text-base-600 dark:text-base-400">
					{#if !$WEBUI_NAME.includes('HazarusGPT')}
						<span>{$WEBUI_NAME}</span> -
					{/if}
					<span class="capitalize">{$config?.license_metadata?.type}</span>
					{$i18n.t('license purchased by')}
					<span class="capitalize">{$config?.license_metadata?.organization_name}</span>
				</div>
			{:else}
				<div class="flex flex-wrap gap-x-1.5 gap-y-1 text-xs text-base-500 dark:text-base-400">
					{#each communityLinks as [label, href], idx}
						{#if idx > 0}<span aria-hidden="true">·</span>{/if}
						<a class="hover:text-base-700 dark:hover:text-base-400" {href} target="_blank"
							>{label}</a
						>
					{/each}
				</div>
			{/if}
		</UserSettingSection>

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
						<span>{name}{version ? ` ${version}` : ''}{license ? ` · ${license}` : ''}</span>
					{/each}
				</div>
				<p class="mt-2 text-[10px]">
					{$i18n.t('Full license texts ship with HazarusGPT and alongside each package.')}
				</p>
			</details>

			<div class="text-xs text-base-400 dark:text-base-600">
				{$i18n.t('Created by')}
				Tim J. Baek
				<span aria-hidden="true">·</span>
				Per aspera ad astra
			</div>

			<div class="text-xs text-base-500 dark:text-base-400">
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
