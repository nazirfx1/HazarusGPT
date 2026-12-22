<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { config } from '$lib/stores';

	import McpHub from '$lib/components/workspace/McpHub.svelte';

	onMount(() => {
		if (!$config?.features?.enable_tools) {
			goto('/workspace', { replaceState: true });
		}
	});
</script>

{#if $config?.features?.enable_tools}
	<McpHub />
{/if}
