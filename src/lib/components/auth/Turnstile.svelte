<script lang="ts">
	import { onDestroy, onMount, tick } from 'svelte';

	export let sitekey: string;
	export let token: string = '';

	interface TurnstileApi {
		render: (container: HTMLElement, options: Record<string, unknown>) => string;
		reset: (widgetId?: string) => void;
		remove: (widgetId?: string) => void;
	}

	declare global {
		interface Window {
			turnstile?: TurnstileApi;
		}
	}

	let container: HTMLElement;
	let widgetId: string | null = null;

	const TURNSTILE_SRC = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';

	let loadPromise: Promise<void> | null = null;

	const loadTurnstile = (): Promise<void> => {
		if (window.turnstile) return Promise.resolve();
		if (!loadPromise) {
			loadPromise = new Promise((resolve, reject) => {
				const script = document.createElement('script');
				script.src = TURNSTILE_SRC;
				script.async = true;
				script.defer = true;
				script.onload = () => resolve();
				script.onerror = () => reject(new Error('Failed to load Turnstile'));
				document.head.appendChild(script);
			});
		}
		return loadPromise;
	};

	const renderWidget = async () => {
		try {
			await loadTurnstile();
			await tick();
			if (!container || widgetId !== null || !window.turnstile) return;
			widgetId = window.turnstile.render(container, {
				sitekey,
				theme: 'auto',
				size: 'flexible',
				callback: (t: string) => {
					token = t;
				},
				'expired-callback': () => {
					token = '';
				},
				'error-callback': () => {
					token = '';
				}
			});
		} catch (error) {
			console.error('Turnstile failed to initialize:', error);
		}
	};

	export function reset() {
		token = '';
		if (widgetId !== null && window.turnstile) {
			try {
				window.turnstile.reset(widgetId);
			} catch {
				// widget may already be gone
			}
		}
	}

	onMount(renderWidget);

	onDestroy(() => {
		if (widgetId !== null && window.turnstile) {
			try {
				window.turnstile.remove(widgetId);
			} catch {
				// widget may already be gone
			}
		}
	});
</script>

<div bind:this={container} class="cf-turnstile flex min-h-[65px] w-full justify-center"></div>
