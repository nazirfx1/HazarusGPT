<script lang="ts">
	import { mobile } from '$lib/stores';

	export let title = '';
	export let first = false;
	export let className = '';
</script>

<section class="w-full {first ? '' : $mobile ? 'mt-10' : 'mt-8'} {className}">
	{#if title}
		<h3
			class="mb-3 {$mobile
				? 'text-lg font-semibold'
				: 'text-[0.8125rem] font-[450]'} text-base-900 dark:text-base-100"
		>
			{title}
		</h3>
	{/if}

	<div class="flex flex-col {$mobile ? 'gap-3.5' : 'gap-2'}">
		<slot />
	</div>
</section>
