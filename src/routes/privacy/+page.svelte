<svelte:head>
	<title>Privacy Policy — HazarusGPT</title>
	<meta
		name="description"
		content="Privacy Policy for HazarusGPT — the self-hosted AI workspace by Softlink Solutions. Learn what data we collect, how it is used, and the controls you have."
	/>
</svelte:head>

<div class="h-full w-full overflow-y-auto bg-base-50 text-base-800 dark:bg-base-1000 dark:text-base-100">
	<header
		class="border-b border-base-200 bg-base-0/80 backdrop-blur dark:border-base-800 dark:bg-base-900/60"
	>
		<div class="mx-auto flex h-16 w-full max-w-3xl items-center px-6">
			<a href="/" class="flex items-center gap-2.5 transition hover:opacity-80">
				<img src="/static/logo.png" alt="HazarusGPT logo" class="size-8 rounded-lg" />
				<span class="text-base font-semibold tracking-tight text-base-900 dark:text-base-0"
					>HazarusGPT</span
				>
			</a>
			<nav class="ms-auto flex items-center gap-5 text-sm">
				<a
					href="/terms"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Terms of Use</a
				>
				<a
					href="/auth"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Sign in</a
				>
			</nav>
		</div>
	</header>

	<main class="mx-auto w-full max-w-3xl px-6 py-12 sm:py-16">
		<h1 class="text-3xl font-semibold tracking-tight text-base-1000 dark:text-base-0">
			Privacy Policy
		</h1>
		<p class="mt-2 text-sm text-base-500 dark:text-base-400">
			Last updated: December 2026
		</p>

		<div
			class="prose prose-neutral mt-10 max-w-none dark:prose-invert prose-headings:font-semibold prose-headings:tracking-tight prose-a:text-accent prose-a:underline-offset-4 prose-a:decoration-accent/40 hover:prose-a:decoration-accent prose-li:my-1 prose-p:my-3"
		>
			<section>
				<h2>1. Overview</h2>
				<p>
					HazarusGPT ("the Service") is a self-hosted AI workspace operated by Softlink
					Solutions ("Softlink", "we", "us", or "the operator") and deployed at
					<a href="https://hazarus.softlinksolution.org" target="_blank" rel="noopener noreferrer"
						>https://hazarus.softlinksolution.org</a
					>. Because the platform is self-hosted, your data resides in the deployment operated
					by the administrator of this instance. This Privacy Policy explains what data the
					Service processes, why, and the controls available to you.
				</p>
				<p>
					This policy should be read together with our <a href="/terms">Terms of Use</a>.
				</p>
			</section>

			<section>
				<h2>2. Information we collect</h2>
				<h3>Account information</h3>
				<ul>
					<li>Name, email address, and profile details you provide at registration;</li>
					<li>Authentication data such as password hashes (never plaintext), session tokens, and MFA settings;</li>
					<li>Role, organization/team membership, and permission grants assigned by administrators;</li>
					<li>Account status metadata (pending approval, active, suspended, deleted).</li>
				</ul>
				<h3>Content you submit</h3>
				<ul>
					<li>Chat messages, prompts, agent instructions, and AI responses;</li>
					<li>Files, documents, images, and other attachments you upload;</li>
					<li>Knowledge-base collections and indexed content you create;</li>
					<li>Notes, folders, settings, and other workspace data you generate.</li>
				</ul>
				<h3>Usage and billing metadata</h3>
				<ul>
					<li>Request counts, token usage, model selection, and feature usage for quotas and billing;</li>
					<li>Subscription, plan, invoice, and payment status information;</li>
					<li>Timestamps and technical metadata needed to operate the service.</li>
				</ul>
				<h3>Security and audit logs</h3>
				<ul>
					<li>Sign-in events, permission changes, administrative actions, and access records retained for security and accountability.</li>
				</ul>
			</section>

			<section>
				<h2>3. What we do not collect</h2>
				<ul>
					<li>
						<strong>We do not train AI models on your data.</strong> Prompts, files, and
						responses are not used to train or fine-tune machine learning models by the
						operator.
					</li>
					<li>
						We do not sell your personal data or share it with advertisers.
					</li>
					<li>
						Because the Service is self-hosted, your data stays within the deployment you
						(or your organization) operate — subject to the third-party integrations
						described below.
					</li>
				</ul>
			</section>

			<section>
				<h2>4. How we use your information</h2>
				<ul>
					<li><strong>Provide the Service</strong> — authenticate you, run chats and agents, store your content, and deliver features you use;</li>
					<li><strong>Billing and quotas</strong> — measure usage, enforce plan limits, and process subscription-related records;</li>
					<li><strong>Security and audit</strong> — detect abuse, investigate incidents, enforce access controls, and maintain accountability logs;</li>
					<li><strong>Transactional email</strong> — send account, verification, billing, and security notifications via the configured mail relay;</li>
					<li><strong>Support and operations</strong> — diagnose issues and improve reliability when you contact us.</li>
				</ul>
			</section>

			<section>
				<h2>5. OAuth and third-party sign-in</h2>
				<p>
					If you sign in with an external provider such as GitHub or Google, we receive only
					the information needed to authenticate and identify your account — typically your
					email address, display name, and profile avatar. We use this solely to create and
					link your account and to maintain your session. We do not receive your provider
					password, and the provider's own privacy policy governs the data they hold about
					you.
				</p>
			</section>

			<section>
				<h2>6. Cookies and local storage</h2>
				<p>
					The Service uses cookies and browser storage for essential functions only:
				</p>
				<ul>
					<li><strong>Session tokens</strong> — keep you signed in and secure your session;</li>
					<li><strong>UI preferences</strong> — theme, language, layout, and accessibility settings stored locally;</li>
					<li><strong>CSRF and security tokens</strong> — protect against cross-site request forgery.</li>
				</ul>
				<p>
					We do not use advertising or third-party tracking cookies. You can clear cookies
					and site data via your browser, though doing so will sign you out.
				</p>
			</section>

			<section>
				<h2>7. Third parties and data sharing</h2>
				<p>Depending on configuration, the following third parties may process data:</p>
				<ul>
					<li>
						<strong>AI model providers</strong> — prompts, attached files, and context you send
						are transmitted to the model provider serving your request. Those providers
						operate under their own privacy policies; review them before submitting
						sensitive information.
					</li>
					<li>
						<strong>Email relay (SMTP)</strong> — transactional messages are sent through the
						configured mail provider, which processes recipient addresses and message content.
					</li>
					<li>
						<strong>Infrastructure providers</strong> — if the deployment is fronted by a
						tunnel or CDN (for example, Cloudflare), that provider may process connection
						metadata such as IP addresses and request logs under its own policies.
					</li>
					<li>
						<strong>Payment processors</strong> — if paid plans are offered, billing may be
						handled by a payment provider that processes payment details directly; card
						numbers are not stored by the Service.
					</li>
				</ul>
				<p>
					We do not share your data with third parties for their own marketing purposes.
					We may disclose information where required by law or to protect the rights,
					safety, or security of users and the Service.
				</p>
			</section>

			<section>
				<h2>8. Data retention and deletion</h2>
				<ul>
					<li>
						Your content and account data are retained while your account is active and for
						a reasonable period afterward, unless your administrator configures different
						retention rules.
					</li>
					<li>
						When an account is deleted, personal identifiers are tombstoned or removed while
						audit and security logs may be retained in anonymized form as required for
						compliance and abuse prevention.
					</li>
					<li>
						You may delete individual chats, files, or knowledge bases at any time through
						the Service.
					</li>
				</ul>
			</section>

			<section>
				<h2>9. Security measures</h2>
				<p>
					We implement industry-standard safeguards appropriate to a self-hosted platform:
				</p>
				<ul>
					<li><strong>Hashed passwords</strong> — credentials are never stored in plaintext;</li>
					<li><strong>Session security</strong> — JWT-based sessions with expiry and secure token handling;</li>
					<li><strong>Multi-factor authentication</strong> — TOTP-based MFA is supported for account protection;</li>
					<li><strong>Role-based access control</strong> — administrators can scope permissions across users, teams, and organizations;</li>
					<li><strong>Audit logging</strong> — sensitive administrative actions are recorded.</li>
				</ul>
				<p>
					No system is perfectly secure. You are responsible for protecting your credentials
					and devices. If you believe your account has been compromised, contact the
					administrator immediately.
				</p>
			</section>

			<section>
				<h2>10. Your rights and choices</h2>
				<p>Depending on your jurisdiction, you may have rights to:</p>
				<ul>
					<li><strong>Access</strong> the personal data held about you;</li>
					<li><strong>Correct</strong> inaccurate or incomplete information;</li>
					<li><strong>Delete</strong> your account and associated data;</li>
					<li><strong>Export</strong> your chats, files, and workspace data;</li>
					<li><strong>Object to or restrict</strong> certain processing, where applicable.</li>
				</ul>
				<p>
					Many of these actions can be performed directly in the Service (profile editing,
					chat/file deletion). For account-level requests — such as full data export or
					deletion — contact your administrator or the operator using the links below.
				</p>
			</section>

			<section>
				<h2>11. Children's privacy</h2>
				<p>
					The Service is not directed at children under 16 (or the higher age required by
					applicable law, up to 18). We do not knowingly collect personal data from children.
					If you believe a child has provided us data, contact the operator so it can be
					removed.
				</p>
			</section>

			<section>
				<h2>12. International data transfers</h2>
				<p>
					Because the Service is self-hosted, data may be stored and processed in the
					jurisdiction where the deployment is operated. Where third-party integrations
					(model providers, email relays, infrastructure providers) are used, data may be
					transferred internationally under those providers' safeguards. By using the
					Service, you acknowledge that your data may be processed outside your country of
					residence.
				</p>
			</section>

			<section>
				<h2>13. Changes to this policy</h2>
				<p>
					We may update this Privacy Policy from time to time. Material changes will be
					announced through the Service or by updating the "Last updated" date above.
					Continued use after changes take effect constitutes acceptance of the revised
					policy.
				</p>
			</section>

			<section>
				<h2>14. Contact</h2>
				<p>Privacy questions and data requests can be directed to:</p>
				<ul>
					<li>
						<a
							href="https://github.com/nazirfx1/HazarusGPT/issues"
							target="_blank"
							rel="noopener noreferrer"
							>GitHub Issues</a
						>
					</li>
					<li>
						<a
							href="https://hazarus.softlinksolution.org"
							target="_blank"
							rel="noopener noreferrer"
							>https://hazarus.softlinksolution.org</a
						>
					</li>
					<li>Softlink Solutions — see the project repository for additional contact details.</li>
				</ul>
			</section>
		</div>
	</main>

	<footer
		class="border-t border-base-200 bg-base-0 dark:border-base-800 dark:bg-base-900"
	>
		<div
			class="mx-auto flex w-full max-w-3xl flex-col gap-4 px-6 py-8 text-sm sm:flex-row sm:items-center sm:justify-between"
		>
			<p class="text-base-500 dark:text-base-400">
				&copy; 2026 Softlink Solutions — HazarusGPT
			</p>
			<nav class="flex flex-wrap items-center gap-x-5 gap-y-2">
				<a
					href="/terms"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Terms of Use</a
				>
				<a
					href="https://github.com/nazirfx1/HazarusGPT"
					target="_blank"
					rel="noopener noreferrer"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>GitHub</a
				>
				<a
					href="https://hazarus.softlinksolution.org"
					target="_blank"
					rel="noopener noreferrer"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Website</a
				>
				<a
					href="https://github.com/nazirfx1/HazarusGPT/issues"
					target="_blank"
					rel="noopener noreferrer"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Contact</a
				>
			</nav>
		</div>
	</footer>
</div>
