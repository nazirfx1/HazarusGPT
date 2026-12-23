<script lang="ts">
	import { mobile } from '$lib/stores';

	export let label = '';
	export let description = '';
	export let forId = '';
	export let className = '';
</script>

<div class={className}>
	{#if label}
		<label class="{$mobile ? 'text-[15px]' : 'text-xs'} text-base-800 dark:text-base-200" for={forId || undefined}>
			{label}
		</label>
	{/if}

	<div class={label ? 'mt-1' : ''}>
		<slot />
	</div>

	{#if description}
		<p class="mt-0.5 {$mobile ? 'text-[13px]' : 'text-[0.6875rem]'} text-base-500 dark:text-base-400">
			{description}
		</p>
	{/if}
</div>
