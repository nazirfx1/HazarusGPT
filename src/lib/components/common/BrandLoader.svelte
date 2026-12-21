<script lang="ts">
	export let size: 'sm' | 'md' | 'lg' = 'md';
	export let label: string = '';

	const dims = {
		sm: { logo: 40, ring: 56, word: false },
		md: { logo: 64, ring: 88, word: true },
		lg: { logo: 96, ring: 132, word: true }
	} as const;

	$: dim = dims[size];
</script>

<div class="brand-loader flex flex-col items-center justify-center gap-4" role="status" aria-label={label || 'Loading'}>
	<div class="relative flex items-center justify-center">
		<div class="brand-loader-glow"></div>
		<svg
			class="brand-loader-ring"
			viewBox="0 0 120 120"
			fill="none"
			style:width="{dim.ring}px"
			style:height="{dim.ring}px"
			aria-hidden="true"
		>
			<circle class="brand-loader-ring-track" cx="60" cy="60" r="54" />
			<circle class="brand-loader-ring-arc" cx="60" cy="60" r="54" />
		</svg>
		<img
			class="brand-loader-logo"
			src="/static/logo.png"
			alt=""
			style:width="{dim.logo}px"
			style:height="{dim.logo}px"
		/>
	</div>
	{#if label}
		<div class="brand-loader-label">{label}</div>
	{/if}
	{#if dim.word}
		<div class="brand-loader-wordmark">HAZARUSGPT</div>
	{/if}
</div>

<style>
	.brand-loader-glow {
		position: absolute;
		width: 160%;
		aspect-ratio: 1;
		background: radial-gradient(
			circle,
			rgba(220, 38, 38, 0.18) 0%,
			rgba(220, 38, 38, 0.06) 45%,
			transparent 70%
		);
		border-radius: 50%;
		animation: brand-loader-glow 2.6s ease-in-out infinite;
	}

	@keyframes brand-loader-glow {
		0%,
		100% {
			opacity: 0.55;
			transform: scale(0.85);
		}
		50% {
			opacity: 1;
			transform: scale(1.15);
		}
	}

	.brand-loader-ring {
		position: absolute;
		animation: brand-loader-spin 2.4s linear infinite;
	}

	@keyframes brand-loader-spin {
		to {
			transform: rotate(360deg);
		}
	}

	.brand-loader-ring-track {
		stroke: color-mix(in srgb, var(--color-brand-red, #dc2626) 12%, transparent);
		stroke-width: 1.5;
	}

	.brand-loader-ring-arc {
		stroke: var(--color-brand-red, #dc2626);
		stroke-width: 2.5;
		stroke-linecap: round;
		stroke-dasharray: 70 269.3;
	}

	.brand-loader-logo {
		position: relative;
		border-radius: 22%;
		animation: brand-loader-logo-in 0.6s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	@keyframes brand-loader-logo-in {
		from {
			opacity: 0;
			transform: scale(0.75);
		}
		to {
			opacity: 1;
			transform: scale(1);
		}
	}

	.brand-loader-label {
		font-size: 0.8125rem;
		color: var(--color-base-500, #71717a);
	}

	.brand-loader-wordmark {
		font-family: var(--font-primary, Inter, system-ui, sans-serif);
		font-size: 0.6875rem;
		font-weight: 600;
		letter-spacing: 0.42em;
		text-indent: 0.42em;
		color: var(--color-brand-red, #dc2626);
		opacity: 0.85;
	}

	@media (prefers-reduced-motion: reduce) {
		.brand-loader-glow,
		.brand-loader-ring,
		.brand-loader-logo {
			animation: none;
		}
	}
</style>
