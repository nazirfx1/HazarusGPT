<script lang="ts">
	export let size = 32;
	export let className = '';
	export let title = 'Hazarus';
</script>

<svg
	width={size}
	height={size}
	viewBox="0 0 512 512"
	role="img"
	aria-label={title}
	class={className}
	fill="none"
	xmlns="http://www.w3.org/2000/svg"
>
	<rect width="512" height="512" rx="112" fill="#09090B" />
	<path
		d="M112 112h66v288h-66zM334 112h66v288h-66zM112 225h288v66H112z"
		fill="#DC2626"
	/>
</svg>
