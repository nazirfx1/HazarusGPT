<script lang="ts">
	import ChevronDown from '$lib/components/icons/ChevronDown.svelte';
	import { mobile } from '$lib/stores';

	export let value: string | number | boolean = '';
	export let id = '';
	export let name = '';
	export let ariaLabel = '';
	export let placeholder = '';
	export let required = false;
	export let disabled = false;
	export let className = 'w-fit max-w-full';
	export let selectClassName = '';
</script>

<div class="relative inline-flex {className}">
	<select
		{...$$restProps}
		bind:value
		id={id || undefined}
		name={name || undefined}
		aria-label={ariaLabel || undefined}
		title={placeholder || undefined}
		{required}
		{disabled}
		class="{$mobile ? 'h-10' : 'h-7'} w-full max-w-full appearance-none truncate rounded-xl md:rounded-lg border border-base-100/50 !bg-base-50/40 {$mobile
			? 'ps-3.5 pe-10 text-[15px]'
			: 'ps-2.5 pe-8 text-xs'} text-start text-base-700 outline-hidden transition-colors ![background-image:none] [appearance:none] [field-sizing:content] [-webkit-appearance:none] focus:border-blue-400 disabled:opacity-50 dark:border-base-0/[0.04] dark:!bg-base-0/[0.03] dark:text-base-300 dark:focus:border-blue-500 {selectClassName}"
		on:change
		on:keydown
		on:blur
		on:pointerdown
	>
		<slot />
	</select>
	<ChevronDown
		className="pointer-events-none absolute top-1/2 -translate-y-1/2 {$mobile
			? 'end-3 size-4'
			: 'end-2 size-3.5'} text-base-400 dark:text-base-500"
		strokeWidth="2"
	/>
</div>
