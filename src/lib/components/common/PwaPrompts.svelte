<script lang="ts">
	import { onMount, getContext } from 'svelte';
	import { mobile } from '$lib/stores';
	import XMark from '../icons/XMark.svelte';

	const i18n: any = getContext('i18n');

	let online = true;
	let deferredPrompt: any = null;
	let installDismissed = false;

	const isStandalone = () =>
		window.matchMedia('(display-mode: standalone)').matches ||
		(window.navigator as any).standalone === true;

	const onOnline = () => (online = true);
	const onOffline = () => (online = false);
	const onBeforeInstall = (e: Event) => {
		e.preventDefault();
		deferredPrompt = e;
	};

	const install = async () => {
		if (!deferredPrompt) return;
		deferredPrompt.prompt();
		await deferredPrompt.userChoice.catch(() => {});
		deferredPrompt = null;
	};

	const dismissInstall = () => {
		installDismissed = true;
		try {
			sessionStorage.setItem('pwa-install-dismissed', '1');
		} catch {
			/* ignore */
		}
	};

	onMount(() => {
		online = navigator.onLine;
		window.addEventListener('online', onOnline);
		window.addEventListener('offline', onOffline);
		window.addEventListener('beforeinstallprompt', onBeforeInstall);
		try {
			installDismissed = sessionStorage.getItem('pwa-install-dismissed') === '1';
		} catch {
			/* ignore */
		}
		return () => {
			window.removeEventListener('online', onOnline);
			window.removeEventListener('offline', onOffline);
			window.removeEventListener('beforeinstallprompt', onBeforeInstall);
		};
	});

	$: showInstall = $mobile && online && !!deferredPrompt && !installDismissed && !isStandalone();
</script>

{#if !online}
	<div
		class="fixed inset-x-0 bottom-0 z-9998 flex items-center justify-center gap-2 bg-amber-500 px-4 py-2 text-xs font-medium text-amber-950"
		role="status"
	>
		{$i18n.t('You are offline. Some features may be unavailable.')}
	</div>
{/if}

{#if showInstall}
	<div
		class="fixed inset-x-3 bottom-3 z-9998 flex items-center gap-3 rounded-2xl bg-base-900 p-3 text-white shadow-xl dark:bg-base-0 dark:text-base-900"
	>
		<div class="min-w-0 flex-1">
			<div class="text-sm font-medium">{$i18n.t('Install HazarusGPT')}</div>
			<div class="text-xs opacity-60">{$i18n.t('Add to your home screen for the full app experience.')}</div>
		</div>
		<button
			class="h-9 shrink-0 rounded-xl bg-accent px-3.5 text-xs font-semibold text-white transition hover:bg-accent-strong"
			on:click={install}
		>
			{$i18n.t('Install')}
		</button>
		<button
			class="flex size-9 shrink-0 items-center justify-center rounded-xl opacity-60 transition hover:opacity-100"
			aria-label={$i18n.t('Dismiss')}
			on:click={dismissInstall}
		>
			<XMark className="size-4" />
		</button>
	</div>
{/if}
