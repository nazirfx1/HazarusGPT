<script lang="ts">
	import {
		getAccessToken,
		setBrowserSession,
		hasSession,
		clearAccessToken,
		notifySignIn
	} from '$lib/stores/session';

	import DOMPurify from 'dompurify';
	import MfaChallengeForm from '$lib/components/auth/MfaChallenge.svelte';
	import { mfaRequest, type MfaChallenge } from '$lib/apis/auths/mfa';
	let mfaChallenge: MfaChallenge | null = null;
	let pendingApproval = false;
	let verifyPending = false;
	import { marked } from 'marked';

	import { toast } from 'svelte-sonner';

	import { onMount, getContext } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';

	import { getBackendConfig } from '$lib/apis';
	import { getUserSettings } from '$lib/apis/users';
	import { setAppFontFamily, setTextScale } from '$lib/utils/text-scale';
	import {
		ldapUserSignIn,
		userSignIn,
		userSignUp,
		updateUserTimezone,
		requestPasswordReset,
		resetUserPassword,
		verifyEmail
	} from '$lib/apis/auths';

	import { WEBUI_BASE_URL } from '$lib/constants';
	import { WEBUI_NAME, config, user, socket } from '$lib/stores';

	import { generateInitialsImage, getUserTimezone } from '$lib/utils';

	import Spinner from '$lib/components/common/Spinner.svelte';
	import Turnstile from '$lib/components/auth/Turnstile.svelte';
	import HazarusLogo from '$lib/components/common/HazarusLogo.svelte';
	import OnBoarding from '$lib/components/OnBoarding.svelte';
	import {
		labelClass,
		inputClass,
		primaryButtonClass,
		secondaryButtonClass,
		linkClass
	} from '$lib/components/auth/styles';
	import SensitiveInput from '$lib/components/common/SensitiveInput.svelte';

	const i18n = getContext('i18n');

	let loaded = false;

	let mode = $config?.features.enable_ldap ? 'ldap' : 'signin';

	let form = null;

	let name = '';
	let email = '';
	let password = '';
	let confirmPassword = '';

	let ldapUsername = '';

	// ChatGPT-style step flow: 'email' collects the address first, then
	// 'credentials' collects the remaining fields for the active mode.
	let authStep: 'email' | 'credentials' = 'email';
	let forgotSent = false;
	let devResetUrl = '';
	let resetToken = '';
	let resetDone = false;
	let verifyState: 'idle' | 'pending' | 'success' | 'error' = 'idle';
	let verifyError = '';
	let resendCooldown = 0;
	let resending = false;
	let resendTimer: ReturnType<typeof setInterval> | null = null;

	let submitting = false;
	let signInError = '';
	let turnstileToken = '';
	let turnstile: Turnstile;
	$: turnstileSiteKey = $config?.features?.turnstile_site_key ?? null;
	$: turnstileRequired = !!turnstileSiteKey && mode !== 'ldap' && authStep === 'credentials';

	const passwordFieldClass =
		'flex h-11 w-full items-center rounded-2xl border border-base-300 bg-base-0 px-3.5 transition-all duration-200 focus-within:border-base-500 focus-within:shadow-[0_0_0_3px_rgba(0,0,0,0.05)] dark:border-base-700 dark:bg-base-900 dark:focus-within:border-base-500 dark:focus-within:shadow-[0_0_0_3px_rgba(255,255,255,0.07)]';
	const passwordInputTextClass =
		'text-sm text-base-900 outline-hidden placeholder:text-base-400 dark:text-base-100 dark:placeholder:text-base-500';
	const passwordButtonClass =
		'text-base-400 transition hover:text-base-600 dark:text-base-500 dark:hover:text-base-300';

	$: isEmailValid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());

	const DEFAULT_PASSWORD_PATTERN = '^(?=.*[a-z])(?=.*[A-Z])(?=.*\\d)(?=.*[^\\w\\s]).{8,}$';
	const passwordRules = [
		{ label: 'At least 8 characters', test: (p: string) => p.length >= 8 },
		{ label: 'One lowercase letter', test: (p: string) => /[a-z]/.test(p) },
		{ label: 'One uppercase letter', test: (p: string) => /[A-Z]/.test(p) },
		{ label: 'One number', test: (p: string) => /\d/.test(p) },
		{ label: 'One special character', test: (p: string) => /[^a-zA-Z0-9\s]/.test(p) }
	];
	$: passwordValidation = $config?.features?.enable_password_validation ?? false;
	$: passwordPattern = $config?.features?.password_validation_pattern ?? null;
	$: showPasswordChecklist =
		passwordValidation && (!passwordPattern || passwordPattern === DEFAULT_PASSWORD_PATTERN);
	$: passwordHintText = $config?.features?.password_validation_hint ?? null;

	const setSessionUser = async (sessionUser, redirectPath: string | null = null) => {
		if (sessionUser) {
			if (sessionUser.next_step === 'pending') {
				pendingApproval = true;
				return;
			}
			if (sessionUser.next_step === 'verify_email') {
				verifyPending = true;
				return;
			}
			if (sessionUser.challenge_token) {
				mfaChallenge = sessionUser;
				password = '';
				confirmPassword = '';
				return;
			}
			setBrowserSession(sessionUser.expires_at);
			notifySignIn();
			$socket?.disconnect().connect();
			await user.set(sessionUser);
			try {
				const userSettings = await getUserSettings(getAccessToken());
				setTextScale(userSettings?.ui?.textScale ?? 1);
				setAppFontFamily(userSettings?.ui?.fontFamily ?? null);
			} catch (error) {
				console.error('Failed to load Interface settings:', error);
			}
			toast.success($i18n.t(`You're now logged in.`));
			await config.set(await getBackendConfig());

			const timezone = getUserTimezone();
			if (timezone) updateUserTimezone(getAccessToken(), timezone);

			if (!redirectPath) {
				redirectPath =
					sessionStorage.getItem('auth:continue') || $page.url.searchParams.get('redirect') || '/';
			}

			sessionStorage.removeItem('auth:continue');
			await goto(redirectPath);
			localStorage.removeItem('redirectPath');
		}
	};

	const signInHandler = async () => {
		const sessionUser = await userSignIn(email, password, turnstileToken).catch((error) => {
			toast.error(`${error}`);
			signInError = `${error}`;
			turnstile?.reset();
			return null;
		});

		await setSessionUser(sessionUser);
	};

	const signUpHandler = async () => {
		if ($config?.features?.enable_signup_password_confirmation) {
			if (password !== confirmPassword) {
				toast.error($i18n.t('Passwords do not match.'));
				return;
			}
		}

		const sessionUser = await userSignUp(
			name,
			email,
			password,
			generateInitialsImage(name),
			turnstileToken
		).catch((error) => {
			toast.error(`${error}`);
			turnstile?.reset();
			return null;
		});

		await setSessionUser(sessionUser);
	};

	const ldapSignInHandler = async () => {
		const sessionUser = await ldapUserSignIn(ldapUsername, password).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		await setSessionUser(sessionUser);
	};

	const continueWithEmail = () => {
		if (!email.includes('@')) {
			toast.error($i18n.t('Please enter a valid email address.'));
			return;
		}
		authStep = 'credentials';
	};

	const backToEmail = () => {
		authStep = 'email';
		signInError = '';
	};

	const startResendCooldown = () => {
		resendCooldown = 60;
		if (resendTimer) clearInterval(resendTimer);
		resendTimer = setInterval(() => {
			resendCooldown -= 1;
			if (resendCooldown <= 0 && resendTimer) {
				clearInterval(resendTimer);
				resendTimer = null;
			}
		}, 1000);
	};

	const resendResetEmail = async () => {
		if (resendCooldown > 0 || resending) {
			return;
		}
		resending = true;
		const res = await requestPasswordReset(email).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		resending = false;
		if (res) {
			startResendCooldown();
			toast.success($i18n.t('Reset email sent.'));
		}
	};

	const forgotPasswordHandler = async () => {
		if (!email.includes('@')) {
			toast.error($i18n.t('Please enter a valid email address.'));
			return;
		}
		const res = await requestPasswordReset(email).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		if (res) {
			forgotSent = true;
			startResendCooldown();
			devResetUrl = res.dev_reset_url ?? '';
		}
	};

	const resetPasswordHandler = async () => {
		if (password !== confirmPassword) {
			toast.error($i18n.t('Passwords do not match.'));
			return;
		}
		const res = await resetUserPassword(resetToken, password).catch((error) => {
			toast.error(`${error}`);
			return null;
		});
		if (res) {
			resetDone = true;
			password = '';
			confirmPassword = '';
		}
	};

	const goToSignIn = () => {
		mode = 'signin';
		authStep = 'email';
		forgotSent = false;
		devResetUrl = '';
		resetDone = false;
		verifyState = 'idle';
		verifyError = '';
		verifyPending = false;
	};

	const submitHandler = async () => {
		if (submitting) {
			return;
		}

		if (mode === 'forgot') {
			submitting = true;
			try {
				await forgotPasswordHandler();
			} finally {
				submitting = false;
			}
			return;
		}

		if (mode === 'reset') {
			submitting = true;
			try {
				await resetPasswordHandler();
			} finally {
				submitting = false;
			}
			return;
		}

		if (mode !== 'ldap' && authStep === 'email') {
			continueWithEmail();
			return;
		}

		submitting = true;
		try {
			if (mode === 'ldap') {
				await ldapSignInHandler();
			} else if (mode === 'signin') {
				await signInHandler();
			} else {
				await signUpHandler();
			}
		} finally {
			submitting = false;
		}
	};

	let onboarding = false;

	onMount(async () => {
		const redirectPath = $page.url.searchParams.get('redirect');
		const logout = $page.url.searchParams.get('state') === 'logout';

		if ($user && !logout) {
			const target =
				redirectPath ||
				sessionStorage.getItem('auth:continue') ||
				localStorage.getItem('redirectPath') ||
				'/';
			localStorage.removeItem('redirectPath');
			sessionStorage.removeItem('auth:continue');
			await goto(target);
			return;
		} else {
			if (redirectPath) {
				localStorage.setItem('redirectPath', redirectPath);
			}
		}

		// A failed callback (including blocked browser key storage) must not restart SSO.
		const callbackFailed = $page.url.searchParams.get('oauth') === '1' && !hasSession();
		const error =
			$page.url.searchParams.get('error') ||
			(callbackFailed
				? $i18n.t('Could not start a browser session. Please try signing in again.')
				: '');
		if (error) {
			toast.error(error);
		}

		if ($page.url.searchParams.has('mfa')) {
			clearAccessToken(false);
			try {
				mfaChallenge = await mfaRequest('challenge');
			} catch (error) {
				toast.error(error instanceof Error ? error.message : String(error));
			}
			loaded = true;
			return;
		}
		if ($page.url.searchParams.has('pending')) {
			pendingApproval = true;
			loaded = true;
			return;
		}
		const resetTokenParam = $page.url.searchParams.get('reset_token');
		if (resetTokenParam) {
			mode = 'reset';
			resetToken = resetTokenParam;
			loaded = true;
			return;
		}
		const verifyTokenParam = $page.url.searchParams.get('verify_token');
		if (verifyTokenParam) {
			verifyState = 'pending';
			loaded = true;
			try {
				await verifyEmail(verifyTokenParam);
				verifyState = 'success';
			} catch (error) {
				verifyState = 'error';
				verifyError = `${error}`;
			}
			return;
		}

		form = $page.url.searchParams.get('form');
		if (form === 'signup' && $config?.features?.enable_signup) {
			mode = 'signup';
			authStep = 'email';
		} else if (form === 'forgot') {
			mode = 'forgot';
		}

		// Auto-redirect to SSO when OAUTH_AUTO_REDIRECT is enabled and the
		// deployment is unambiguously SSO-only (single provider, no login form,
		// no LDAP). Suppressed after logout, by ?form=, ?error=, onboarding,
		// trusted-header auth, or an existing session/token.
		if ($config?.oauth?.auto_redirect && !logout && !form && !error) {
			const providers = Object.keys($config?.oauth?.providers ?? {});
			if (
				providers.length === 1 &&
				$config?.features?.auth !== false &&
				$config?.features?.enable_login_form === false &&
				!$config?.features?.enable_ldap &&
				!$config?.features?.auth_trusted_header &&
				!$config?.onboarding &&
				!hasSession()
			) {
				window.location.href = `${WEBUI_BASE_URL}/oauth/${providers[0]}/login`;
				return;
			}
		}

		loaded = true;

		if (($config?.features?.auth_trusted_header ?? false) || $config?.features?.auth === false) {
			await signInHandler();
		} else {
			onboarding = $config?.onboarding ?? false;
		}
	});
