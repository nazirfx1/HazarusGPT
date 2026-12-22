<svelte:head>
	<title>Terms of Use — HazarusGPT</title>
	<meta
		name="description"
		content="Terms of Use for HazarusGPT — the self-hosted AI workspace by Softlink Solutions. Read the rules governing accounts, acceptable use, billing, and your data."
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
					href="/privacy"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Privacy Policy</a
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
			Terms of Use
		</h1>
		<p class="mt-2 text-sm text-base-500 dark:text-base-400">
			Last updated: December 2026
		</p>

		<div
			class="prose prose-neutral mt-10 max-w-none dark:prose-invert prose-headings:font-semibold prose-headings:tracking-tight prose-a:text-accent prose-a:underline-offset-4 prose-a:decoration-accent/40 hover:prose-a:decoration-accent prose-li:my-1 prose-p:my-3"
		>
			<section>
				<h2>1. Acceptance of these terms</h2>
				<p>
					These Terms of Use ("Terms") govern your access to and use of HazarusGPT
					("the Service"), a self-hosted AI workspace operated by Softlink Solutions
					("Softlink", "we", "us", or "the operator") and deployed at
					<a href="https://hazarus.softlinksolution.org" target="_blank" rel="noopener noreferrer"
						>https://hazarus.softlinksolution.org</a
					>. Source code is available at
					<a href="https://github.com/nazirfx1/HazarusGPT" target="_blank" rel="noopener noreferrer"
						>github.com/nazirfx1/HazarusGPT</a
					>.
				</p>
				<p>
					By creating an account, signing in, or otherwise using the Service, you agree to
					be bound by these Terms and by our <a href="/privacy">Privacy Policy</a>. If you do
					not agree, do not use the Service. If you use the Service on behalf of an
					organization, you represent that you have authority to bind that organization to
					these Terms.
				</p>
			</section>

			<section>
				<h2>2. Description of the service</h2>
				<p>
					HazarusGPT is a self-hosted AI workspace that provides tools for interacting with
					large language models and related services, including:
				</p>
				<ul>
					<li>AI chat and agent sessions with configurable models;</li>
					<li>Knowledge bases and document retrieval (RAG);</li>
					<li>Automation, tools, and scheduled tasks;</li>
					<li>Teams, workspaces, and organization-level administration;</li>
					<li>Billing, usage quotas, and plan management configured by the operator;</li>
					<li>Account authentication, including password, OAuth, and multi-factor options.</li>
				</ul>
				<p>
					The Service is a fork of Open WebUI, rebranded as HazarusGPT. Certain features may
					be enabled, disabled, or configured differently depending on how this deployment
					is set up by its administrator.
				</p>
			</section>

			<section>
				<h2>3. Accounts and eligibility</h2>
				<ul>
					<li>
						You must provide accurate, current, and complete registration information and
						keep it updated.
					</li>
					<li>
						Accounts may require administrator approval before full access is granted. The
						operator may place accounts in pending, restricted, or suspended states.
					</li>
					<li>You are responsible for safeguarding your credentials and all activity under your account.</li>
					<li>
						You must be legally able to enter into these Terms in your jurisdiction. The
						Service is not directed at children, and accounts for minors are not permitted
						unless expressly authorized by the operator and a parent or guardian.
					</li>
				</ul>
			</section>

			<section>
				<h2>4. Acceptable use</h2>
				<p>You agree not to:</p>
				<ul>
					<li>
						Use the Service for any unlawful purpose or in violation of any applicable law
						or regulation;
					</li>
					<li>
						Generate, store, or distribute content that is illegal, harmful, defamatory,
						harassing, or that infringes intellectual property rights;
					</li>
					<li>
						Attempt to probe, scan, breach, or circumvent the security of the Service,
						its infrastructure, or other users' accounts and data;
					</li>
					<li>
						Abuse, overload, or disrupt the Service — including automated scraping,
						excessive requests, or denial-of-service behavior;
					</li>
					<li>
						Use the Service to develop, train, or benchmark competing AI systems without
						express permission, or to circumvent usage limits, quotas, or billing controls;
					</li>
					<li>
						Attempt to manipulate, jailbreak, or extract hidden system instructions from AI
						models in a way that violates the policies of the underlying model providers;
					</li>
					<li>
						Access or interfere with data belonging to other users, organizations, or
						tenants;
					</li>
					<li>
						Misrepresent your identity, affiliation, or the origin of content you submit.
					</li>
				</ul>
				<p>
					Administrators may monitor usage for security and abuse-prevention purposes and may
					suspend or remove content or accounts that violate these Terms.
				</p>
			</section>

			<section>
				<h2>5. Your content and data</h2>
				<p>
					You retain ownership of the content you submit to the Service — including prompts,
					chat history, files, documents, and knowledge-base material ("Your Content"). You
					grant the operator a limited license to host, process, and display Your Content
					solely as needed to provide and operate the Service.
				</p>
				<p>
					You are solely responsible for Your Content and for ensuring you have the rights
					necessary to submit it. Do not submit secrets, credentials, or sensitive personal
					data unless you understand the risks and have appropriate authorization.
				</p>
			</section>

			<section>
				<h2>6. Billing, plans, and quotas</h2>
				<p>
					The Service may offer paid plans, usage-based billing, or administrator-assigned
					quotas. Pricing, included usage, and overage rules are configured by the operator
					and may change with notice. Unless stated otherwise, fees are non-refundable and
					usage is measured by the platform's configured metering.
				</p>
				<p>
					Failure to pay applicable fees may result in downgraded plans, suspended quotas,
					or account suspension. Taxes may apply depending on your jurisdiction.
				</p>
			</section>

			<section>
				<h2>7. Third-party services</h2>
				<p>
					The Service integrates with third-party providers, which may include AI model
					providers, OAuth identity providers (such as GitHub or Google), and email (SMTP)
					relays. When you use these features, your prompts, files, or account data may be
					transmitted to those providers under their own terms and privacy policies, which we
					do not control.
				</p>
				<p>
					We are not responsible for the availability, accuracy, or conduct of third-party
					services, and their terms may apply in addition to these Terms.
				</p>
			</section>

			<section>
				<h2>8. Availability</h2>
				<p>
					HazarusGPT is a self-hosted deployment that may be operated as a community or
					managed service. Unless a separate written agreement states otherwise, the Service
					is provided <strong>"as is" and "as available"</strong> without any service-level
					agreement (SLA), uptime guarantee, or commitment to continuous availability.
					Scheduled maintenance, upstream model outages, and infrastructure issues may cause
					interruptions.
				</p>
			</section>

			<section>
				<h2>9. Intellectual property</h2>
				<p>
					The Service is built on Open WebUI, which is licensed under its own open-source
					license, including required attribution notices preserved in the codebase. HazarusGPT
					branding and Softlink Solutions modifications are the property of their respective
					owners. These Terms do not grant you any rights to our trademarks, logos, or
					proprietary code beyond what the applicable open-source licenses permit.
				</p>
			</section>

			<section>
				<h2>10. Termination</h2>
				<p>
					You may stop using the Service at any time. The operator or an administrator may
					suspend or terminate your access — including deletion of your account and associated
					data — for violation of these Terms, non-payment, security concerns, or at the
					operator's discretion where permitted by law. Sections that by their nature should
					survive termination (including disclaimers and limitations of liability) will survive.
				</p>
			</section>

			<section>
				<h2>11. Disclaimers</h2>
				<p>
					The Service and all AI-generated output are provided without warranties of any
					kind, express or implied, including merchantability, fitness for a particular
					purpose, and non-infringement. AI responses may be inaccurate, incomplete, biased,
					or outdated. <strong>You are responsible for verifying important information</strong>
					before relying on it.
				</p>
			</section>

			<section>
				<h2>12. Limitation of liability</h2>
				<p>
					To the maximum extent permitted by law, Softlink Solutions and its operators,
					affiliates, and contributors shall not be liable for any indirect, incidental,
					special, consequential, or punitive damages — including lost profits, lost data, or
					decisions made in reliance on AI output — arising from your use of the Service.
					Our total liability shall not exceed the amount you paid us for the Service in the
					three months preceding the claim, or a nominal amount where no fees were paid.
				</p>
			</section>

			<section>
				<h2>13. Governing law</h2>
				<p>
					These Terms are governed by the laws of the jurisdiction where the operator
					(Softlink Solutions) is established, without regard to conflict-of-law principles.
					Any disputes shall be resolved in the competent courts of that jurisdiction, unless
					a different forum is required by applicable law.
				</p>
			</section>

			<section>
				<h2>14. Changes to these terms</h2>
				<p>
					We may update these Terms from time to time. Material changes will be announced
					through the Service or by updating the "Last updated" date above. Continued use of
					the Service after changes take effect constitutes acceptance of the revised Terms.
				</p>
			</section>

			<section>
				<h2>15. Contact</h2>
				<p>
					Questions about these Terms can be directed to:
				</p>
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
					href="/privacy"
					class="text-base-600 transition hover:text-accent dark:text-base-300 dark:hover:text-accent"
					>Privacy Policy</a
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
