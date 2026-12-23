<script lang="ts">
	export let className = '';
	export let style = '';
</script>

<div
	class={`app-dropdown-menu rounded-xl! p-0.5! max-md:p-1 border border-base-100 dark:border-base-800 z-50 bg-base-0 dark:bg-base-850 dark:text-base-0 shadow-lg ${className} high-contrast:max-md:[&>button]:min-h-9 high-contrast:max-md:[&>a]:min-h-9 [&>button]:flex [&>button]:w-full [&>button]:h-[1.6875rem] max-md:[&>button]:h-11 [&>button]:items-center [&>button]:gap-2 [&>button]:rounded-xl! [&>button]:px-2! max-md:[&>button]:px-3 [&>button]:text-[0.8125rem] max-md:[&>button]:text-[15px] [&>button:hover]:bg-base-50/60 dark:[&>button:hover]:bg-base-800/60 [&>a]:flex [&>a]:w-full [&>a]:h-[1.6875rem] max-md:[&>a]:h-11 [&>a]:items-center [&>a]:gap-2 [&>a]:rounded-xl! [&>a]:px-2! max-md:[&>a]:px-3 [&>a]:text-[0.8125rem] max-md:[&>a]:text-[15px] [&>a:hover]:bg-base-50/60 dark:[&>a:hover]:bg-base-800/60 [&>button_svg]:size-3.5 max-md:[&>button_svg]:size-4 [&>a_svg]:size-3.5 max-md:[&>a_svg]:size-4 [&>hr]:my-0.5 [&>hr]:mx-1`}
	{style}
>
	<slot />
</div>