</script>

<svelte:head>
	<!-- LICENSE covers this Hazarus browser-title identifier.
	Do not alter, remove, obscure, or replace it except as LICENSE permits:
	https://docs.openwebui.com/license. -->
	<title>
		{`${$WEBUI_NAME}`}
	</title>
</svelte:head>

<OnBoarding
	bind:show={onboarding}
	getStartedHandler={() => {
		onboarding = false;
		mode = $config?.features.enable_ldap ? 'ldap' : 'signup';
	}}
/>

<div class="w-full h-dvh text-white relative" id="auth-page">
	<div id="main-content" tabindex="-1" class="sr-only start-0 top-0"></div>
	<div class="w-full h-full absolute top-0 start-0 bg-base-0 dark:bg-base-1000"></div>

	<div class="w-full absolute top-0 start-0 end-0 h-8 drag-region"></div>

	{#if loaded && !onboarding}
		<div
			class="fixed inset-0 h-dvh overflow-y-auto bg-transparent w-full z-50 text-base-900 dark:text-base-100"
			id="auth-container"
		>
			<div class="flex min-h-full w-full">
				<!-- Brand panel: visible on large screens; the form column carries a compact
				     header on smaller ones. -->
				<aside
					class="relative hidden w-[44%] max-w-xl shrink-0 flex-col justify-between overflow-hidden bg-brand-obsidian px-12 py-14 text-white lg:flex"
					aria-hidden="true"
				>
					<div class="pointer-events-none absolute -end-40 -top-40 size-[34rem] rounded-full bg-brand-red/10 blur-3xl"></div>
					<div class="pointer-events-none absolute inset-y-0 start-0 w-1 bg-brand-red"></div>
					<div class="relative flex items-center gap-3">
						<HazarusLogo size={40} />
						<span class="text-lg font-semibold tracking-tight">{$WEBUI_NAME}</span>
					</div>
					<div class="relative max-w-sm">
						<p class="text-3xl font-semibold leading-snug tracking-tight">
							{$i18n.t('Your AI workspace, under your control.')}
						</p>
						<p class="mt-4 text-sm leading-relaxed text-zinc-400">
							{$i18n.t(
								'Agents, knowledge bases, and automation in one self-hosted environment — with organizations, billing, and access controls built in.'
							)}
						</p>
					</div>
					<p class="relative text-xs text-zinc-500">{$WEBUI_NAME}</p>
				</aside>

				<div class="flex w-full min-w-0 flex-1 flex-col p-6">
					<div class="mx-auto flex w-full max-w-sm flex-1 flex-col">
						<div class="mb-8 flex items-center gap-2.5 lg:hidden">
							<HazarusLogo size={28} />
							<span class="text-base font-semibold tracking-tight text-base-900 dark:text-base-100"
								>{$WEBUI_NAME}</span
							>
						</div>
				{#if mfaChallenge}
					<div class="my-auto mx-auto w-full sm:max-w-xs shrink-0">
						<MfaChallengeForm
							challenge={mfaChallenge}
							onComplete={setSessionUser}
							onCancel={() => {
								mfaChallenge = null;
								window.location.href = '/auth?state=logout&form=signin';
							}}
						/>
					</div>
				{:else if pendingApproval}
					<p class="my-auto text-center text-xs text-base-600 dark:text-base-400">
						{$i18n.t('Your account is awaiting administrator approval.')}
					</p>
				{:else if verifyPending}
					<div class="verify-pending my-auto flex w-full max-w-sm flex-col items-center px-6 text-center">
						<div class="verify-emblem" aria-hidden="true">
							<span class="verify-glow"></span>
							<svg class="verify-ring" viewBox="0 0 96 96" fill="none">
								<circle
									cx="48"
									cy="48"
									r="44"
									class="verify-ring-track"
									stroke-width="3"
								/>
								<circle
									cx="48"
									cy="48"
									r="44"
									class="verify-ring-arc"
									stroke-width="3"
									stroke-linecap="round"
									transform="rotate(-90 48 48)"
								/>
							</svg>
							<div class="verify-mail">
								<svg
									xmlns="http://www.w3.org/2000/svg"
									viewBox="0 0 24 24"
									fill="none"
									stroke="currentColor"
									stroke-width="1.6"
									stroke-linecap="round"
									stroke-linejoin="round"
									class="size-7"
								>
									<rect x="2.5" y="4.5" width="19" height="15" rx="3" />
									<path d="m3 6.5 9 6.5 9-6.5" />
								</svg>
							</div>
							<span class="verify-check">
								<svg
									xmlns="http://www.w3.org/2000/svg"
									viewBox="0 0 24 24"
									fill="none"
									stroke="currentColor"
									stroke-width="3.5"
									stroke-linecap="round"
									stroke-linejoin="round"
									class="size-3.5"
								>
									<path d="M4.5 12.5l5 5L19.5 7" />
								</svg>
							</span>
						</div>

						<h1 class="verify-title mt-6 text-xl font-semibold tracking-tight">
							{$i18n.t('Check your inbox')}
						</h1>
						<p class="verify-email-line mt-2 text-[0.9375rem] font-medium break-all">
							{email}
						</p>
						<p class="mt-1.5 text-sm text-base-500 dark:text-base-400">
							{$i18n.t('We sent a verification link to this address.')}
						</p>

						<ol class="verify-steps mt-6 flex flex-col gap-2.5 text-start">
							<li>
								<span class="verify-step-num">1</span>
								{$i18n.t('Open the email from Hazarus')}
							</li>
							<li>
								<span class="verify-step-num">2</span>
								{$i18n.t('Click the verification link')}
							</li>
							<li>
								<span class="verify-step-num">3</span>
								{$i18n.t('Sign in to your account')}
							</li>
						</ol>

						<p class="verify-note mt-5 flex items-center justify-center gap-1.5 text-xs text-base-400 dark:text-base-500">
							<svg
								xmlns="http://www.w3.org/2000/svg"
								viewBox="0 0 20 20"
								fill="currentColor"
								class="size-3.5"
								aria-hidden="true"
							>
								<path
									fill-rule="evenodd"
									d="M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16Zm.75-13a.75.75 0 0 0-1.5 0v5c0 .414.336.75.75.75h4a.75.75 0 0 0 0-1.5h-3.25V5Z"
									clip-rule="evenodd"
								/>
							</svg>
							{$i18n.t('The link expires in 24 hours — unverified accounts are removed.')}
						</p>

						<button class="verify-cta mt-6 {primaryButtonClass}" type="button" on:click={goToSignIn}>
							{$i18n.t('Back to sign in')}
						</button>
					</div>
				{:else if ($config?.features.auth_trusted_header ?? false) || $config?.features.auth === false}
					{#if signInError}
						<p
							role="alert"
							class="my-auto mx-auto max-w-md text-center text-xs text-red-600 dark:text-red-400"
						>
							{signInError}
						</p>
					{:else}
						<div
							class="my-auto flex items-center justify-center gap-2 text-xs text-base-600 dark:text-base-400"
						>
							{$i18n.t('Signing in to {{WEBUI_NAME}}', { WEBUI_NAME: $WEBUI_NAME })}
							<Spinner className="size-3" />
						</div>
					{/if}
				{:else}
					<div class="my-auto flex flex-col justify-center items-center">
						<div
							id="auth-login-card"
							class="auth-card my-auto w-full max-w-sm rounded-3xl border border-base-200 bg-base-0 p-6 shadow-sm dark:border-base-800 dark:bg-base-900 sm:max-w-[400px] sm:p-8"
						>
							{#if $config?.metadata?.auth_logo_position !== 'top-right'}
								<div class="mb-6 flex justify-center">
									<!-- LICENSE covers this Hazarus sign-in logo.
									Do not alter, remove, obscure, or replace it except as LICENSE permits:
									https://docs.openwebui.com/license. -->
									<img
										id="logo"
										crossorigin="anonymous"
										src="{WEBUI_BASE_URL}/static/favicon.png"
										class="size-12 rounded-full"
										alt="{$WEBUI_NAME} logo"
									/>
								</div>
							{/if}
							{#if verifyState !== 'idle'}
								<div class="flex flex-col items-center text-center">
									{#if verifyState === 'pending'}
										<Spinner className="my-6 size-6" />
										<p class="text-sm text-base-500 dark:text-base-400">
											{$i18n.t('Verifying your email...')}
										</p>
									{:else if verifyState === 'success'}
										<div
											class="mb-5 flex size-12 items-center justify-center rounded-full bg-green-100 text-green-600 dark:bg-green-500/10 dark:text-green-400"
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 20 20"
												fill="currentColor"
												class="size-6"
												aria-hidden="true"
											>
												<path
													fill-rule="evenodd"
													d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.25 7.5a1 1 0 0 1-1.42.006l-3.25-3.375a1 1 0 1 1 1.44-1.386l2.12 2.2 6.55-6.77a1 1 0 0 1 1.414-.006Z"
													clip-rule="evenodd"
												/>
											</svg>
										</div>
										<h1 class="text-xl font-semibold tracking-tight">
											{$i18n.t('Email verified')}
										</h1>
										<p class="mt-2 text-sm text-base-500 dark:text-base-400">
											{$i18n.t('Your email address has been verified. You can now sign in.')}
										</p>
										<button class="mt-6 {primaryButtonClass}" type="button" on:click={goToSignIn}>
											{$i18n.t('Sign in')}
										</button>
									{:else}
										<div
											class="mb-5 flex size-12 items-center justify-center rounded-full bg-red-100 text-red-600 dark:bg-red-500/10 dark:text-red-400"
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 20 20"
												fill="currentColor"
												class="size-6"
												aria-hidden="true"
											>
												<path
													fill-rule="evenodd"
													d="M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16ZM8.28 7.22a.75.75 0 0 0-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 1 0 1.06 1.06L10 11.06l1.72 1.72a.75.75 0 1 0 1.06-1.06L11.06 10l1.72-1.72a.75.75 0 0 0-1.06-1.06L10 8.94 8.28 7.22Z"
													clip-rule="evenodd"
												/>
											</svg>
										</div>
										<h1 class="text-xl font-semibold tracking-tight">
											{$i18n.t('Verification failed')}
										</h1>
										<p class="mt-2 text-sm text-base-500 dark:text-base-400">
											{verifyError ||
												$i18n.t('This verification link is invalid or has expired.')}
										</p>
										<button class="mt-6 {primaryButtonClass}" type="button" on:click={goToSignIn}>
											{$i18n.t('Back to sign in')}
										</button>
									{/if}
								</div>
							{:else if mode === 'forgot'}
								{#if forgotSent}
									<div class="flex flex-col items-center text-center">
										<div
											class="mb-5 flex size-12 items-center justify-center rounded-full bg-green-100 text-green-600 dark:bg-green-500/10 dark:text-green-400"
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 20 20"
												fill="currentColor"
												class="size-6"
												aria-hidden="true"
											>
												<path
													fill-rule="evenodd"
													d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.25 7.5a1 1 0 0 1-1.42.006l-3.25-3.375a1 1 0 1 1 1.44-1.386l2.12 2.2 6.55-6.77a1 1 0 0 1 1.414-.006Z"
													clip-rule="evenodd"
												/>
											</svg>
										</div>
										<h1 class="text-xl font-semibold tracking-tight">
											{$i18n.t('Check your email')}
										</h1>
										<p class="mt-2 text-sm text-base-500 dark:text-base-400">
											{$i18n.t('If an account exists for')}
											<span class="font-medium text-base-700 dark:text-base-200">{email}</span>
											{$i18n.t(', we sent a password reset link.')}
										</p>
										<p class="mt-1.5 text-xs text-base-400 dark:text-base-500">
											{$i18n.t('Didn’t get it? Check your spam or junk folder.')}
										</p>
										{#if devResetUrl}
											<div
												class="mt-4 w-full rounded-lg border border-amber-300 bg-amber-50 p-3 text-left dark:border-amber-500/40 dark:bg-amber-500/10"
											>
												<p class="text-xs font-medium text-amber-800 dark:text-amber-300">
													{$i18n.t('Development mode — no SMTP configured. Reset link:')}
												</p>
												<a
													href={devResetUrl}
													class="mt-1 block break-all text-xs text-blue-600 underline dark:text-blue-400"
													>{devResetUrl}</a
												>
											</div>
										{/if}
										<div class="mt-6 flex items-center justify-center gap-4">
											<button
												class="{linkClass} font-medium"
												type="button"
												on:click={resendResetEmail}
												disabled={resendCooldown > 0 || resending}
											>
												{#if resending}
													{$i18n.t('Sending...')}
												{:else if resendCooldown > 0}
													{$i18n.t('Resend email ({{seconds}}s)', { seconds: resendCooldown })}
												{:else}
													{$i18n.t('Resend email')}
												{/if}
											</button>
											<button
												class="{linkClass} font-medium"
												type="button"
												on:click={goToSignIn}>{$i18n.t('Back to sign in')}</button
											>
										</div>
									</div>
								{:else}
									<form
										class="auth-step flex flex-col"
										on:submit={(e) => {
											e.preventDefault();
											submitHandler();
										}}
									>
										<h1 class="text-xl font-semibold tracking-tight">
											{$i18n.t('Reset your password')}
										</h1>
										<p class="mt-1.5 text-sm text-base-500 dark:text-base-400">
											{$i18n.t('Enter your email and we will send you a reset link.')}
										</p>
										<div class="mt-6">
											<label for="forgot-email" class={labelClass}>{$i18n.t('Email')}</label>
											<input
												bind:value={email}
												type="text"
												inputmode="email"
												autocapitalize="off"
												autocorrect="off"
												spellcheck="false"
												id="forgot-email"
												class={inputClass}
												autocomplete="email"
												name="email"
												placeholder={$i18n.t('Enter Your Email')}
												required
											/>
										</div>
										<button
											class="mt-5 {primaryButtonClass}"
											type="submit"
											aria-disabled={submitting}
											disabled={!isEmailValid}
										>
											{#if submitting}
												{$i18n.t('Sending...')}
												<Spinner className="size-4" />
											{:else}
												{$i18n.t('Send reset link')}
											{/if}
										</button>
										<div class="mt-4 text-center">
											<button
												class="{linkClass} font-medium"
												type="button"
												on:click={goToSignIn}>{$i18n.t('Back to sign in')}</button
											>
										</div>
									</form>
								{/if}
							{:else if mode === 'reset'}
								{#if resetDone}
									<div class="flex flex-col items-center text-center">
										<div
											class="mb-5 flex size-12 items-center justify-center rounded-full bg-green-100 text-green-600 dark:bg-green-500/10 dark:text-green-400"
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 20 20"
												fill="currentColor"
												class="size-6"
												aria-hidden="true"
											>
												<path
													fill-rule="evenodd"
													d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.25 7.5a1 1 0 0 1-1.42.006l-3.25-3.375a1 1 0 1 1 1.44-1.386l2.12 2.2 6.55-6.77a1 1 0 0 1 1.414-.006Z"
													clip-rule="evenodd"
												/>
											</svg>
										</div>
										<h1 class="text-xl font-semibold tracking-tight">
											{$i18n.t('Password updated')}
										</h1>
										<p class="mt-2 text-sm text-base-500 dark:text-base-400">
											{$i18n.t('Your password has been changed. You can now sign in.')}
										</p>
										<button class="mt-6 {primaryButtonClass}" type="button" on:click={goToSignIn}>
											{$i18n.t('Sign in')}
										</button>
									</div>
								{:else}
									<form
										class="auth-step flex flex-col"
										on:submit={(e) => {
											e.preventDefault();
											submitHandler();
										}}
									>
										<h1 class="text-xl font-semibold tracking-tight">
											{$i18n.t('Choose a new password')}
										</h1>
										<p class="mt-1.5 text-sm text-base-500 dark:text-base-400">
											{$i18n.t('Enter a new password for your account.')}
										</p>
										<div class="mt-6 flex flex-col gap-4">
											<div>
												<label for="new-password" class={labelClass}
													>{$i18n.t('New password')}</label
												>
												<SensitiveInput
													variant="plain"
													bind:value={password}
													type="password"
													id="new-password"
													placeholder={$i18n.t('Enter new password')}
													autocomplete="new-password"
													name="new-password"
													outerClassName={passwordFieldClass}
													class={passwordInputTextClass}
													showButtonClassName={passwordButtonClass}
													screenReader={false}
													required
												/>
											</div>
											{#if passwordValidation}
												{#if showPasswordChecklist}
													<ul class="-mt-2 flex flex-col gap-1">
														{#each passwordRules as rule (rule.label)}
															<li
																class="flex items-center gap-1.5 text-xs transition-colors {password &&
																rule.test(password)
																? 'text-green-600 dark:text-green-400'
																: 'text-base-400 dark:text-base-500'}"
															>
																{#if password && rule.test(password)}
																	<svg
																		xmlns="http://www.w3.org/2000/svg"
																		viewBox="0 0 20 20"
																		fill="currentColor"
																		class="size-3.5"
																		aria-hidden="true"
																	>
																		<path
																			fill-rule="evenodd"
																			d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.25 7.5a1 1 0 0 1-1.42.006l-3.25-3.375a1 1 0 1 1 1.44-1.386l2.12 2.2 6.55-6.77a1 1 0 0 1 1.414-.006Z"
																			clip-rule="evenodd"
																		/>
																	</svg>
																{:else}
																	<span
																		class="inline-block size-3.5 rounded-full border border-current"
																		aria-hidden="true"
																	></span>
																{/if}
																{$i18n.t(rule.label)}
															</li>
														{/each}
													</ul>
												{:else}
													<p class="-mt-2 text-xs text-base-400 dark:text-base-500">
														{passwordHintText ?? $i18n.t('Password does not meet the requirements.')}
													</p>
												{/if}
											{/if}
											<div>
												<label for="confirm-new-password" class={labelClass}
													>{$i18n.t('Confirm password')}</label
												>
												<SensitiveInput
													variant="plain"
													bind:value={confirmPassword}
													type="password"
													id="confirm-new-password"
													placeholder={$i18n.t('Confirm your new password')}
													autocomplete="new-password"
													name="confirm-new-password"
													outerClassName={passwordFieldClass}
													class={passwordInputTextClass}
													showButtonClassName={passwordButtonClass}
													screenReader={false}
													required
												/>
											</div>
										</div>
										<button
											class="mt-5 {primaryButtonClass}"
											type="submit"
											aria-disabled={submitting}
											disabled={!password}
										>
											{$i18n.t('Reset password')}
											{#if submitting}
												<Spinner className="size-4" />
											{/if}
										</button>
									</form>
								{/if}
							{:else}
								{#key `${mode}-${authStep}`}
								<form
									class="auth-step flex flex-col"
									on:submit={(e) => {
										e.preventDefault();
										submitHandler();
									}}
								>
									{#if authStep === 'email' && mode !== 'ldap'}
										<div class="text-center">
											<h1 class="text-xl font-semibold tracking-tight">
												{#if $config?.onboarding ?? false}
													{$i18n.t(`Get started with {{WEBUI_NAME}}`, { WEBUI_NAME: $WEBUI_NAME })}
												{:else if mode === 'signup'}
													{$i18n.t('Create your account')}
												{:else}
													{$i18n.t('Log in or sign up')}
												{/if}
											</h1>

											{#if $config?.onboarding ?? false}
												<p class="mt-1.5 text-sm text-base-500 dark:text-base-400">
													{$WEBUI_NAME}
													{$i18n.t(
														'does not make any external connections, and your data stays securely on your locally hosted server.'
													)}
												</p>
											{:else}
												<p class="mt-1.5 text-sm text-base-500 dark:text-base-400">
													{mode === 'signup'
														? $i18n.t('Enter your email to get started.')
														: $i18n.t(
																"You'll get smarter responses and can upload files, images, and more."
															)}
												</p>
											{/if}
										</div>

										{#if $config?.features.enable_login_form || $config?.features.enable_ldap || form}
											<div class="mt-6">
												<label for="email" class={labelClass}>{$i18n.t('Email address')}</label>
												<input
													bind:value={email}
													type="text"
													inputmode="email"
													autocapitalize="off"
													autocorrect="off"
													spellcheck="false"
													id="email"
													class={inputClass}
													autocomplete="email"
													name="email"
													placeholder={$i18n.t('Enter Your Email')}
													required
												/>
											</div>

											<button
												class="mt-5 {primaryButtonClass}"
												type="submit"
												aria-disabled={submitting}
												disabled={!isEmailValid}
											>
												{$i18n.t('Continue')}

												{#if submitting}
													<Spinner className="size-4" />
												{/if}
											</button>
										{/if}
									{:else if mode === 'ldap'}
										<div>
											<h1 class="text-xl font-semibold tracking-tight">
												{$i18n.t(`Sign in to {{WEBUI_NAME}} with LDAP`, { WEBUI_NAME: $WEBUI_NAME })}
											</h1>
										</div>

										{#if $config?.features.enable_login_form || $config?.features.enable_ldap || form}
											<div class="mt-6 flex flex-col gap-4">
												<div>
													<label for="username" class={labelClass}>{$i18n.t('Username')}</label>
													<input
														bind:value={ldapUsername}
														type="text"
														class={inputClass}
														autocomplete="username"
														name="username"
														id="username"
														placeholder={$i18n.t('Enter Your Username')}
														required
													/>
												</div>
												<div>
													<label for="ldap-password" class={labelClass}>{$i18n.t('Password')}</label>
													<SensitiveInput
														variant="plain"
														bind:value={password}
														type="password"
														id="ldap-password"
														placeholder={$i18n.t('Enter Your Password')}
														autocomplete="current-password"
														name="password"
														outerClassName={passwordFieldClass}
														class={passwordInputTextClass}
														showButtonClassName={passwordButtonClass}
														screenReader={false}
														required
													/>
												</div>
											</div>

											<button
												class="mt-5 {primaryButtonClass}"
												type="submit"
												aria-disabled={submitting}
												disabled={!ldapUsername || !password}
											>
												{$i18n.t('Authenticate')}

												{#if submitting}
													<Spinner className="size-4" />
												{/if}
											</button>
										{/if}
									{:else if mode === 'signin'}
										<button
											class="-ms-2 mb-4 flex items-center gap-1.5 text-sm text-base-500 transition-colors hover:text-base-800 dark:text-base-400 dark:hover:text-base-200"
											type="button"
											on:click={backToEmail}
											aria-label={$i18n.t('Back')}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 20 20"
												fill="currentColor"
												class="size-4"
												aria-hidden="true"
											>
												<path
													fill-rule="evenodd"
													d="M17 10a.75.75 0 0 1-.75.75H5.612l4.158 3.96a.75.75 0 1 1-1.04 1.08l-5.5-5.25a.75.75 0 0 1 0-1.08l5.5-5.25a.75.75 0 1 1 1.04 1.08L5.612 9.25H16.25A.75.75 0 0 1 17 10Z"
													clip-rule="evenodd"
												/>
											</svg>
											{$i18n.t('Back')}
										</button>
										<div class="text-center">
											<h1 class="text-xl font-semibold tracking-tight">
												{$i18n.t('Enter your password')}
											</h1>
											<p class="mt-1.5 text-sm text-base-500 dark:text-base-400">{email}</p>
										</div>

										{#if $config?.features.enable_login_form || $config?.features.enable_ldap || form}
											<div class="mt-6">
												<label for="password" class={labelClass}>{$i18n.t('Password')}</label>
												<SensitiveInput
													variant="plain"
													bind:value={password}
													type="password"
													id="password"
													placeholder={$i18n.t('Enter Your Password')}
													autocomplete="current-password"
													name="password"
													outerClassName={passwordFieldClass}
													class={passwordInputTextClass}
													showButtonClassName={passwordButtonClass}
													screenReader={false}
													required
												/>
											</div>

											{#if turnstileSiteKey}
												<Turnstile bind:this={turnstile} sitekey={turnstileSiteKey} bind:token={turnstileToken} />
											{/if}

											<button
												class="mt-5 {primaryButtonClass}"
												type="submit"
												aria-disabled={submitting || (turnstileRequired && !turnstileToken)}
												disabled={!password || (turnstileRequired && !turnstileToken)}
											>
												{$i18n.t('Sign in')}

												{#if submitting}
													<Spinner className="size-4" />
												{/if}
											</button>

											{#if $config?.features.enable_login_form && !($config?.onboarding ?? false)}
												<div class="mt-3 text-center">
													<button
														class="{linkClass} font-medium"
														type="button"
														on:click={() => {
															mode = 'forgot';
															forgotSent = false;
															devResetUrl = '';
														}}>{$i18n.t('Forgot password?')}</button
													>
												</div>
											{/if}

											{#if signInError}
												<p role="alert" class="mt-3 text-center text-sm text-red-600 dark:text-red-400">
													{signInError}
												</p>
											{/if}
										{/if}
									{:else}
										<button
											class="-ms-2 mb-4 flex items-center gap-1.5 text-sm text-base-500 transition-colors hover:text-base-800 dark:text-base-400 dark:hover:text-base-200"
											type="button"
											on:click={backToEmail}
											aria-label={$i18n.t('Back')}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 20 20"
												fill="currentColor"
												class="size-4"
												aria-hidden="true"
											>
												<path
													fill-rule="evenodd"
													d="M17 10a.75.75 0 0 1-.75.75H5.612l4.158 3.96a.75.75 0 1 1-1.04 1.08l-5.5-5.25a.75.75 0 0 1 0-1.08l5.5-5.25a.75.75 0 1 1 1.04 1.08L5.612 9.25H16.25A.75.75 0 0 1 17 10Z"
													clip-rule="evenodd"
												/>
											</svg>
											{$i18n.t('Back')}
										</button>
										<div>
											<h1 class="text-xl font-semibold tracking-tight">
												{($config?.onboarding ?? false)
													? $i18n.t(`Get started with {{WEBUI_NAME}}`, { WEBUI_NAME: $WEBUI_NAME })
													: $i18n.t('Create your account')}
											</h1>
										</div>

										{#if $config?.features.enable_login_form || $config?.features.enable_ldap || form}
											<div class="mt-6 flex flex-col gap-4">
												<div>
													<label for="name" class={labelClass}>{$i18n.t('Name')}</label>
													<input
														bind:value={name}
														type="text"
														id="name"
														class={inputClass}
														autocomplete="name"
														placeholder={$i18n.t('Enter Your Full Name')}
														required
													/>
												</div>
												<div>
													<label for="signup-password" class={labelClass}>{$i18n.t('Password')}</label>
													<SensitiveInput
														variant="plain"
														bind:value={password}
														type="password"
														id="signup-password"
														placeholder={$i18n.t('Enter Your Password')}
														autocomplete="new-password"
														name="password"
														outerClassName={passwordFieldClass}
														class={passwordInputTextClass}
														showButtonClassName={passwordButtonClass}
														screenReader={false}
														required
													/>
												</div>
												{#if passwordValidation}
													{#if showPasswordChecklist}
														<ul class="-mt-2 flex flex-col gap-1">
															{#each passwordRules as rule (rule.label)}
																<li
																	class="flex items-center gap-1.5 text-xs transition-colors {password &&
																		rule.test(password)
																		? 'text-green-600 dark:text-green-400'
																		: 'text-base-400 dark:text-base-500'}"
																>
																	{#if password && rule.test(password)}
																		<svg
																			xmlns="http://www.w3.org/2000/svg"
																			viewBox="0 0 20 20"
																			fill="currentColor"
																			class="size-3.5"
																			aria-hidden="true"
																		>
																			<path
																				fill-rule="evenodd"
																				d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.25 7.5a1 1 0 0 1-1.42.006l-3.25-3.375a1 1 0 1 1 1.44-1.386l2.12 2.2 6.55-6.77a1 1 0 0 1 1.414-.006Z"
																				clip-rule="evenodd"
																			/>
																		</svg>
																	{:else}
																		<span
																			class="inline-block size-3.5 rounded-full border border-current"
																			aria-hidden="true"
																		></span>
																	{/if}
																	{$i18n.t(rule.label)}
																</li>
															{/each}
														</ul>
													{:else}
														<p class="-mt-2 text-xs text-base-400 dark:text-base-500">
															{passwordHintText ?? $i18n.t('Password does not meet the requirements.')}
														</p>
													{/if}
												{/if}
												{#if $config?.features?.enable_signup_password_confirmation}
													<div>
														<label for="confirm-password" class={labelClass}
															>{$i18n.t('Confirm Password')}</label
														>
														<SensitiveInput
															variant="plain"
															bind:value={confirmPassword}
															type="password"
															id="confirm-password"
															placeholder={$i18n.t('Confirm Your Password')}
															autocomplete="new-password"
															name="confirm-password"
															outerClassName={passwordFieldClass}
															class={passwordInputTextClass}
															showButtonClassName={passwordButtonClass}
															screenReader={false}
															required
														/>
													</div>
												{/if}
											</div>

											{#if turnstileSiteKey}
												<Turnstile bind:this={turnstile} sitekey={turnstileSiteKey} bind:token={turnstileToken} />
											{/if}

											<button
												class="mt-5 {primaryButtonClass}"
												type="submit"
												aria-disabled={submitting || (turnstileRequired && !turnstileToken)}
												disabled={!name ||
													!password ||
													($config?.features?.enable_signup_password_confirmation &&
														password !== confirmPassword) ||
													(turnstileRequired && !turnstileToken)}
											>
												{#if mode === 'ldap'}
													{$i18n.t('Authenticate')}
												{:else if mode === 'signin'}
													{$i18n.t('Sign in')}
												{:else if $config?.onboarding ?? false}
													{$i18n.t('Create Admin Account')}
												{:else}
													{$i18n.t('Create Account')}
												{/if}

												{#if submitting}
													<Spinner className="size-4" />
												{/if}
											</button>
										{/if}
									{/if}
								</form>
								{/key}
							{/if}

							{#if (mode === 'ldap' || authStep === 'email') && mode !== 'forgot' && mode !== 'reset' && Object.keys($config?.oauth?.providers ?? {}).length > 0}
								{#if $config?.features.enable_login_form || $config?.features.enable_ldap || form}
									<div
										class="my-4 flex items-center gap-3 text-[0.6875rem] text-base-600 dark:text-base-500"
									>
										<hr class="flex-1 h-px border-0 bg-base-100/50 dark:bg-base-0/[0.04]" />
										{$i18n.t('or')}
										<hr class="flex-1 h-px border-0 bg-base-100/50 dark:bg-base-0/[0.04]" />
									</div>
								{:else}
									<div class="mt-5"></div>
								{/if}
								<div class="flex flex-col gap-1.5">
									{#if $config?.oauth?.providers?.google}
										<button
											class={secondaryButtonClass}
											on:click={() => {
												window.location.href = `${WEBUI_BASE_URL}/oauth/google/login`;
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 48 48"
												class="size-4 shrink-0"
												aria-hidden="true"
											>
												<path
													fill="#EA4335"
													d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"
												/><path
													fill="#4285F4"
													d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"
												/><path
													fill="#FBBC05"
													d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"
												/><path
													fill="#34A853"
													d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"
												/><path fill="none" d="M0 0h48v48H0z" />
											</svg>
											<span>{$i18n.t('Continue with {{provider}}', { provider: 'Google' })}</span>
										</button>
									{/if}
									{#if $config?.oauth?.providers?.microsoft}
										<button
											class={secondaryButtonClass}
											on:click={() => {
												window.location.href = `${WEBUI_BASE_URL}/oauth/microsoft/login`;
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 21 21"
												class="size-4 shrink-0"
												aria-hidden="true"
											>
												<rect x="1" y="1" width="9" height="9" fill="#f25022" /><rect
													x="1"
													y="11"
													width="9"
													height="9"
													fill="#00a4ef"
												/><rect x="11" y="1" width="9" height="9" fill="#7fba00" /><rect
													x="11"
													y="11"
													width="9"
													height="9"
													fill="#ffb900"
												/>
											</svg>
											<span>{$i18n.t('Continue with {{provider}}', { provider: 'Microsoft' })}</span
											>
										</button>
									{/if}
									{#if $config?.oauth?.providers?.github}
										<button
											class={secondaryButtonClass}
											on:click={() => {
												window.location.href = `${WEBUI_BASE_URL}/oauth/github/login`;
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												viewBox="0 0 24 24"
												class="size-4 shrink-0"
												aria-hidden="true"
											>
												<path
													fill="currentColor"
													d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.92 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57C20.565 21.795 24 17.31 24 12c0-6.63-5.37-12-12-12z"
												/>
											</svg>
											<span>{$i18n.t('Continue with {{provider}}', { provider: 'GitHub' })}</span>
										</button>
									{/if}
									{#if $config?.oauth?.providers?.oidc}
										<button
											class={secondaryButtonClass}
											on:click={() => {
												window.location.href = `${WEBUI_BASE_URL}/oauth/oidc/login`;
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												fill="none"
												viewBox="0 0 24 24"
												stroke-width="1.5"
												stroke="currentColor"
												class="size-4 shrink-0"
												aria-hidden="true"
											>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													d="M15.75 5.25a3 3 0 0 1 3 3m3 0a6 6 0 0 1-7.029 5.912c-.563-.097-1.159.026-1.563.43L10.5 17.25H8.25v2.25H6v2.25H2.25v-2.818c0-.597.237-1.17.659-1.591l6.499-6.499c.404-.404.527-1 .43-1.563A6 6 0 1 1 21.75 8.25Z"
												/>
											</svg>

											<span
												>{$i18n.t('Continue with {{provider}}', {
													provider: $config?.oauth?.providers?.oidc ?? 'SSO'
												})}</span
											>
										</button>
									{/if}
									{#if $config?.oauth?.providers?.saml}
										<button
											class={secondaryButtonClass}
											on:click={() => {
												window.location.href = `${WEBUI_BASE_URL}/oauth/saml/login`;
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												fill="none"
												viewBox="0 0 24 24"
												stroke-width="1.5"
												stroke="currentColor"
												class="size-4 shrink-0"
												aria-hidden="true"
											>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													d="M15.75 5.25a3 3 0 0 1 3 3m3 0a6 6 0 0 1-7.029 5.912c-.563-.097-1.159.026-1.563.43L10.5 17.25H8.25v2.25H6v2.25H2.25v-2.818c0-.597.237-1.17.659-1.591l6.499-6.499c.404-.404.527-1 .43-1.563A6 6 0 1 1 21.75 8.25Z"
												/>
											</svg>

											<span
												>{$i18n.t('Continue with {{provider}}', {
													provider: $config?.oauth?.providers?.saml ?? 'SSO'
												})}</span
											>
										</button>
									{/if}
									{#if $config?.oauth?.providers?.feishu}
										<button
											class={secondaryButtonClass}
											on:click={() => {
												window.location.href = `${WEBUI_BASE_URL}/oauth/feishu/login`;
											}}
										>
											<span>{$i18n.t('Continue with {{provider}}', { provider: 'Feishu' })}</span>
										</button>
									{/if}
								</div>
							{/if}

							{#if authStep === 'email' && mode !== 'forgot' && mode !== 'reset'}
								<div
									class="mt-4 flex flex-col items-center gap-1.5 text-[0.6875rem] text-base-600 dark:text-base-400"
								>
								{#if ($config?.features.enable_login_form || $config?.features.enable_ldap || form) && mode !== 'ldap' && $config?.features.enable_signup && !($config?.onboarding ?? false)}
									<div>
										{mode === 'signin'
											? $i18n.t("Don't have an account?")
											: $i18n.t('Already have an account?')}
										<button
											class="{linkClass} font-medium"
											type="button"
											on:click={() => {
												mode = mode === 'signin' ? 'signup' : 'signin';
												authStep = 'email';
												signInError = '';
											}}
										>
											{mode === 'signin' ? $i18n.t('Sign up') : $i18n.t('Sign in')}
										</button>
									</div>
								{/if}

								{#if $config?.features.enable_ldap && $config?.features.enable_login_form}
									<button
										class={linkClass}
										type="button"
										on:click={() => {
											if (mode === 'ldap')
												mode = ($config?.onboarding ?? false) ? 'signup' : 'signin';
											else mode = 'ldap';
										}}
									>
										{mode === 'ldap'
											? $i18n.t('Continue with Email')
											: $i18n.t('Continue with LDAP')}
									</button>
								{/if}
							</div>
							{/if}
						</div>
						{#if $config?.metadata?.login_footer}
							<div class="max-w-3xl mx-auto text-center">
								<div class="mt-2 text-[0.6875rem] text-base-600 dark:text-base-400 marked">
									<!-- eslint-disable-next-line svelte/no-at-html-tags -- sanitized via DOMPurify -->
									{@html DOMPurify.sanitize(
										marked($config?.metadata?.login_footer, { async: false })
									)}
								</div>
							</div>
						{/if}
						{#if $config?.legal_links?.terms_url || $config?.legal_links?.privacy_url}
							<div
								class="mt-6 flex items-center justify-center gap-3 text-xs text-base-500 dark:text-base-400"
							>
								{#if $config?.legal_links?.terms_url}
									<a
										href={$config.legal_links.terms_url}
										target="_blank"
										rel="noopener noreferrer"
										class="transition-colors hover:text-base-800 dark:hover:text-base-200"
										>{$i18n.t('Terms of Use')}</a
									>
								{/if}
								{#if $config?.legal_links?.terms_url && $config?.legal_links?.privacy_url}
									<span aria-hidden="true">·</span>
								{/if}
								{#if $config?.legal_links?.privacy_url}
									<a
										href={$config.legal_links.privacy_url}
										target="_blank"
										rel="noopener noreferrer"
										class="transition-colors hover:text-base-800 dark:hover:text-base-200"
										>{$i18n.t('Privacy Policy')}</a
									>
								{/if}
							</div>
						{/if}
					</div>
				{/if}
						</div>
					</div>
				</div>
		</div>

		{#if $config?.metadata?.auth_logo_position === 'top-right'}
			<div
				class="fixed top-0 m-10 z-50"
				class:start-0={!$config?.metadata?.auth_logo_position}
				class:end-0={$config?.metadata?.auth_logo_position === 'top-right'}
			>
				<div class="flex space-x-2">
					<div class=" self-center">
						<!-- LICENSE covers this Hazarus sign-in logo.
						Do not alter, remove, obscure, or replace it except as LICENSE permits:
						https://docs.openwebui.com/license. -->
						<img
							id="logo"
							crossorigin="anonymous"
							src="{WEBUI_BASE_URL}/static/favicon.png"
							class=" w-6 rounded-full"
							alt=""
						/>
					</div>
				</div>
			</div>
		{/if}
	{/if}
</div>

<style>
	.auth-card {
		animation: auth-card-in 0.4s cubic-bezier(0.21, 1.02, 0.73, 1) both;
	}

	@keyframes auth-card-in {
		from {
			opacity: 0;
			transform: translateY(12px) scale(0.98);
		}
		to {
			opacity: 1;
			transform: translateY(0) scale(1);
		}
	}

	.auth-step {
		animation: auth-step-in 0.3s cubic-bezier(0.21, 1.02, 0.73, 1) both;
	}

	@keyframes auth-step-in {
		from {
			opacity: 0;
			transform: translateY(8px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.auth-card,
		.auth-step {
			animation: none;
		}
	}

	/* --- Verify-email pending state ---------------------------------- */

	.verify-pending {
		animation: auth-step-in 0.35s cubic-bezier(0.21, 1.02, 0.73, 1) both;
	}

	.verify-emblem {
		position: relative;
		width: 6rem;
		height: 6rem;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.verify-glow {
		position: absolute;
		inset: -18%;
		border-radius: 9999px;
		background: radial-gradient(
			closest-side,
			rgba(220, 38, 38, 0.16),
			rgba(220, 38, 38, 0)
		);
		animation: verify-glow 2.8s ease-in-out infinite;
	}

	.verify-ring {
		position: absolute;
		inset: 0;
		overflow: visible;
	}

	.verify-ring-track {
		stroke: rgb(15 23 42 / 0.08);
	}

	:global(.dark) .verify-ring-track {
		stroke: rgb(255 255 255 / 0.08);
	}

	.verify-ring-arc {
		stroke: #dc2626;
		stroke-dasharray: 276.5;
		stroke-dashoffset: 276.5;
		animation: verify-ring-draw 1.1s cubic-bezier(0.65, 0, 0.35, 1) 0.15s forwards;
	}

	.verify-mail {
		position: relative;
		color: rgb(15 23 42 / 0.65);
		animation:
			verify-mail-in 0.5s cubic-bezier(0.21, 1.02, 0.73, 1) 0.25s both,
			verify-mail-float 3.2s ease-in-out 1.4s infinite;
	}

	:global(.dark) .verify-mail {
		color: rgb(255 255 255 / 0.7);
	}

	.verify-check {
		position: absolute;
		right: 4%;
		bottom: 6%;
		display: flex;
		width: 1.5rem;
		height: 1.5rem;
		align-items: center;
		justify-content: center;
		border-radius: 9999px;
		background: #dc2626;
		color: #fff;
		box-shadow: 0 2px 8px rgba(220, 38, 38, 0.35);
		transform: scale(0);
		animation: verify-check-pop 0.45s cubic-bezier(0.34, 1.56, 0.64, 1) 1.05s forwards;
	}

	.verify-title {
		animation: verify-fade-up 0.4s ease-out 0.5s both;
	}

	.verify-email-line {
		color: rgb(15 23 42 / 0.85);
		animation: verify-fade-up 0.4s ease-out 0.6s both;
	}

	:global(.dark) .verify-email-line {
		color: rgb(255 255 255 / 0.9);
	}

	.verify-steps {
		width: 100%;
		max-width: 17rem;
		padding: 0.875rem 1rem;
		border-radius: 1rem;
		background: rgb(15 23 42 / 0.03);
		font-size: 0.8125rem;
		color: rgb(15 23 42 / 0.7);
	}

	:global(.dark) .verify-steps {
		background: rgb(255 255 255 / 0.04);
		color: rgb(255 255 255 / 0.65);
	}

	.verify-steps li {
		display: flex;
		align-items: center;
		gap: 0.625rem;
		animation: verify-fade-up 0.4s ease-out both;
	}

	.verify-steps li:nth-child(1) { animation-delay: 0.7s; }
	.verify-steps li:nth-child(2) { animation-delay: 0.8s; }
	.verify-steps li:nth-child(3) { animation-delay: 0.9s; }

	.verify-step-num {
		display: inline-flex;
		width: 1.25rem;
		height: 1.25rem;
		flex-shrink: 0;
		align-items: center;
		justify-content: center;
		border-radius: 9999px;
		background: #dc2626;
		color: #fff;
		font-size: 0.6875rem;
		font-weight: 600;
	}

	.verify-note {
		animation: verify-fade-up 0.4s ease-out 1s both;
	}

	.verify-cta {
		animation: verify-fade-up 0.4s ease-out 1.1s both;
	}

	@keyframes verify-ring-draw {
		to { stroke-dashoffset: 0; }
	}

	@keyframes verify-glow {
		0%, 100% { opacity: 0.55; transform: scale(0.92); }
		50% { opacity: 1; transform: scale(1.05); }
	}

	@keyframes verify-mail-in {
		from { opacity: 0; transform: translateY(10px) scale(0.85); }
		to { opacity: 1; transform: translateY(0) scale(1); }
	}

	@keyframes verify-mail-float {
		0%, 100% { transform: translateY(0); }
		50% { transform: translateY(-3px); }
	}

	@keyframes verify-check-pop {
		0% { transform: scale(0) rotate(-30deg); }
		100% { transform: scale(1) rotate(0deg); }
	}

	@keyframes verify-fade-up {
		from { opacity: 0; transform: translateY(8px); }
		to { opacity: 1; transform: translateY(0); }
	}

	@media (prefers-reduced-motion: reduce) {
		.verify-pending,
		.verify-title,
		.verify-email-line,
		.verify-steps li,
		.verify-note,
		.verify-cta {
			animation: none;
		}

		.verify-glow,
		.verify-mail,
		.verify-ring-arc,
		.verify-check {
			animation: none;
		}

		.verify-ring-arc {
			stroke-dashoffset: 0;
		}

		.verify-check {
			transform: scale(1);
		}
	}
</style>
